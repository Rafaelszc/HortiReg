"""Testes do monitor de disponibilidade (RK-06 / DA-DISP-I3-02): Telegram, Gemini, auto-cura e alertas."""

import asyncio

import httpx
import pytest

from app.config import settings
from app.services import alertas, llm, monitor_telegram, telegram, telegram_bot


def _http_error(status_code: int) -> httpx.HTTPStatusError:
    req = httpx.Request("POST", "https://api.telegram.org/bot-fake/test")
    resp = httpx.Response(status_code, request=req)
    return httpx.HTTPStatusError(f"HTTP {status_code}", request=req, response=resp)


@pytest.fixture
def alertas_fake(monkeypatch):
    """Captura disparos de webhook externo e Telegram de suporte sem chamar rede real."""
    enviados: dict[str, list] = {"webhook": [], "telegram": [], "heartbeat": []}

    async def _webhook(url: str, mensagem: str) -> None:
        enviados["webhook"].append((url, mensagem))

    async def _tg(chat_id: str, mensagem: str) -> None:
        enviados["telegram"].append((chat_id, mensagem))

    async def _hb(url: str) -> None:
        enviados["heartbeat"].append(url)

    monkeypatch.setattr(alertas, "enviar_webhook", _webhook)
    monkeypatch.setattr(alertas, "enviar_telegram", _tg)
    monkeypatch.setattr(monitor_telegram, "enviar_heartbeat", _hb)
    monkeypatch.setattr(settings, "alerta_webhook_url", "https://hooks.exemplo.com/discord")
    monkeypatch.setattr(settings, "alerta_telegram_chat_ids", "999001")
    monkeypatch.setattr(settings, "telegram_bot_token", "token-teste")
    monkeypatch.setattr(settings, "telegram_health_limiar_falhas", 3)
    return enviados


def test_monitor_token_invalido_401_alerta_imediato_e_503(client, alertas_fake, monkeypatch):
    async def _me_401():
        raise _http_error(401)

    monkeypatch.setattr(telegram, "obter_me", _me_401)
    monkeypatch.setattr(settings, "telegram_webhook_url", "https://api.exemplo.com/webhook/telegram")

    status = asyncio.run(monitor_telegram.verificar_uma_vez())
    assert status["saudavel"] is False
    assert "401" in status["telegram"]["ultimo_erro"]
    # Alerta foi para o webhook externo, mas NÃO tentou enviar pelo próprio Telegram que falhou
    assert len(alertas_fake["webhook"]) == 1
    assert len(alertas_fake["telegram"]) == 0

    r = client.get("/telegram/health")
    assert r.status_code == 503
    assert r.json()["saudavel"] is False


def test_monitor_limiar_falhas_recuperacao_e_heartbeat(client, alertas_fake, monkeypatch):
    falhar = {"ativo": True}

    async def _me():
        if falhar["ativo"]:
            raise httpx.ConnectError("sem rede")
        return {"ok": True}

    async def _wh_info():
        return {"ok": True, "result": {"url": "https://api.exemplo.com/webhook/telegram", "pending_update_count": 0}}

    monkeypatch.setattr(telegram, "obter_me", _me)
    monkeypatch.setattr(telegram, "info_webhook", _wh_info)
    monkeypatch.setattr(settings, "telegram_webhook_url", "https://api.exemplo.com/webhook/telegram")
    monkeypatch.setattr(settings, "heartbeat_url", "https://hc-ping.com/teste-uuid")

    # 1a e 2a falhas: ainda abaixo do limiar (3) -> sem alerta, ainda 200
    asyncio.run(monitor_telegram.verificar_uma_vez())
    asyncio.run(monitor_telegram.verificar_uma_vez())
    assert len(alertas_fake["webhook"]) == 0
    assert client.get("/telegram/health").status_code == 200

    # 3a falha consecutiva: marca degradado (503) e dispara alerta
    asyncio.run(monitor_telegram.verificar_uma_vez())
    assert len(alertas_fake["webhook"]) == 1
    assert client.get("/telegram/health").status_code == 503

    # Recuperação: volta a 200, envia aviso de recuperação e envia heartbeat externo
    falhar["ativo"] = False
    asyncio.run(monitor_telegram.verificar_uma_vez())
    assert client.get("/telegram/health").status_code == 200
    assert any("recuperado" in msg for _, msg in alertas_fake["webhook"])
    assert alertas_fake["heartbeat"] == ["https://hc-ping.com/teste-uuid"]


def test_monitor_webhook_apagado_restaura_automaticamente(alertas_fake, monkeypatch):
    restauracoes: list[tuple[str, str | None]] = []

    async def _me():
        return {"ok": True}

    async def _wh_info():
        return {"ok": True, "result": {"url": "", "pending_update_count": 2}}

    async def _configurar(url: str, secret_token: str | None = None):
        restauracoes.append((url, secret_token))
        return {"ok": True}

    monkeypatch.setattr(telegram, "obter_me", _me)
    monkeypatch.setattr(telegram, "info_webhook", _wh_info)
    monkeypatch.setattr(telegram, "configurar_webhook", _configurar)
    monkeypatch.setattr(settings, "telegram_webhook_url", "https://api.exemplo.com/webhook/telegram")
    monkeypatch.setattr(settings, "telegram_webhook_secret", "segredo-prod")

    status = asyncio.run(monitor_telegram.verificar_uma_vez())
    assert status["saudavel"] is True
    assert status["telegram"]["recuperacoes_automaticas"] == 1
    assert restauracoes == [("https://api.exemplo.com/webhook/telegram", "segredo-prod")]


def test_polling_conflito_409_interrompe_e_monitor_nao_reinicia(alertas_fake, monkeypatch):
    async def _remover():
        return {"ok": True}

    async def _buscar(offset=None, timeout=25):
        raise _http_error(409)

    async def _me():
        return {"ok": True}

    monkeypatch.setattr(telegram, "remover_webhook", _remover)
    monkeypatch.setattr(telegram, "buscar_updates", _buscar)
    monkeypatch.setattr(telegram, "obter_me", _me)
    monkeypatch.setattr(settings, "telegram_webhook_url", "")
    monkeypatch.setattr(settings, "telegram_polling", True)

    asyncio.run(telegram_bot.rodar_polling())
    assert telegram_bot.obter_status_polling()["conflito_409"] is True

    reiniciou = {"chamado": False}
    status = asyncio.run(
        monitor_telegram.verificar_uma_vez(reiniciar_polling=lambda: reiniciou.__setitem__("chamado", True))
    )
    assert status["saudavel"] is False
    assert reiniciou["chamado"] is False
    assert len(alertas_fake["webhook"]) == 1
    assert "409" in alertas_fake["webhook"][0][1]


def test_polling_inativo_sem_409_reinicia_automaticamente(alertas_fake, monkeypatch):
    async def _me():
        return {"ok": True}

    monkeypatch.setattr(telegram, "obter_me", _me)
    monkeypatch.setattr(settings, "telegram_webhook_url", "")
    monkeypatch.setattr(settings, "telegram_polling", True)

    reinicios = {"qtd": 0}

    def _reiniciar():
        reinicios["qtd"] += 1

    status = asyncio.run(monitor_telegram.verificar_uma_vez(reiniciar_polling=_reiniciar))
    assert status["saudavel"] is True
    assert reinicios["qtd"] == 1
    assert status["telegram"]["recuperacoes_automaticas"] == 1


def test_monitor_gemini_falhas_consecutivas_alerta_e_recupera(client, alertas_fake):
    # 2 falhas ainda não derrubam o /telegram/health
    asyncio.run(llm._registrar_falha("APIError status=503"))
    asyncio.run(llm._registrar_falha("APIError status=503"))
    assert client.get("/telegram/health").status_code == 200
    assert len(alertas_fake["webhook"]) == 0

    # 3a falha consecutiva: /telegram/health -> 503 + alerta no webhook E no Telegram de suporte
    asyncio.run(llm._registrar_falha("APIError status=503"))
    r = client.get("/telegram/health")
    assert r.status_code == 503
    assert r.json()["gemini"]["saudavel"] is False
    assert len(alertas_fake["webhook"]) == 1
    assert len(alertas_fake["telegram"]) == 1
    assert "Gemini" in alertas_fake["webhook"][0][1]

    # Sucesso no Gemini: volta para 200 e avisa recuperação
    asyncio.run(llm._registrar_sucesso())
    assert client.get("/telegram/health").status_code == 200
    assert any("recuperado" in msg for _, msg in alertas_fake["webhook"])


def test_alertas_respeitam_cooldown(alertas_fake, monkeypatch):
    relogio = {"t": 100.0}
    monkeypatch.setattr(alertas, "agora", lambda: relogio["t"])
    monkeypatch.setattr(settings, "alerta_cooldown_segundos", 900)

    assert asyncio.run(alertas.notificar_falha("telegram", "Queda", "timeout")) is True
    # Dentro do cooldown (100s depois) -> bloqueado
    relogio["t"] = 200.0
    assert asyncio.run(alertas.notificar_falha("telegram", "Queda", "timeout")) is False
    assert len(alertas_fake["webhook"]) == 1

    # Depois do cooldown (1000s) -> reenvia
    relogio["t"] = 1001.0
    assert asyncio.run(alertas.notificar_falha("telegram", "Queda", "timeout")) is True
    assert len(alertas_fake["webhook"]) == 2
