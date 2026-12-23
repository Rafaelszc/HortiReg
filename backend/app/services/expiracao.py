"""Expiração de pedidos não confirmados (US-10)."""

import asyncio
import logging
from datetime import timedelta

from sqlalchemy import func, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import SessionLocal
from app.models import Cliente, Pedido, StatusPedido
from app.services import estados, telegram, whatsapp

log = logging.getLogger("sgv.expiracao")

MSG_EXPIROU = (
    "⏰ Seu pedido #{id} expirou porque não foi confirmado em {minutos} minutos e não será separado. "
    "Para pedir de novo, é só mandar o pedido outra vez."
)


async def expirar_pendentes(session: AsyncSession) -> None:
    """Marca como EXPIRADO quem passou do prazo e avisa cada cliente uma vez."""
    # UPDATE ... RETURNING: duas execuções simultâneas nunca expiram (nem avisam) o mesmo pedido
    expirados = await session.execute(
        update(Pedido)
        .where(
            Pedido.cliente_id == Cliente.id,
            Pedido.status == StatusPedido.AGUARDANDO_CONFIRMACAO,
            func.coalesce(Pedido.pendente_desde, Pedido.criado_em)
            < func.now() - timedelta(minutes=settings.pedido_expira_minutos),
        )
        .values(status=StatusPedido.EXPIRADO)
        .returning(Pedido.id, Cliente.telefone)
    )
    avisos = expirados.all()
    await session.commit()
    for pedido_id, telefone in avisos:
        try:
            await _avisar(telefone, pedido_id)
        except Exception:  # um aviso que falha não impede os demais
            log.exception("Falha ao avisar a expiração do pedido %s", pedido_id)


async def _avisar(telefone: str, pedido_id: int) -> None:
    """Avisa pelo canal do cliente: os do Telegram são gravados como "tg:<chat_id>"."""
    texto = MSG_EXPIROU.format(id=pedido_id, minutos=settings.pedido_expira_minutos)
    if not telefone.startswith("tg:"):
        await whatsapp.enviar_texto(telefone, texto)
        return
    chat_id = int(telefone.removeprefix("tg:"))
    if estados.obter(chat_id).pedido_id == pedido_id:
        estados.resetar(chat_id)  # senão o timer da conversa avisaria de novo
    await telegram.enviar_texto(chat_id, texto)


async def rodar_periodicamente(intervalo: float = 60) -> None:
    """Laço do lifespan: expira pendentes a cada `intervalo` segundos."""
    while True:
        await asyncio.sleep(intervalo)
        try:
            async with SessionLocal() as session:
                await expirar_pendentes(session)
        except Exception:
            log.exception("Erro ao expirar pedidos pendentes")
