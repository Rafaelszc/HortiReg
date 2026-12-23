"""Envio do relatório de separação aos administradores, por WhatsApp e Telegram (US-14).

Usado pelo botão do painel e pelo envio automático diário (`RELATORIO_DIARIO_HORA`).
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone

from app.config import settings
from app.database import SessionLocal
from app.services import exportacao, security, separacao, telegram, whatsapp

log = logging.getLogger("sgv.relatorio")


@dataclass
class Resultado:
    enviados: int = 0
    falhas: list[str] = field(default_factory=list)  # canais em que algum envio falhou


def destinos() -> int:
    return len(settings.admin_list) + len(settings.telegram_admin_list)


async def texto_do_dia(session) -> str:
    return exportacao.mensagem(await separacao.consolidar_hoje(session))


def para_telegram(texto: str) -> str:
    """Sem parse_mode, o negrito do WhatsApp apareceria como asteriscos."""
    return texto.replace("*", "")


async def enviar(session) -> Resultado:
    """Manda o relatório de hoje a cada admin; a falha de um destino não impede os demais."""
    texto = await texto_do_dia(session)
    resultado = Resultado()

    async def tentar(canal: str, envio) -> None:
        try:
            await envio
            resultado.enviados += 1
        except Exception as erro:  # não registrar o destino (telefone/chat_id)
            log.warning("Falha ao enviar o relatório pelo %s: %s", canal, type(erro).__name__)
            if canal not in resultado.falhas:
                resultado.falhas.append(canal)

    for numero in settings.admin_list:
        await tentar("WhatsApp", whatsapp.enviar_texto(numero, texto))
    texto_telegram = para_telegram(texto)
    for chat_id in settings.telegram_admin_list:
        await tentar("Telegram", telegram.enviar_texto(chat_id, texto_telegram))
    return resultado


def _hora_configurada() -> time | None:
    valor = settings.relatorio_diario_hora.strip()
    if not valor:
        return None
    try:
        return time.fromisoformat(valor)
    except ValueError:
        log.error("RELATORIO_DIARIO_HORA inválida (use HH:MM); envio automático desligado")
        return None


def _agora_local() -> datetime:
    return security.agora().astimezone(timezone(timedelta(hours=settings.fuso_horario_utc)))


async def rodar_periodicamente(intervalo: float = 30) -> None:
    """Laço do lifespan: uma vez por dia, a partir da hora configurada, envia o relatório.

    Se a API sobe depois da hora, o dia já conta como enviado (um reinício não repete o relatório).
    """
    hora = _hora_configurada()
    if hora is None:
        return
    agora = _agora_local()
    ultimo: date | None = agora.date() if agora.time() >= hora else None
    while True:
        await asyncio.sleep(intervalo)
        agora = _agora_local()
        if ultimo == agora.date() or agora.time() < hora:
            continue
        ultimo = agora.date()
        try:
            if not destinos():
                log.warning("Relatório diário sem destino: defina ADMIN_NUMBERS ou TELEGRAM_ADMIN_IDS")
                continue
            async with SessionLocal() as session:
                resultado = await enviar(session)
            log.info("Relatório diário: %s envio(s), falhas: %s", resultado.enviados, resultado.falhas or "nenhuma")
        except Exception:
            log.exception("Erro ao enviar o relatório diário")
