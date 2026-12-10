"""Monitor periódico de saúde do bot do Telegram e auto-cura (RK-06 / DA-DISP-I3-02)."""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
import logging

import httpx

from app.config import settings
from app.services import alertas, llm, telegram, telegram_bot

log = logging.getLogger("sgv.monitor_telegram")


@dataclass
class _StatusTelegram:
    saudavel: bool = True
    modo: str = "desativado"
    ultimo_check_em: str | None = None
    ultimo_ok_em: str | None = None
    falhas_consecutivas: int = 0
    ultimo_erro: str | None = None
    webhook_url: str | None = None
    pending_update_count: int = 0
    recuperacoes_automaticas: int = 0


_status = _StatusTelegram()


def modo_atual() -> str:
    """Identifica o modo operacional configurado para o bot do Telegram."""
    if not settings.telegram_bot_token:
        return "desativado"
    if settings.telegram_webhook_url:
        return "webhook"
    if settings.telegram_polling:
        return "polling"
    return "webhook"


def obter_status() -> dict:
    """Retorna o diagnóstico consolidado (Telegram + Gemini) em memória fixa (< 1 KB)."""
    gemini = llm.obter_status()
    telegram_info = {
        "saudavel": _status.saudavel,
        "modo": _status.modo,
        "ultimo_check_em": _status.ultimo_check_em,
        "ultimo_ok_em": _status.ultimo_ok_em,
        "falhas_consecutivas": _status.falhas_consecutivas,
        "ultimo_erro": _status.ultimo_erro,
        "webhook_url": _status.webhook_url,
        "pending_update_count": _status.pending_update_count,
        "recuperacoes_automaticas": _status.recuperacoes_automaticas,
    }
    return {
        "saudavel": _status.saudavel and gemini["saudavel"],
        "telegram": telegram_info,
        "gemini": gemini,
    }


def limpar_status() -> None:
    """Zera o estado do monitor em memória (uso em testes)."""
    _status.saudavel = True
    _status.modo = "desativado"
    _status.ultimo_check_em = None
    _status.ultimo_ok_em = None
    _status.falhas_consecutivas = 0
    _status.ultimo_erro = None
    _status.webhook_url = None
    _status.pending_update_count = 0
    _status.recuperacoes_automaticas = 0


async def enviar_heartbeat(url: str) -> None:
    """Envia ping de vida para monitor externo (ex.: Healthchecks.io)."""
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(url)
        r.raise_for_status()


async def _registrar_falha(motivo: str, *, forcar_alerta: bool = False, incluir_telegram: bool = False) -> None:
    _status.falhas_consecutivas += 1
    _status.ultimo_erro = motivo
    atingiu_limiar = _status.falhas_consecutivas >= settings.telegram_health_limiar_falhas
    if forcar_alerta or atingiu_limiar:
        _status.saudavel = False
        await alertas.notificar_falha(
            "telegram",
            f"Bot do Telegram indisponível ({_status.falhas_consecutivas}x)",
            motivo,
            incluir_telegram=incluir_telegram,
        )


async def _registrar_sucesso(agora_iso: str) -> None:
    _status.saudavel = True
    _status.falhas_consecutivas = 0
    _status.ultimo_erro = None
    _status.ultimo_ok_em = agora_iso
    await alertas.notificar_recuperacao("telegram", "Bot do Telegram")

    if settings.heartbeat_url and llm.obter_status()["saudavel"]:
        try:
            await enviar_heartbeat(settings.heartbeat_url)
        except Exception:
            log.warning("Falha ao enviar heartbeat para HEARTBEAT_URL", exc_info=True)


async def verificar_uma_vez(reiniciar_polling: Callable[[], None] | None = None) -> dict:
    """Executa 1 ciclo completo de healthcheck (Camada 1) + auto-cura (Camada 3)."""
    agora_iso = datetime.now(UTC).isoformat()
    _status.ultimo_check_em = agora_iso
    _status.modo = modo_atual()

    if _status.modo == "desativado":
        _status.saudavel = True
        _status.falhas_consecutivas = 0
        _status.ultimo_erro = None
        return obter_status()

    # 1. Valida conectividade e token na Bot API oficial (getMe)
    try:
        await telegram.obter_me()
    except httpx.HTTPStatusError as exc:
        codigo = exc.response.status_code
        if codigo == 401:
            await _registrar_falha(
                "HTTP 401 em getMe: TELEGRAM_BOT_TOKEN inválido ou revogado",
                forcar_alerta=True,
                incluir_telegram=False,
            )
            return obter_status()
        await _registrar_falha(f"HTTP {codigo} em getMe", incluir_telegram=False)
        return obter_status()
    except Exception as exc:
        await _registrar_falha(f"Falha de rede em getMe: {type(exc).__name__}", incluir_telegram=False)
        return obter_status()

    # 2. Checagem específica do modo Webhook (produção)
    if _status.modo == "webhook":
        try:
            info = await telegram.info_webhook()
        except Exception as exc:
            await _registrar_falha(f"Falha em getWebhookInfo: {type(exc).__name__}", incluir_telegram=False)
            return obter_status()

        dados = info.get("result") or {}
        url_atual = dados.get("url") or ""
        ultimo_erro_wh = dados.get("last_error_message")
        _status.webhook_url = url_atual
        _status.pending_update_count = int(dados.get("pending_update_count") or 0)

        # Caso A (auto-cura): webhook apagado/sobrescrito -> re-registra automaticamente
        if settings.telegram_webhook_url and url_atual != settings.telegram_webhook_url:
            log.warning("Webhook divergente ('%s'); tentando restaurar automaticamente", url_atual)
            try:
                await telegram.configurar_webhook(
                    settings.telegram_webhook_url,
                    secret_token=settings.telegram_webhook_secret or None,
                )
                _status.webhook_url = settings.telegram_webhook_url
                _status.recuperacoes_automaticas += 1
            except Exception as exc:
                await _registrar_falha(
                    f"Webhook ausente e falha ao restaurar: {type(exc).__name__}",
                    incluir_telegram=True,
                )
                return obter_status()

        if ultimo_erro_wh:
            await _registrar_falha(
                f"Erro reportado pelo Telegram no webhook: {ultimo_erro_wh}",
                incluir_telegram=True,
            )
            return obter_status()

    # 3. Checagem específica do modo Polling (dev)
    elif _status.modo == "polling":
        poll = telegram_bot.obter_status_polling()
        # Caso C: conflito 409 ou 401 -> não reinicia, alerta imediatamente
        if poll["conflito_409"]:
            await _registrar_falha(
                poll["ultimo_erro"] or "409 Conflict no long polling",
                forcar_alerta=True,
                incluir_telegram=False,
            )
            return obter_status()

        if not poll["ativo"]:
            erro_poll = poll["ultimo_erro"] or "Task de long polling inativa"
            if "401" in erro_poll:
                await _registrar_falha(erro_poll, forcar_alerta=True, incluir_telegram=False)
                return obter_status()
            # Caso B (auto-cura): reinicia task morta por erro transitório
            if reiniciar_polling is not None:
                log.warning("Task de polling inativa (%s); reiniciando automaticamente", erro_poll)
                reiniciar_polling()
                _status.recuperacoes_automaticas += 1
            else:
                await _registrar_falha(erro_poll, incluir_telegram=True)
                return obter_status()

    await _registrar_sucesso(agora_iso)
    return obter_status()


async def rodar_periodicamente(reiniciar_polling: Callable[[], None] | None = None) -> None:
    """Executa o healthcheck do bot a cada TELEGRAM_HEALTH_INTERVALO_SEGUNDOS (DA-DISP-I3-02)."""
    intervalo = max(5, settings.telegram_health_intervalo_segundos)
    log.info("Iniciando monitor de disponibilidade do Telegram (intervalo=%ss)", intervalo)
    while True:
        try:
            await verificar_uma_vez(reiniciar_polling=reiniciar_polling)
            await asyncio.sleep(intervalo)
        except asyncio.CancelledError:
            log.info("Monitor de disponibilidade do Telegram encerrado")
            raise
        except Exception:
            log.exception("Erro inesperado no loop do monitor de disponibilidade")
            await asyncio.sleep(intervalo)
