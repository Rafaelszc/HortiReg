import asyncio
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from app.config import settings
from app.services import monitor, telegram, whatsapp

scenarios("features/monitor_sessao.feature")


@pytest.fixture(autouse=True)
def _monitor_limpo(monkeypatch):
    monkeypatch.setattr(settings, "evolution_api_key", "chave-de-teste")
    monkeypatch.setattr(settings, "telegram_bot_token", "")
    monitor.limpar()
    yield
    monitor.limpar()


@pytest.fixture
def evolution(monkeypatch):
    """Evolution falsa: `estado` é o devolvido (None = fora do ar); `chamadas` guarda as reconexões pedidas."""
    falsa = {"estado": "open", "chamadas": []}

    async def estado_sessao():
        if falsa["estado"] is None:
            raise httpx.ConnectError("recusado")
        return falsa["estado"]

    async def conectar_sessao():
        falsa["chamadas"].append("connect")

    async def reiniciar_sessao():
        falsa["chamadas"].append("restart")

    monkeypatch.setattr(whatsapp, "estado_sessao", estado_sessao)
    monkeypatch.setattr(whatsapp, "conectar_sessao", conectar_sessao)
    monkeypatch.setattr(whatsapp, "reiniciar_sessao", reiniciar_sessao)
    return falsa


def _verificar():
    asyncio.run(monitor.verificar())


def _canal():
    (canal,) = monitor.situacao()
    return canal


@given("a sessão do WhatsApp ativa")
def _ativa(evolution, relogio):
    _verificar()
    assert _canal()["conectado"] is True


@when("a sessão é derrubada")
def _derruba(evolution):
    evolution["estado"] = "close"
    _verificar()


@when("a Evolution API para de responder")
def _parada(evolution):
    evolution["estado"] = None
    _verificar()


@then("a queda é detectada na verificação seguinte e a reconexão é pedida")
def _detectada(evolution):
    assert _canal()["conectado"] is False
    assert _canal()["alerta"] is False
    assert evolution["chamadas"] == ["connect"]


@when(parsers.parse("a sessão volta {segundos:d} segundos depois"))
def _volta(evolution, relogio, segundos):
    relogio["agora"] += timedelta(seconds=segundos)
    evolution["estado"] = "open"
    _verificar()


@then("o canal aparece conectado e sem alerta")
def _recuperado():
    canal = _canal()
    assert (canal["conectado"], canal["alerta"], canal["mensagem"]) == (True, False, None)


@when(parsers.parse("continua fora por {minutos:d} minutos"))
def _continua(relogio, minutos):
    relogio["agora"] += timedelta(minutes=minutos)
    _verificar()


@then("o administrador vê o alerta no painel")
def _alerta(request, relogio):
    # login só depois de voltar o relógio: um token emitido "no futuro" seria recusado
    relogio["agora"] = datetime.now(UTC)
    client, token = request.getfixturevalue("client"), request.getfixturevalue("token")
    canais = client.get("/monitor/canais", headers=token).json()
    assert canais[0]["alerta"] is True
    assert "Não foi possível reconectar o WhatsApp" in canais[0]["mensagem"]


def test_sessao_presa_em_connecting_e_reiniciada(evolution, relogio):
    evolution["estado"] = "connecting"
    _verificar()
    assert evolution["chamadas"] == []  # ainda dentro do tempo normal de conexão
    relogio["agora"] += timedelta(seconds=settings.monitor_reiniciar_segundos)
    _verificar()
    assert evolution["chamadas"] == ["restart"]


def test_prazos_do_driver_arquitetural():
    assert settings.monitor_intervalo_segundos <= 120  # detecção em até 2 min
    # detecção + espera do alerta + atualização do painel (30 s) em até 5 min
    assert settings.monitor_intervalo_segundos + settings.monitor_alerta_segundos + 30 <= 300


def test_webhook_do_telegram_removido_e_registrado_de_novo(monkeypatch):
    registrados = []

    async def obter_me():
        return {"ok": True}

    async def info_webhook():
        return {"result": {"url": ""}}

    async def configurar_webhook(url, secret_token=None):
        registrados.append(url)

    monkeypatch.setattr(settings, "evolution_api_key", "")
    monkeypatch.setattr(settings, "telegram_bot_token", "token")
    monkeypatch.setattr(settings, "telegram_webhook_url", "https://exemplo.test/webhook/telegram")
    monkeypatch.setattr(telegram, "obter_me", obter_me)
    monkeypatch.setattr(telegram, "info_webhook", info_webhook)
    monkeypatch.setattr(telegram, "configurar_webhook", configurar_webhook)
    _verificar()
    assert registrados == ["https://exemplo.test/webhook/telegram"]
    assert _canal()["canal"] == "telegram" and _canal()["conectado"] is False


def test_rotas_da_evolution(monkeypatch):
    pedidas = []

    def responder(req: httpx.Request) -> httpx.Response:
        pedidas.append((req.method, req.url.path))
        return httpx.Response(200, json={"instance": {"state": "open"}})

    cliente = httpx.AsyncClient
    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **kw: cliente(transport=httpx.MockTransport(responder), **kw)
    )

    async def _chamar():
        assert await whatsapp.estado_sessao() == "open"
        await whatsapp.conectar_sessao()
        await whatsapp.reiniciar_sessao()

    asyncio.run(_chamar())
    instancia = settings.evolution_instance
    assert pedidas == [
        ("GET", f"/instance/connectionState/{instancia}"),
        ("GET", f"/instance/connect/{instancia}"),
        ("POST", f"/instance/restart/{instancia}"),
    ]


def test_situacao_exige_admin(client):
    assert client.get("/monitor/canais").status_code == 401
