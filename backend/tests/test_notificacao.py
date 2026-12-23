from datetime import timedelta

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import func, select

from app.models import Cliente, Notificacao, Pedido, StatusPedido
from app.schemas.pedido import ItemExtraido, PedidoExtraido
from app.services import estados, llm, notificacao, telegram, telegram_bot, whatsapp
from app.services.estados import EstadoConversa
from tests.conftest import TELEFONE, _Sessao, rodar

scenarios("features/notificacao_status.feature")

CHAT_ID = 4242
SAIU = {"status": "SAIU_PARA_ENTREGA"}


@pytest.fixture(autouse=True)
def _sessao_de_teste(monkeypatch):
    """O laço de reenvio roda fora do loop do TestClient; sessões sem pool funcionam em qualquer loop."""
    monkeypatch.setattr(notificacao, "SessionLocal", _Sessao)
    monkeypatch.setattr(telegram_bot, "SessionLocal", _Sessao)


def _criar_pedido(status: str, telefone: str = TELEFONE) -> None:
    async def _criar(session):
        cliente = Cliente(telefone=telefone, nome="Maria")
        session.add(cliente)
        await session.flush()
        session.add(Pedido(cliente_id=cliente.id, status=StatusPedido(status)))
        await session.commit()

    rodar(_criar)


def _status() -> StatusPedido:
    return rodar(lambda s: s.scalar(select(Pedido.status)))


@given("que o administrador está autenticado", target_fixture="ctx")
def _autenticado(token, client, relogio, whatsapp_fake, telegram_fake):
    return {"client": client, "h": token, "relogio": relogio, "wa": whatsapp_fake, "tg": telegram_fake["enviadas"]}


@given(parsers.parse('um pedido "{status}" feito pelo "{canal}"'))
def _pedido(status, canal):
    _criar_pedido(status, TELEFONE if canal == "WhatsApp" else f"tg:{CHAT_ID}")


@given("que o canal está indisponível")
def _indisponivel(ctx, monkeypatch):
    ctx["tentativas"], ctx["fora"] = 0, True

    def instavel(enviar):
        async def _enviar(*args, **kwargs):
            ctx["tentativas"] += 1
            if ctx["fora"]:
                raise RuntimeError("Connection Closed")
            return await enviar(*args, **kwargs)

        return _enviar

    for canal in (whatsapp, telegram):
        monkeypatch.setattr(canal, "enviar_texto", instavel(canal.enviar_texto))


@when(parsers.parse('o administrador altera o status para "{status}"'))
def _altera(ctx, status):
    ctx["resp"] = ctx["client"].patch("/pedidos/1/status", json={"status": status}, headers=ctx["h"])


@when("o canal volta")
def _volta(ctx):
    ctx["fora"] = False


@when(parsers.parse("passam {minutos:d} minutos"))
def _passam(ctx, minutos):
    for _ in range(minutos * 2):
        ctx["relogio"]["agora"] += timedelta(seconds=30)
        rodar(lambda _s: notificacao.reenviar_pendentes())


@then(parsers.parse('o pedido fica "{status}"'))
def _fica(status):
    assert _status() == status


@then(parsers.parse('o cliente recebe pelo "{canal}" o aviso de que o pedido saiu para entrega'))
def _recebe(ctx, canal):
    texto = notificacao.MENSAGENS[StatusPedido.SAIU_PARA_ENTREGA].format(id=1)
    assert ctx["wa"] == ([(TELEFONE, texto)] if canal == "WhatsApp" else [])
    assert ctx["tg"] == ([(CHAT_ID, texto, None)] if canal == "Telegram" else [])


@then(parsers.parse('o painel mostra a notificação como "{situacao}"'))
def _painel(ctx, situacao):
    (pedido,) = ctx["client"].get("/pedidos", headers=ctx["h"]).json()
    assert pedido["notificacao"] == situacao


@then(parsers.parse("houve 1 envio e {n:d} reenvios"))
def _reenvios(ctx, n):
    assert ctx["tentativas"] == 1 + n


@then(parsers.parse("a mudança é recusada com o código {codigo:d}"))
def _recusada(ctx, codigo):
    assert ctx["resp"].status_code == codigo


@then("nenhuma notificação é enviada")
def _nenhuma(ctx):
    assert rodar(lambda s: s.scalar(select(func.count()).select_from(Notificacao))) == 0
    assert ctx["wa"] == ctx["tg"] == []


def test_segundo_clique_nao_avisa_de_novo(client, token, whatsapp_fake):
    _criar_pedido("CONFIRMADO")
    assert client.patch("/pedidos/1/status", json=SAIU, headers=token).status_code == 200
    r = client.patch("/pedidos/1/status", json=SAIU, headers=token)
    assert r.status_code == 409
    assert "em rota de entrega" in r.json()["detail"]
    assert len(whatsapp_fake) == 1


def test_status_que_o_painel_nao_define_e_recusado(client, token, whatsapp_fake):
    _criar_pedido("CONFIRMADO")
    assert client.patch("/pedidos/1/status", json={"status": "CANCELADO"}, headers=token).status_code == 409
    assert _status() == StatusPedido.CONFIRMADO


def test_pedido_inexistente_e_sem_sessao(client, token):
    assert client.patch("/pedidos/99/status", json=SAIU, headers=token).status_code == 404
    assert client.patch("/pedidos/99/status", json=SAIU).status_code == 401


def test_edicao_em_andamento_no_telegram_nao_desfaz_a_saida(client, token, catalogo, telegram_fake, monkeypatch):
    """O painel marca a saída enquanto a IA ainda interpreta a edição do cliente."""
    _criar_pedido("CONFIRMADO", f"tg:{CHAT_ID}")

    async def extrair_pedido(**_kwargs):
        async with _Sessao() as session:
            await notificacao.mudar_status(session, 1, StatusPedido.SAIU_PARA_ENTREGA)
        return PedidoExtraido(itens=[ItemExtraido(nome="banana", quantidade=1, unidade="caixa")])

    monkeypatch.setattr(llm, "extrair_pedido", extrair_pedido)
    estados.definir(CHAT_ID, EstadoConversa.EDITANDO, pedido_id=1)
    usuario = {"id": CHAT_ID, "first_name": "Maria"}
    mensagem = {"chat": {"id": CHAT_ID, "type": "private"}, "from": usuario, "text": "1 caixa de banana"}
    rodar(lambda _s: telegram_bot.processar_update({"update_id": 1, "message": mensagem}))

    assert _status() == StatusPedido.SAIU_PARA_ENTREGA
    assert telegram_fake["enviadas"][-1][1] == telegram_bot.MSG_JA_SAIU.format(id=1)
    assert estados.obter_estado(CHAT_ID) == EstadoConversa.ESPERANDO


def test_pedido_confirmado_antigo_continua_no_painel(client, token):
    """Com mais de 50 pedidos depois dele, ainda precisa aparecer para ser marcado como saiu para entrega."""
    _criar_pedido("CONFIRMADO")

    async def _criar_outros(session):
        session.add_all(Pedido(cliente_id=1, status=StatusPedido.CANCELADO) for _ in range(51))
        await session.commit()

    rodar(_criar_outros)
    ids = [p["id"] for p in client.get("/pedidos", headers=token).json()]
    assert ids[-1] == 1
    assert len(ids) == 51  # os 50 mais recentes e o confirmado
