"""DA-DISP-I1-02 / SCRUM-48 / RK-04 (CT-49, Q-09): pico de 50 pedidos (30% áudio), 0 perdas e p95 <= 10 s."""

import asyncio
import math
import time
from types import SimpleNamespace

import pytest
from sqlalchemy import func, select

from app.config import settings
from app.database import engine
from app.models import MensagemRecebida, Pedido, StatusMensagem
from app.routers import webhook
from app.schemas.pedido import ItemExtraido, PedidoExtraido
from app.services import fila, llm, whatsapp
from tests.conftest import mensagem, mensagem_audio, rodar

TOTAL_PEDIDOS = 50
TOTAL_AUDIO = 15  # 30% de 50 pedidos
SLA_P95_SEGUNDOS = 10.0


@pytest.mark.regressao
@pytest.mark.disponibilidade
def test_pico_cinquenta_pedidos_sem_descarte_e_dentro_do_prazo(
    catalogo, whatsapp_fake, audio_fake, llm_fake, monkeypatch
):
    """50 pedidos concorrentes (35 texto + 15 áudio = 30%): 0 descartados e 95% dos resumos em até 10 s."""
    llm_fake["responder"](("tomate", 2, "kg"))
    llm_fake["demora"] = 0.05  # latência simulada da IA em teste unitário rápido (no k6/homologação: 3 s)

    recebidos_em: dict[str, float] = {}
    enviados_em: dict[str, float] = {}

    async def enviar_medido(numero: str, texto: str) -> None:
        enviados_em[numero] = time.perf_counter()
        whatsapp_fake.append((numero, texto))

    monkeypatch.setattr(whatsapp, "enviar_texto", enviar_medido)

    eventos = [
        (
            mensagem_audio(segundos=15, telefone=f"55839{i:08d}")
            if i < TOTAL_AUDIO
            else mensagem("quero 2 kg de tomate", telefone=f"55839{i:08d}")
        )
        for i in range(TOTAL_PEDIDOS)
    ]

    async def _executar_pico() -> None:
        try:
            ids_e_tels: list[tuple[str, str]] = []
            for evento in eventos:
                data = evento["data"]
                tel = data["key"]["remoteJid"].split("@")[0]
                recebidos_em[tel] = time.perf_counter()
                msg_id = await fila.registrar(tel, data)
                assert msg_id is not None
                ids_e_tels.append((msg_id, tel))

            await asyncio.gather(*(fila.processar(msg_id, webhook.processar_mensagem) for msg_id, _ in ids_e_tels))
        finally:
            # Fecha o pool vinculado a este loop temporário para não contaminar os testes seguintes
            await engine.dispose()

    asyncio.run(_executar_pico())

    # 0 mensagens descartadas: todas registradas, processadas, com pedido criado e resumo enviado
    total_processadas = rodar(
        lambda s: s.scalar(
            select(func.count())
            .select_from(MensagemRecebida)
            .where(MensagemRecebida.status == StatusMensagem.PROCESSADA)
        )
    )
    total_pedidos = rodar(lambda s: s.scalar(select(func.count()).select_from(Pedido)))
    assert total_processadas == TOTAL_PEDIDOS
    assert total_pedidos == TOTAL_PEDIDOS
    assert len(whatsapp_fake) == TOTAL_PEDIDOS
    assert audio_fake["baixados"] == TOTAL_AUDIO

    # 95% dos resumos enviados em até 10 s após o recebimento
    latencias = sorted(enviados_em[tel] - recebidos_em[tel] for tel in recebidos_em)
    assert len(latencias) == TOTAL_PEDIDOS
    idx_p95 = math.ceil(0.95 * len(latencias)) - 1
    assert latencias[idx_p95] <= SLA_P95_SEGUNDOS


@pytest.mark.regressao
@pytest.mark.disponibilidade
def test_semaforo_limita_concorrencia_da_llm(monkeypatch):
    """Em rajada, o semáforo da LLM respeita LLM_MAX_CONCORRENCIA sem descartar nenhuma chamada."""
    limite = 3
    total_chamadas = 12
    monkeypatch.setattr(settings, "llm_max_concorrencia", limite)

    ativas = 0
    pico_simultaneo = 0

    class _FakeModels:
        async def generate_content(self, **_kwargs):
            nonlocal ativas, pico_simultaneo
            ativas += 1
            pico_simultaneo = max(pico_simultaneo, ativas)
            try:
                await asyncio.sleep(0.03)
            finally:
                ativas -= 1
            return SimpleNamespace(
                parsed=PedidoExtraido(itens=[ItemExtraido(nome="tomate", quantidade=2, unidade="kg")])
            )

    fake_client = SimpleNamespace(aio=SimpleNamespace(models=_FakeModels()))
    monkeypatch.setattr(llm, "_get_client", lambda: fake_client)

    async def _rodar_rajada():
        return await asyncio.gather(
            *(llm.extrair_pedido(texto=f"quero 2 kg de tomate #{i}") for i in range(total_chamadas))
        )

    resultados = asyncio.run(_rodar_rajada())
    assert len(resultados) == total_chamadas
    assert all(len(r.itens) == 1 for r in resultados)
    assert 1 <= pico_simultaneo <= limite


@pytest.mark.regressao
@pytest.mark.disponibilidade
def test_monitor_tempo_de_resposta_e_alerta_sla(client, token, caplog):
    """Monitor de desempenho calcula p50/p95/max e alerta quando uma resposta passa de 10 s (RK-04)."""
    llm.limpar_metricas()
    for ms in (800.0, 1200.0, 2500.0, 3100.0, 11500.0):
        llm.registrar_latencia(ms)

    r = client.get("/monitor/desempenho", headers=token)
    assert r.status_code == 200
    dados = r.json()
    assert dados["amostras"] == 5
    assert dados["p50_ms"] == 2500.0
    assert dados["p95_ms"] == 11500.0
    assert dados["max_ms"] == 11500.0
    assert dados["acima_sla"] == 1
    assert any("Latência da LLM acima do SLA" in rec.getMessage() for rec in caplog.records)
    llm.limpar_metricas()
