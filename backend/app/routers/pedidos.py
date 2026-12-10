from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_session
from app.models import ItemPedido, Pedido, StatusPedido
from app.routers.auth import get_current_admin
from app.services import geocodificacao, historico, pedidos_dia

# Pedidos e dados de clientes só para o administrador autenticado (US-02).
router = APIRouter(prefix="/pedidos", tags=["pedidos"], dependencies=[Depends(get_current_admin)])


@router.get("")
async def listar(session: AsyncSession = Depends(get_session)):
    result = await session.scalars(
        select(Pedido).options(selectinload(Pedido.cliente)).order_by(Pedido.id.desc()).limit(50)
    )
    return [
        {
            "id": p.id,
            "status": p.status,
            "cliente": (p.cliente.nome or p.cliente.telefone) if p.cliente else "Cliente",
            "observacao": p.observacao,
            "criado_em": p.criado_em.isoformat() if p.criado_em else None,
            "itens": [
                {
                    "nome": i.nome,
                    "quantidade": float(i.quantidade),
                    "unidade": i.unidade,
                    "preco_unitario": float(i.preco_unitario) if i.preco_unitario is not None else None,
                }
                for i in p.itens
            ],
        }
        for p in result
    ]


@router.get("/dia")
async def pedidos_do_dia(session: AsyncSession = Depends(get_session)):
    """Pedidos CONFIRMADOS feitos hoje, no fuso da feira (US-12)."""
    inicio, fim = pedidos_dia.intervalo_de_hoje()
    result = await session.scalars(
        select(Pedido)
        .options(selectinload(Pedido.cliente))
        .where(Pedido.status == StatusPedido.CONFIRMADO, Pedido.criado_em >= inicio, Pedido.criado_em < fim)
        .order_by(Pedido.criado_em)
    )
    pedidos = list(result)
    status = await geocodificacao.status_de(session, [p.endereco for p in pedidos])
    return [pedidos_dia.resumo(p) | {"endereco_status": status[p.endereco]} for p in pedidos]


@router.get("/historico")
async def historico_de_pedidos(
    de: date | None = None,
    ate: date | None = None,
    cliente: str | None = Query(None, max_length=120),
    status: StatusPedido | None = None,
    session: AsyncSession = Depends(get_session),
):
    """Histórico filtrado por data, cliente (nome ou telefone) e status (US-22)."""
    pedidos = await historico.buscar(session, de, ate, cliente, status)
    return [pedidos_dia.resumo(p) for p in pedidos]


@router.get("/separacao")
async def relatorio_separacao(session: AsyncSession = Depends(get_session)):
    """Total de cada produto nos pedidos CONFIRMADOS (lista de separação do dia)."""
    from sqlalchemy import func

    linhas = await session.execute(
        select(ItemPedido.nome, ItemPedido.unidade, func.sum(ItemPedido.quantidade))
        .join(Pedido)
        .where(Pedido.status == StatusPedido.CONFIRMADO)
        .group_by(ItemPedido.nome, ItemPedido.unidade)
        .order_by(ItemPedido.nome)
    )
    return [{"produto": n, "unidade": u, "total": float(t)} for n, u, t in linhas]
