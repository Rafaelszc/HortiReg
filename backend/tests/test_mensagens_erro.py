import asyncio
import itertools

import httpx
import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import update

from app.config import settings
from app.models import Pedido, StatusPedido
from app.services import catalogo, telegram, telegram_bot, whatsapp
from tests.conftest import mensagem, mensagem_audio, rodar

scenarios("features/mensagens_erro.feature")

CHAT = 4242
_updates = itertools.count(1)


@pytest.fixture
def ctx(client, whatsapp_fake, telegram_fake, llm_fake, audio_fake):
    return {"client": client, "wa": whatsapp_fake, "tg": telegram_fake, "llm": llm_fake}


def _whatsapp(ctx, evento):
    assert ctx["client"].post("/webhook/whatsapp", json=evento).status_code == 200


def _telegram(ctx, **conteudo):
    message = {"chat": {"id": CHAT, "type": "private"}, "from": {"first_name": "Ana"}, **conteudo}
    ctx["client"].portal.call(telegram_bot.processar_update, {"update_id": next(_updates), "message": message})


@when(parsers.parse('o cliente envia pelo WhatsApp uma mensagem do tipo "{tipo}"'))
def _tipo_whatsapp(ctx, tipo):
    evento = mensagem("")
    evento["data"]["message"] = {tipo: {}}
    _whatsapp(ctx, evento)


@when(parsers.parse('o cliente envia pelo Telegram uma mensagem do tipo "{tipo}"'))
def _tipo_telegram(ctx, tipo):
    _telegram(ctx, **{tipo: {}})


@when(parsers.parse('o cliente envia "{texto}" pelo WhatsApp'))
def _texto_whatsapp(ctx, texto):
    _whatsapp(ctx, mensagem(texto))


@given("que o catálogo está com defeito")
def _defeito(monkeypatch):
    async def montar_itens(session, extraidos):
        raise RuntimeError("defeito")

    monkeypatch.setattr(catalogo, "montar_itens", montar_itens)


@when(parsers.parse("o cliente pede tomate pelo {canal}"))
def _pede(ctx, canal):
    ctx["llm"]["responder"](("tomate", 1, "kg"))
    if canal == "WhatsApp":
        _whatsapp(ctx, mensagem("1 kg de tomate"))
    else:
        _telegram(ctx, text="1 kg de tomate")


@given(parsers.parse('a situação "{situacao}" no Telegram'), target_fixture="conteudo")
def _situacao(ctx, situacao):
    voz = {"file_id": "f", "duration": 10, "mime_type": "audio/ogg"}
    if situacao == "IA fora do ar no texto":
        ctx["llm"]["erro"] = RuntimeError("fora do ar")
        return {"text": "2 kg de tomate"}
    if situacao == "falha ao baixar o áudio":
        ctx["tg"]["audio_erro"] = RuntimeError("download")
        return {"voice": voz}
    if situacao in ("item fora do catálogo", "resposta ambígua", "endereço incompleto", "confirmação expirada"):
        return _apos_um_pedido(ctx, situacao)
    return {
        "pedido sem itens": {"text": "bom dia"},
        "áudio longo": {"voice": {**voz, "duration": 600}},
        "áudio em outro formato": {"audio": {**voz, "mime_type": "video/avi"}},
        "áudio ininteligível": {"voice": voz},
        "confirmação sem pedido": {"text": "1"},
    }[situacao]


def _apos_um_pedido(ctx, situacao):
    """Situações que dependem de um pedido: faz o pedido antes (menos a do item) e devolve a próxima mensagem."""
    ctx["llm"]["responder"](("jaca", 1, "un"))
    if situacao == "item fora do catálogo":
        return {"text": "1 jaca"}
    _telegram(ctx, text="1 jaca")
    ctx["tg"]["enviadas"].clear()
    ctx["llm"]["responder"]()
    if situacao == "confirmação expirada":

        async def _expirar(session):
            await session.execute(update(Pedido).values(status=StatusPedido.EXPIRADO))
            await session.commit()

        rodar(_expirar)
    return {"text": "talvez" if situacao == "resposta ambígua" else "1"}


@when("o cliente envia a mensagem da situação")
def _envia_situacao(ctx, conteudo):
    _telegram(ctx, **conteudo)


def _recebidas(ctx) -> list[str]:
    return [t for _, t in ctx["wa"]] + [t for _, t, _ in ctx["tg"]["enviadas"]]


@then(parsers.parse('recebe a mensagem de erro "{trecho}"'))
def _recebe(ctx, trecho):
    (texto,) = _recebidas(ctx)
    assert trecho in texto


@then("não recebe nenhuma mensagem")
def _nada(ctx):
    assert _recebidas(ctx) == []


def test_audio_nao_suportado_por_tipo_continua_igual(client, whatsapp_fake, audio_fake, llm_fake):
    client.post("/webhook/whatsapp", json=mensagem_audio(mimetype="video/avi"))
    assert "Não consegui abrir esse tipo de áudio" in whatsapp_fake[0][1]


# --- envio da resposta (RK-09): nova tentativa só quando não há risco de mensagem duplicada ---


def _servidor(monkeypatch, *respostas):
    """Troca o httpx por respostas em sequência (status ou exceção); devolve a lista de chamadas feitas."""
    chamadas: list[str] = []
    fila = list(respostas)

    def responder(req: httpx.Request) -> httpx.Response:
        chamadas.append(req.url.path)
        proxima = fila.pop(0)
        if isinstance(proxima, Exception):
            raise proxima
        return httpx.Response(proxima, json={"ok": True})

    cliente = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: cliente(transport=httpx.MockTransport(responder), **kw))
    monkeypatch.setattr(settings, "envio_espera_segundos", 0)
    monkeypatch.setattr(settings, "telegram_bot_token", "token-de-teste")
    return chamadas


@pytest.mark.parametrize("falha", [503, 429, httpx.ConnectError("recusado")])
@pytest.mark.parametrize("canal", [whatsapp, telegram])
def test_envio_tenta_de_novo_em_falha_momentanea(monkeypatch, canal, falha):
    chamadas = _servidor(monkeypatch, falha, 200)
    asyncio.run(canal.enviar_texto("1", "oi"))
    assert len(chamadas) == 2


@pytest.mark.parametrize("falha", [400, 500, httpx.ReadTimeout("sem resposta")])
def test_envio_nao_repete_quando_a_mensagem_pode_ter_saido(monkeypatch, falha):
    chamadas = _servidor(monkeypatch, falha, 200)
    with pytest.raises(httpx.HTTPError):
        asyncio.run(whatsapp.enviar_texto("1", "oi"))
    assert len(chamadas) == 1


def test_envio_desiste_apos_o_limite(monkeypatch):
    chamadas = _servidor(monkeypatch, 503, 503, 503, 200)
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(whatsapp.enviar_texto("1", "oi"))
    assert len(chamadas) == settings.envio_tentativas == 3
