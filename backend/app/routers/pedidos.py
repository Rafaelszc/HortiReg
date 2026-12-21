import logging
from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.database import get_session
from app.models import Pedido, StatusPedido, TurnoEntrega
from app.routers.auth import get_current_admin
from app.schemas.pedido import MudancaStatus, SelecaoTurno
from app.services import exportacao, geocodificacao, historico, notificacao, pedidos_dia, separacao, turno, whatsapp

log = logging.getLogger("sgv.pedidos")

# Pedidos e dados de clientes só para o administrador autenticado (US-02).
router = APIRouter(prefix="/pedidos", tags=["pedidos"], dependencies=[Depends(get_current_admin)])


@router.get("")
async def listar(session: AsyncSession = Depends(get_session)):
    """Os 50 mais recentes e todo pedido em aberto: um confirmado antigo ainda precisa sair para entrega (US-15)."""
    recentes = select(Pedido.id).order_by(Pedido.id.desc()).limit(50)
    em_aberto = (StatusPedido.AGUARDANDO_CONFIRMACAO, StatusPedido.CONFIRMADO)
    result = await session.scalars(
        select(Pedido)
        .options(selectinload(Pedido.cliente))
        .where(or_(Pedido.id.in_(recentes), Pedido.status.in_(em_aberto)))
        .order_by(Pedido.id.desc())
    )
    pedidos = list(result)
    avisos = await notificacao.situacoes(session, [p.id for p in pedidos])
    return [
        {
            "id": p.id,
            "status": p.status,
            "turno": p.turno,
            "cliente": (p.cliente.nome or p.cliente.telefone) if p.cliente else "Cliente",
            "observacao": p.observacao,
            "criado_em": p.criado_em.isoformat() if p.criado_em else None,
            "notificacao": avisos.get(p.id),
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
        for p in pedidos
    ]


@router.patch("/{pedido_id}/status")
async def mudar_status(
    pedido_id: int,
    mudanca: MudancaStatus,
    background: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
):
    """Marca o pedido confirmado como "saiu para entrega" e avisa o cliente em segundo plano (US-15)."""
    try:
        notificacao_id = await notificacao.mudar_status(session, pedido_id, mudanca.status)
    except notificacao.PedidoNaoEncontrado:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pedido não encontrado.") from None
    except notificacao.MudancaInvalida as erro:
        raise HTTPException(status.HTTP_409_CONFLICT, str(erro)) from None
    background.add_task(notificacao.enviar, notificacao_id)
    return {"id": pedido_id, "status": mudanca.status}


@router.get("/dia")
async def pedidos_do_dia(session: AsyncSession = Depends(get_session)):
    """Pedidos CONFIRMADOS e CARREGADO_NO_TURNO feitos hoje, no fuso da feira (US-12, US-16)."""
    inicio, fim = pedidos_dia.intervalo_de_hoje()
    status_dia = (StatusPedido.CONFIRMADO, StatusPedido.CARREGADO_NO_TURNO)
    result = await session.scalars(
        select(Pedido)
        .options(selectinload(Pedido.cliente))
        .where(Pedido.status.in_(status_dia), Pedido.criado_em >= inicio, Pedido.criado_em < fim)
        .order_by(Pedido.criado_em)
    )
    pedidos = list(result)
    status_geo = await geocodificacao.status_de(session, [p.endereco for p in pedidos])
    return [pedidos_dia.resumo(p) | {"endereco_status": status_geo[p.endereco]} for p in pedidos]


@router.get("/turno")
async def listar_pedidos_do_turno(
    turno_entrega: TurnoEntrega | None = Query(None, alias="turno"),
    session: AsyncSession = Depends(get_session),
):
    """Pedidos carregados no turno de entrega hoje, filtrável por MANHA ou TARDE (US-16)."""
    pedidos = await turno.listar_turno(session, turno_entrega)
    status_geo = await geocodificacao.status_de(session, [p.endereco for p in pedidos])
    return [pedidos_dia.resumo(p) | {"endereco_status": status_geo[p.endereco]} for p in pedidos]


@router.post("/turno")
async def carregar_no_turno(dados: SelecaoTurno, session: AsyncSession = Depends(get_session)):
    """Seleciona pedidos confirmados com endereço validado para o turno de entrega (US-16)."""
    try:
        pedidos = await turno.selecionar_pedidos(session, dados.pedido_ids, dados.turno)
    except turno.PedidoNaoEncontrado as erro:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(erro)) from None
    except (turno.SelecaoInvalida, turno.EnderecoNaoValidado) as erro:
        raise HTTPException(status.HTTP_409_CONFLICT, str(erro)) from None
    status_geo = await geocodificacao.status_de(session, [p.endereco for p in pedidos])
    return [pedidos_dia.resumo(p) | {"endereco_status": status_geo[p.endereco]} for p in pedidos]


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
    """Total de cada produto nos pedidos CONFIRMADOS de hoje (lista de separação, US-13)."""
    return await separacao.consolidar_hoje(session)


@router.get("/separacao/pdf")
async def exportar_pdf(session: AsyncSession = Depends(get_session)):
    """O relatório do dia em PDF (US-14)."""
    linhas = await separacao.consolidar_hoje(session)
    try:
        conteudo = exportacao.pdf(linhas)
    except Exception:
        log.exception("Falha ao gerar o PDF do relatório de separação")
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "Não consegui gerar o PDF. Tente de novo."
        ) from None
    nome = f"separacao-{exportacao.hoje():%Y-%m-%d}.pdf"
    anexo = f'attachment; filename="{nome}"'
    return Response(conteudo, media_type="application/pdf", headers={"Content-Disposition": anexo})


@router.post("/separacao/whatsapp")
async def enviar_por_whatsapp(session: AsyncSession = Depends(get_session)):
    """Envia o relatório do dia ao WhatsApp dos números de administrador, ADMIN_NUMBERS (US-14)."""
    if not settings.admin_list:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "Nenhum número de administrador configurado (ADMIN_NUMBERS)."
        )
    texto = exportacao.mensagem(await separacao.consolidar_hoje(session))
    try:
        for numero in settings.admin_list:
            await whatsapp.enviar_texto(numero, texto)
    except Exception as erro:
        log.warning("Falha ao enviar o relatório de separação: %s", type(erro).__name__)
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            "Não consegui enviar pelo WhatsApp. Confira a conexão e tente de novo.",
        ) from None
    return {"enviados": len(settings.admin_list)}
