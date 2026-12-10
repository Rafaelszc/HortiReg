"""Envio de alertas técnicos ao suporte com redundância de canais e cooldown anti-spam (RK-06)."""

from dataclasses import dataclass
import logging
import time

import httpx

from app.config import settings

log = logging.getLogger("sgv.alertas")


@dataclass
class _EstadoAlerta:
    ativo: bool = False
    ultimo_envio: float = 0.0


_estados: dict[str, _EstadoAlerta] = {}


def agora() -> float:
    """Relógio monotônico isolado para facilitar controle em testes."""
    return time.monotonic()


async def enviar_webhook(url: str, mensagem: str) -> None:
    """Envia alerta para webhook externo compatível com Discord (content) e Slack (text)."""
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.post(url, json={"content": mensagem, "text": mensagem})
        r.raise_for_status()


async def enviar_telegram(chat_id: str, mensagem: str) -> None:
    """Envia alerta técnico para um chat de suporte via Bot API oficial do Telegram."""
    url = f"{settings.telegram_api_url.rstrip('/')}/bot{settings.telegram_bot_token}/sendMessage"
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.post(url, json={"chat_id": chat_id, "text": mensagem})
        r.raise_for_status()


async def _despachar(mensagem: str, *, incluir_telegram: bool) -> None:
    """Entrega o alerta nos canais configurados sem derrubar o chamador em caso de erro."""
    log.warning("ALERTA SUPORTE: %s", mensagem.replace("\n", " | "))

    if settings.alerta_webhook_url:
        try:
            await enviar_webhook(settings.alerta_webhook_url, mensagem)
        except Exception:
            log.exception("Falha ao enviar alerta para ALERTA_WEBHOOK_URL")

    # TODO(futuro): adicionar canal de alerta por e-mail (SMTP / API transacional).
    # Ver detalhamento em docs/rk-06-disponibilidade-telegram.md (seção 5).
    if incluir_telegram and settings.telegram_bot_token and settings.alerta_telegram_chats:
        for chat_id in settings.alerta_telegram_chats:
            try:
                await enviar_telegram(chat_id, mensagem)
            except Exception:
                log.exception("Falha ao enviar alerta para o chat de suporte %s", chat_id)


async def notificar_falha(
    chave: str,
    titulo: str,
    detalhe: str,
    *,
    incluir_telegram: bool = True,
) -> bool:
    """Dispara alerta de falha respeitando cooldown por incidente. Retorna True se enviou."""
    estado = _estados.setdefault(chave, _EstadoAlerta())
    instante = agora()
    if estado.ativo and (instante - estado.ultimo_envio) < settings.alerta_cooldown_segundos:
        return False

    estado.ativo = True
    estado.ultimo_envio = instante
    mensagem = f"🚨 [HortiReg] {titulo}\nCausa: {detalhe}"
    await _despachar(mensagem, incluir_telegram=incluir_telegram)
    return True


async def notificar_recuperacao(chave: str, titulo: str) -> bool:
    """Dispara aviso de recuperação apenas se havia alerta ativo para a chave."""
    estado = _estados.get(chave)
    if estado is None or not estado.ativo:
        return False

    estado.ativo = False
    estado.ultimo_envio = 0.0
    mensagem = f"✅ [HortiReg] {titulo} recuperado."
    await _despachar(mensagem, incluir_telegram=True)
    return True


def limpar_estado() -> None:
    """Zera o controle de cooldown em memória (uso em testes)."""
    _estados.clear()
