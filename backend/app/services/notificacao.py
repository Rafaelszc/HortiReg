"""Mudança de status do pedido pelo painel e aviso ao cliente, no canal em que ele pediu (US-15).

O aviso é gravado junto com a mudança de status. Se o envio falhar, um laço em segundo plano reenvia; esgotados os
reenvios, o painel mostra "notificação pendente".
"""

import asyncio
import logging
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import SessionLocal
from app.models import Cliente, Notificacao, Pedido, SituacaoNotificacao, StatusPedido
from app.services import estados, security, telegram, whatsapp

log = logging.getLogger("sgv.notificacao")

# Status que o painel pode definir: de qual status o pedido precisa vir e o texto enviado ao cliente
ORIGEM = {StatusPedido.SAIU_PARA_ENTREGA: StatusPedido.CONFIRMADO}
MENSAGENS = {StatusPedido.SAIU_PARA_ENTREGA: "🚚 Seu pedido #{id} saiu para entrega! Já já chega aí."}

ROTULOS = {
    StatusPedido.AGUARDANDO_CONFIRMACAO: "aguardando confirmação",
    StatusPedido.CONFIRMADO: "confirmado",
    StatusPedido.CARREGADO_NO_TURNO: "carregado no turno",
    StatusPedido.SAIU_PARA_ENTREGA: "em rota de entrega",
    StatusPedido.CANCELADO: "cancelado",
    StatusPedido.ENTREGUE: "entregue",
    StatusPedido.EXPIRADO: "expirado",
}


class PedidoNaoEncontrado(Exception):
    pass


class MudancaInvalida(Exception):
    """O status atual do pedido não permite a mudança; a mensagem vai para o painel."""


async def mudar_status(session: AsyncSession, pedido_id: int, novo: StatusPedido) -> int:
    """Muda o status e grava o aviso na mesma transação. Devolve o id da notificação."""
    # UPDATE condicional: dois cliques, ou o cliente cancelando ao mesmo tempo, nunca geram aviso indevido
    cliente_id = await session.scalar(
        update(Pedido)
        .where(Pedido.id == pedido_id, Pedido.status == ORIGEM.get(novo))
        .values(status=novo)
        .returning(Pedido.cliente_id)
    )
    if cliente_id is None:
        atual = await session.scalar(select(Pedido.status).where(Pedido.id == pedido_id))
        if atual is None:
            raise PedidoNaoEncontrado
        raise MudancaInvalida(f"O pedido #{pedido_id} está {ROTULOS[atual]}; essa mudança de status não é permitida.")
    notificacao = Notificacao(pedido_id=pedido_id, status_pedido=novo, proxima_tentativa_em=security.agora())
    session.add(notificacao)
    telefone = await session.scalar(select(Cliente.telefone).where(Cliente.id == cliente_id))
    await session.commit()

    if telefone.startswith("tg:"):
        chat_id = int(telefone.removeprefix("tg:"))
        if estados.obter(chat_id).pedido_id == pedido_id:
            estados.resetar(chat_id)  # a conversa não edita mais um pedido que já saiu
    return notificacao.id


async def situacoes(session: AsyncSession, pedido_ids: list[int]) -> dict[int, SituacaoNotificacao]:
    """Situação do último aviso de cada pedido (para o painel)."""
    consulta = (
        select(Notificacao.pedido_id, Notificacao.situacao)
        .where(Notificacao.pedido_id.in_(pedido_ids))
        .order_by(Notificacao.id)
    )
    return {pedido_id: situacao for pedido_id, situacao in await session.execute(consulta)}


async def _enviar_texto(telefone: str, texto: str) -> None:
    """Os clientes do Telegram são gravados como "tg:<chat_id>"."""
    if telefone.startswith("tg:"):
        await telegram.enviar_texto(int(telefone.removeprefix("tg:")), texto)
    else:
        await whatsapp.enviar_texto(telefone, texto)


async def enviar(notificacao_id: int) -> None:
    """Tenta enviar um aviso cuja hora chegou: sucesso encerra; falha agenda o reenvio ou desiste."""
    async with SessionLocal() as session:
        agora = security.agora()
        reservada = await session.scalar(
            update(Notificacao)
            .where(
                Notificacao.id == notificacao_id,
                Notificacao.situacao == SituacaoNotificacao.PENDENTE,
                Notificacao.proxima_tentativa_em <= agora,
            )
            .values(
                tentativas=Notificacao.tentativas + 1,
                proxima_tentativa_em=agora + timedelta(seconds=settings.fila_reserva_segundos),
            )
            .returning(Notificacao.id)
        )
        await session.commit()
        if reservada is None:
            return  # já enviada ou sendo enviada por outro processamento

        notificacao = await session.get(Notificacao, notificacao_id)
        telefone = await session.scalar(
            select(Cliente.telefone).join(Pedido).where(Pedido.id == notificacao.pedido_id)
        )
        texto = MENSAGENS[notificacao.status_pedido].format(id=notificacao.pedido_id)
        await session.commit()  # não segura a conexão do banco durante o envio
        try:
            await _enviar_texto(telefone, texto)
        except Exception as erro:
            # Só o tipo: a mensagem do httpx traz a URL, que no Telegram contém o token do bot
            log.warning(
                "Aviso do pedido %s falhou (%s) na tentativa %s",
                notificacao.pedido_id, type(erro).__name__, notificacao.tentativas,
            )
            if notificacao.tentativas > settings.notificacao_reenvios:
                notificacao.situacao = SituacaoNotificacao.FALHOU
            else:
                espera = settings.notificacao_espera_segundos * 2 ** (notificacao.tentativas - 1)
                notificacao.proxima_tentativa_em = security.agora() + timedelta(seconds=espera)
        else:
            notificacao.situacao = SituacaoNotificacao.ENVIADA
        await session.commit()


async def reenviar_pendentes() -> None:
    async with SessionLocal() as session:
        ids = (
            await session.scalars(
                select(Notificacao.id)
                .where(
                    Notificacao.situacao == SituacaoNotificacao.PENDENTE,
                    Notificacao.proxima_tentativa_em <= security.agora(),
                )
                .order_by(Notificacao.id)
            )
        ).all()
    for notificacao_id in ids:
        await enviar(notificacao_id)


async def rodar_periodicamente() -> None:
    """Laço do lifespan: reenvia os avisos pendentes a cada `fila_intervalo_segundos`."""
    while True:
        await asyncio.sleep(settings.fila_intervalo_segundos)
        try:
            await reenviar_pendentes()
        except Exception:
            log.exception("Erro ao reenviar os avisos de status")
