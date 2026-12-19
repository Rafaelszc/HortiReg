from datetime import UTC, datetime

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from app.config import settings
from app.models import Cliente, ItemPedido, Pedido, StatusPedido
from app.services import exportacao, whatsapp
from tests.conftest import itens_do_texto, rodar

scenarios("features/exportacao.feature")

ADMIN = "5583988887777"


@pytest.fixture(autouse=True)
def _numero_do_admin(monkeypatch):
    monkeypatch.setattr(settings, "admin_numbers", ADMIN)
    monkeypatch.setattr(settings, "telegram_admin_ids", "")


@pytest.fixture
def ctx(client, token, whatsapp_fake):
    return {"client": client, "h": token, "enviadas": whatsapp_fake}


@given(parsers.parse('um relatório do dia com "{texto}"'))
def _relatorio(texto):
    async def _criar(session):
        cliente = Cliente(telefone="5583900000001")
        session.add(cliente)
        await session.flush()
        itens = [ItemPedido(nome=n, quantidade=q, unidade=u) for n, q, u in itens_do_texto(f'"{texto}"')]
        session.add(
            Pedido(cliente_id=cliente.id, status=StatusPedido.CONFIRMADO, criado_em=datetime.now(UTC), itens=itens)
        )
        await session.commit()

    rodar(_criar)


@given("que o WhatsApp está fora do ar")
def _sem_whatsapp(ctx, monkeypatch):
    async def enviar_texto(numero, texto):
        raise ConnectionError

    monkeypatch.setattr(whatsapp, "enviar_texto", enviar_texto)


@given("que a geração do PDF falha")
def _sem_pdf(monkeypatch):
    def pdf(linhas):
        raise RuntimeError

    monkeypatch.setattr(exportacao, "pdf", pdf)


@when("o administrador exporta o relatório em PDF")
def _pdf(ctx, monkeypatch):
    # sem compressão para o teste conseguir ler o texto do arquivo
    original = exportacao.FPDF

    class SemCompressao(original):
        def __init__(self):
            super().__init__()
            self.set_compression(False)

    monkeypatch.setattr(exportacao, "FPDF", SemCompressao)
    ctx["resp"] = ctx["client"].get("/pedidos/separacao/pdf", headers=ctx["h"])


@when("o administrador envia o relatório no seu WhatsApp")
def _envia(ctx):
    ctx["resp"] = ctx["client"].post("/pedidos/separacao/whatsapp", headers=ctx["h"])


@then(parsers.parse('recebe um PDF com "{produto}" e "{total}"'))
def _confere_pdf(ctx, produto, total):
    r = ctx["resp"]
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.headers["content-disposition"].startswith('attachment; filename="separacao-')
    assert r.content.startswith(b"%PDF")
    assert produto.encode() in r.content and total.encode() in r.content


@then(parsers.parse('o número do administrador recebe a mensagem com "{trecho}"'))
def _confere_mensagem(ctx, trecho):
    assert ctx["resp"].json() == {"enviados": 1, "falhas": []}
    ((numero, texto),) = ctx["enviadas"]
    assert numero == ADMIN and trecho in texto


@then(parsers.parse('vê a mensagem de erro "{trecho}"'))
def _erro(ctx, trecho):
    assert ctx["resp"].status_code >= 500
    assert trecho in ctx["resp"].json()["detail"]


@then("o relatório continua disponível")
def _disponivel(ctx):
    assert ctx["client"].get("/pedidos/separacao", headers=ctx["h"]).json()[0]["total"] == 12


def test_sem_numero_configurado(client, token, monkeypatch):
    monkeypatch.setattr(settings, "admin_numbers", "")
    r = client.post("/pedidos/separacao/whatsapp", headers=token)
    assert r.status_code == 409 and "ADMIN_NUMBERS" in r.json()["detail"]


def test_exportacao_exige_admin(client):
    assert client.get("/pedidos/separacao/pdf").status_code == 401
    assert client.post("/pedidos/separacao/whatsapp").status_code == 401


def test_dia_vazio_e_numeros_como_na_tela():
    assert exportacao.VAZIO in exportacao.mensagem([])
    assert exportacao.pdf([]).startswith(b"%PDF")
    assert [exportacao.quantidade(v) for v in (12.0, 0.5, 1234.25)] == ["12", "0,5", "1.234,25"]


def test_envia_tambem_ao_telegram_do_admin(client, token, whatsapp_fake, telegram_fake, monkeypatch):
    monkeypatch.setattr(settings, "telegram_admin_ids", "111, 222")
    r = client.post("/pedidos/separacao/whatsapp", headers=token)
    assert r.json() == {"enviados": 3, "falhas": []}
    assert [c for c, _, _ in telegram_fake["enviadas"]] == ["111", "222"]
    assert "*" not in telegram_fake["enviadas"][0][1] and "Separação do dia" in telegram_fake["enviadas"][0][1]


def test_so_telegram_configurado(client, token, whatsapp_fake, telegram_fake, monkeypatch):
    monkeypatch.setattr(settings, "admin_numbers", "")
    monkeypatch.setattr(settings, "telegram_admin_ids", "111")
    assert client.post("/pedidos/separacao/whatsapp", headers=token).json()["enviados"] == 1
    assert whatsapp_fake == []


def test_falha_de_um_canal_nao_impede_o_outro(client, token, telegram_fake, monkeypatch):
    async def fora_do_ar(numero, texto):
        raise ConnectionError

    monkeypatch.setattr(whatsapp, "enviar_texto", fora_do_ar)
    monkeypatch.setattr(settings, "telegram_admin_ids", "111")
    r = client.post("/pedidos/separacao/whatsapp", headers=token)
    assert r.status_code == 200 and r.json() == {"enviados": 1, "falhas": ["WhatsApp"]}


def test_diario_envia_uma_vez_depois_da_hora(monkeypatch):
    import asyncio
    from datetime import UTC, datetime

    from app.services import relatorio_diario, security

    class SessaoFalsa:  # sem tocar no engine global: ele ficaria preso ao loop deste teste
        async def __aenter__(self):
            return None

        async def __aexit__(self, *args):
            return False

    chamadas = []

    async def enviar(session):
        chamadas.append(1)
        return relatorio_diario.Resultado(enviados=2)

    monkeypatch.setattr(relatorio_diario, "SessionLocal", SessaoFalsa)
    monkeypatch.setattr(relatorio_diario, "enviar", enviar)
    monkeypatch.setattr(settings, "telegram_admin_ids", "111")
    monkeypatch.setattr(settings, "relatorio_diario_hora", "18:00")
    monkeypatch.setattr(settings, "fuso_horario_utc", 0)
    antes, depois = datetime(2026, 1, 5, 17, 59, tzinfo=UTC), datetime(2026, 1, 5, 18, 1, tzinfo=UTC)
    horas = iter([antes] * 3)  # as 2 primeiras chamadas são do início do laço; depois fica sempre às 18:01
    monkeypatch.setattr(security, "agora", lambda: next(horas, depois))

    async def rodar_laco():
        try:
            await asyncio.wait_for(relatorio_diario.rodar_periodicamente(intervalo=0), 0.5)
        except TimeoutError:
            pass

    asyncio.run(rodar_laco())
    assert chamadas == [1]  # enviou ao passar das 18h e não repetiu no mesmo dia


def test_hora_invalida_desliga_o_diario(monkeypatch):
    from app.services import relatorio_diario

    monkeypatch.setattr(settings, "relatorio_diario_hora", "abc")
    assert relatorio_diario._hora_configurada() is None
