"""Seleção de pedidos confirmados para um turno de entrega (US-16 / SCRUM-40).

Turnos: MANHA e TARDE. Só pedidos CONFIRMADOS com endereço validado (PRONTO_PARA_ROTA na US-17)
podem ser carregados no turno; depois de carregados, o cliente não pode mais alterá-los.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Pedido, StatusPedido, TurnoEntrega
from app.services import estados, geocodificacao, pedidos_dia

ROTULOS_TURNO = {
    TurnoEntrega.MANHA.value: "manhã",
    TurnoEntrega.TARDE.value: "tarde",
}

MSG_BLOQUEADO_TURNO = (
    "🚚 O pedido #{id} já foi carregado no turno da {turno} e não pode mais ser alterado."
)


class PedidoNaoEncontrado(Exception):
    """Algum dos pedidos informados não existe."""


class SelecaoInvalida(Exception):
    """Algum dos pedidos não está em status CONFIRMADO."""


class EnderecoNaoValidado(Exception):
    """Algum dos pedidos não tem endereço geocodificado/validado (US-17)."""

    def __init__(self, pedido_ids: list[int]):
        self.pedido_ids = pedido_ids
        numeros = ", ".join(f"#{i}" for i in pedido_ids)
        verbo = "está" if len(pedido_ids) == 1 else "estão"
        super().__init__(
            f"Não é possível carregar no turno: o(s) pedido(s) {numeros} {verbo} com endereço a corrigir."
        )


def rotulo_turno(turno: str | None) -> str:
    return ROTULOS_TURNO.get(turno or "", turno or "")


def mensagem_bloqueio(pedido: Pedido) -> str:
    return MSG_BLOQUEADO_TURNO.format(id=pedido.id, turno=rotulo_turno(pedido.turno))


async def selecionar_pedidos(
    session: AsyncSession, pedido_ids: list[int], turno: TurnoEntrega
) -> list[Pedido]:
    """Carrega os pedidos selecionados no turno escolhido, validando status e geocodificação."""
    pedidos = list(
        await session.scalars(
            select(Pedido)
            .options(selectinload(Pedido.cliente))
            .where(Pedido.id.in_(pedido_ids))
            .order_by(Pedido.id)
        )
    )
    encontrados = {p.id for p in pedidos}
    faltantes = [i for i in pedido_ids if i not in encontrados]
    if faltantes:
        numeros = ", ".join(f"#{i}" for i in faltantes)
        raise PedidoNaoEncontrado(f"Pedido(s) não encontrado(s): {numeros}.")

    nao_confirmados = [p.id for p in pedidos if p.status != StatusPedido.CONFIRMADO]
    if nao_confirmados:
        numeros = ", ".join(f"#{i}" for i in nao_confirmados)
        raise SelecaoInvalida(
            f"Apenas pedidos confirmados podem ser carregados no turno (inválido(s): {numeros})."
        )

    status_geo = await geocodificacao.status_de(session, [p.endereco for p in pedidos])
    sem_geo = [p.id for p in pedidos if status_geo[p.endereco] != geocodificacao.PRONTO_PARA_ROTA]
    if sem_geo:
        raise EnderecoNaoValidado(sem_geo)

    for pedido in pedidos:
        pedido.status = StatusPedido.CARREGADO_NO_TURNO
        pedido.turno = turno.value
    await session.commit()

    # Se algum cliente do Telegram estava editando esse pedido, encerra a edição imediatamente
    for pedido in pedidos:
        telefone = pedido.cliente.telefone if pedido.cliente else ""
        if telefone.startswith("tg:"):
            chat_id = int(telefone.removeprefix("tg:"))
            if estados.obter(chat_id).pedido_id == pedido.id:
                estados.resetar(chat_id)

    return pedidos


async def listar_turno(session: AsyncSession, turno: TurnoEntrega | None = None) -> list[Pedido]:
    """Pedidos carregados no turno de entrega hoje (filtro opcional por MANHA/TARDE)."""
    inicio, fim = pedidos_dia.intervalo_de_hoje()
    consulta = (
        select(Pedido)
        .options(selectinload(Pedido.cliente))
        .where(
            Pedido.status == StatusPedido.CARREGADO_NO_TURNO,
            Pedido.criado_em >= inicio,
            Pedido.criado_em < fim,
        )
        .order_by(Pedido.criado_em)
    )
    if turno is not None:
        consulta = consulta.where(Pedido.turno == turno.value)
    return list(await session.scalars(consulta))
