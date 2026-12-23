import asyncio
import logging
import math
import time
from collections import deque
from weakref import WeakKeyDictionary

from google import genai
from google.genai import errors, types

from app.config import settings
from app.schemas.catalogo import ComandoCatalogo
from app.schemas.pedido import PedidoExtraido

log = logging.getLogger("sgv.llm")

PROMPT = """Você interpreta pedidos e comandos de hortifrúti enviados por clientes via mensagem de texto ou áudio,
em português do Brasil, incluindo gírias e expressões regionais (ex: "meia dúzia", "um quilo e meio",
"dois maços", "uma caixa"). Extraia APENAS os itens realmente pedidos.
Normalize nomes para o singular e minúsculo. Se a quantidade for ambígua, use 1.
Use "kg" para quilo, quilos e kilo. A mensagem pode ser um áudio: ouça-o inteiro e extraia só o que foi dito.

Escolha o campo "acao" conforme a intenção do cliente:
- "adicionar" (padrão): cliente está fazendo um pedido novo ou acrescentando itens ao pedido atual.
- "substituir": cliente pede para cancelar/descartar o pedido atual e fazer outro com novos itens
  (ex: "cancela esse e faz outro com 2 kg de batata", "esquece o anterior, quero só 1 caixa de banana").
- "remover": cliente pede apenas para retirar itens do pedido atual (ex: "tira a banana"); coloque os nomes
  em "itens_remover".
- "confirmar": cliente confirma o pedido (ex: "pode confirmar", "tá certo", "fechado").
- "cancelar": cliente cancela o pedido sem pedir novos itens (ex: "cancela tudo", "não quero mais").

Se o cliente pedir para tirar um item E adicionar outro na mesma mensagem (ex: "tira a banana e bota 1 kg de cebola"),
use acao="adicionar", coloque "banana" em "itens_remover" e a cebola em "itens".
Se a mensagem não for um pedido nem um comando, ou o áudio estiver inaudível ou ininteligível, devolva acao="adicionar"
e listas vazias. Nunca invente produtos.
A mensagem pode trazer o endereço de entrega, sozinho ou junto do pedido. Nesse caso preencha "endereco"
separando rua, numero, bairro e cidade, só com o que o cliente disse; nunca complete nem adivinhe. Preencha
"rua" apenas com nome de rua, avenida ou travessa. "numero" é o número da casa, nunca a quantidade de um
produto; use "s/n" se o cliente disser que não tem. Sem endereço na mensagem, "endereco" fica vazio.
Não repita o endereço na observação."""

PROMPT_CATALOGO = """Você interpreta mensagens do administrador de uma feira de hortifrúti (texto ou áudio, em
português do Brasil) que gerenciam o catálogo de produtos. Escolha "acao":
- "alterar_preco": mudar o preço de um produto (ex: "mudar preço da banana para 6,50", "tomate agora é 8 reais").
- "cadastrar": incluir um produto novo (ex: "cadastra jaca, 12 reais a unidade").
- "inativar": o produto acabou ou deve sair da venda (ex: "tira o coentro do catálogo", "acabou a manga").
- "reativar": o produto voltou a ser vendido.
- "nenhuma": qualquer outra coisa, inclusive um pedido de compra (ex: "quero 2 kg de tomate") ou conversa.
Preencha só o que foi dito. Nunca invente produto, preço ou unidade: se faltar, deixe vazio. Se não ficar claro
qual é o produto ou o preço, deixe o campo vazio."""

_client: genai.Client | None = None
_semaforos: WeakKeyDictionary[asyncio.AbstractEventLoop, tuple[int, asyncio.Semaphore]] = WeakKeyDictionary()
SLA_LATENCIA_MS = 10_000.0  # DA-DISP-I1-02 / RK-04: 95% dos resumos em até 10 s
_latencias_ms: deque[float] = deque(maxlen=200)


def registrar_latencia(duracao_ms: float) -> None:
    """Registra o tempo de resposta da LLM na janela recente e alerta se passar do SLA (RK-04)."""
    _latencias_ms.append(duracao_ms)
    if duracao_ms > SLA_LATENCIA_MS:
        log.warning("Latência da LLM acima do SLA (%.0fms > %.0fms)", duracao_ms, SLA_LATENCIA_MS)


def limpar_metricas() -> None:
    """Limpa a janela de latências em memória (uso em testes)."""
    _latencias_ms.clear()


def metricas_desempenho() -> dict:
    """Resumo da janela recente de tempos de resposta da LLM (monitor de desempenho RK-04)."""
    valores = sorted(_latencias_ms)
    if not valores:
        return {
            "amostras": 0,
            "p50_ms": 0.0,
            "p95_ms": 0.0,
            "max_ms": 0.0,
            "acima_sla": 0,
            "sla_ms": SLA_LATENCIA_MS,
            "limite_concorrencia": settings.llm_max_concorrencia,
        }
    n = len(valores)
    return {
        "amostras": n,
        "p50_ms": round(valores[math.ceil(0.50 * n) - 1], 1),
        "p95_ms": round(valores[math.ceil(0.95 * n) - 1], 1),
        "max_ms": round(valores[-1], 1),
        "acima_sla": sum(1 for v in valores if v > SLA_LATENCIA_MS),
        "sla_ms": SLA_LATENCIA_MS,
        "limite_concorrencia": settings.llm_max_concorrencia,
    }


def _obter_semaforo() -> asyncio.Semaphore:
    """Semáforo por event loop para limitar chamadas simultâneas ao Gemini (DA-DISP-I1-02 / RK-04)."""
    loop = asyncio.get_running_loop()
    limite = max(1, settings.llm_max_concorrencia)
    atual = _semaforos.get(loop)
    if atual is None or atual[0] != limite:
        sem = asyncio.Semaphore(limite)
        _semaforos[loop] = (limite, sem)
        return sem
    return atual[1]


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.gemini_api_key)
    return _client


async def extrair_pedido(
    texto: str | None = None,
    audio: bytes | None = None,
    audio_mime: str = "audio/ogg",
) -> PedidoExtraido:
    """Converte texto OU áudio em um PedidoExtraido (JSON validado pelo Pydantic)."""
    return await _gerar(PROMPT, PedidoExtraido, texto, audio, audio_mime)


async def interpretar_catalogo(
    texto: str | None = None,
    audio: bytes | None = None,
    audio_mime: str = "audio/ogg",
) -> ComandoCatalogo:
    """Entende um comando de catálogo do administrador (US-18)."""
    return await _gerar(PROMPT_CATALOGO, ComandoCatalogo, texto, audio, audio_mime)


async def _gerar(prompt: str, formato: type, texto: str | None, audio: bytes | None, audio_mime: str):
    """Chama o Gemini (com o modelo reserva) e devolve a resposta no formato pedido."""
    partes: list = [prompt]
    if texto:
        partes.append(f"Mensagem do cliente: {texto}")
    if audio:
        partes.append(types.Part.from_bytes(data=audio, mime_type=audio_mime))

    modelos = [settings.gemini_model]
    if settings.gemini_fallback_model and settings.gemini_fallback_model != settings.gemini_model:
        modelos.append(settings.gemini_fallback_model)

    ultimo_erro: Exception | None = None
    semaforo = _obter_semaforo()
    for idx, modelo in enumerate(modelos):
        inicio = time.perf_counter()
        try:
            async with semaforo:
                resposta = await _get_client().aio.models.generate_content(
                    model=modelo,
                    contents=partes,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=formato,
                        temperature=0,
                    ),
                )
            duracao_ms = (time.perf_counter() - inicio) * 1000
            registrar_latencia(duracao_ms)
            log.info("Gemini (%s) respondeu em %.0fms", modelo, duracao_ms)
            return resposta.parsed or formato()
        except errors.APIError as exc:
            duracao_ms = (time.perf_counter() - inicio) * 1000
            ultimo_erro = exc
            tem_fallback = idx + 1 < len(modelos)
            log.warning(
                "Gemini (%s) falhou em %.0fms (status=%s)%s",
                modelo,
                duracao_ms,
                exc.code,
                f"; tentando fallback {modelos[idx + 1]}" if tem_fallback else "",
            )
            if not tem_fallback:
                raise
    raise ultimo_erro  # pragma: no cover
