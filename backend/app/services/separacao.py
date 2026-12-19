"""Relatório consolidado de separação do dia (US-13)."""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ItemPedido, Pedido, StatusPedido
from app.services import pedidos_dia
from app.services.catalogo import normalizar


async def consolidar_hoje(session: AsyncSession) -> list[dict]:
    """Total por produto e unidade dos pedidos CONFIRMADOS de hoje.

    Nunca converte unidades: o mesmo produto em kg e em caixa sai em linhas separadas (não há regra cadastrada).
    """
    inicio, fim = pedidos_dia.intervalo_de_hoje()
    itens = await session.scalars(
        select(ItemPedido)
        .join(Pedido)
        .where(Pedido.status == StatusPedido.CONFIRMADO, Pedido.criado_em >= inicio, Pedido.criado_em < fim)
        .order_by(ItemPedido.id)
    )
    totais: dict[tuple[str, str], list] = {}
    for item in itens:
        # "Maçã" e "maca" são o mesmo produto; o relatório mostra a primeira grafia recebida
        chave = (normalizar(item.nome), normalizar(item.unidade))
        linha = totais.setdefault(chave, [item.nome, item.unidade, Decimal(0)])
        linha[2] += item.quantidade
    return [
        {"produto": nome, "unidade": unidade, "total": float(total)}
        for _, (nome, unidade, total) in sorted(totais.items())
    ]
