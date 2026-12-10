"""Histórico de pedidos com filtros por data, cliente e status (US-22). Somente leitura."""

from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.models import Cliente, Pedido, StatusPedido

LIMITE = 200  # os mais recentes; filtros mais estreitos chegam aos antigos


def _inicio_do_dia(dia: date) -> datetime:
    return datetime.combine(dia, time.min, tzinfo=timezone(timedelta(hours=settings.fuso_horario_utc)))


async def buscar(
    session: AsyncSession,
    de: date | None = None,
    ate: date | None = None,
    cliente: str | None = None,
    status: StatusPedido | None = None,
) -> list[Pedido]:
    """Pedidos que atendem a todos os filtros informados, do mais recente ao mais antigo. As datas são inclusivas."""
    consulta = select(Pedido).join(Cliente).options(selectinload(Pedido.cliente))
    if de:
        consulta = consulta.where(Pedido.criado_em >= _inicio_do_dia(de))
    if ate:
        consulta = consulta.where(Pedido.criado_em < _inicio_do_dia(ate) + timedelta(days=1))
    if termo := (cliente or "").strip():
        # autoescape: "%" e "_" digitados são texto, não curingas
        consulta = consulta.where(
            or_(Cliente.nome.icontains(termo, autoescape=True), Cliente.telefone.icontains(termo, autoescape=True))
        )
    if status:
        consulta = consulta.where(Pedido.status == status)
    return list(await session.scalars(consulta.order_by(Pedido.criado_em.desc(), Pedido.id.desc()).limit(LIMITE)))
