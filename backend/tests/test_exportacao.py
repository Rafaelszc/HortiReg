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
    assert ctx["resp"].json() == {"enviados": 1}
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
