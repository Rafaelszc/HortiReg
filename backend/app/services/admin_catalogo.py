"""Catálogo gerenciado por mensagem do administrador (US-18).

A alteração entendida é repetida ao admin e só é aplicada depois do "sim". Quem chama já conferiu que o autor é um
número (ou chat) autorizado. Sem comando de catálogo na mensagem, devolve None e o fluxo de pedido segue.
"""

import math
from collections.abc import Awaitable, Callable
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AlteracaoCatalogo, Produto
from app.schemas.catalogo import AcaoCatalogo, ComandoCatalogo
from app.schemas.produto import ProdutoIn, ProdutoPatch
from app.services import produtos, security
from app.services.catalogo import brl, normalizar

PRAZO = timedelta(minutes=10)
PRECO_MAXIMO = 99_999_999

SIM = {"1", "sim", "s", "confirmo", "confirmar", "ok"}
NAO = {"3", "nao", "não", "n", "cancelar", "cancela"}

PERGUNTA = "Responda *sim* para aplicar ou *não* para descartar."
EXEMPLO = 'Exemplo: "mudar preço da banana para 6,50".'
MSG_APLICADA = "✅ Pronto: {descricao}"
MSG_DESCARTADA = "Certo, nada foi alterado."
MSG_EXPIRADA = "Essa confirmação expirou e nada foi alterado. Mande o comando de novo."

# Opções que sozinhas não são comando de catálogo; evita uma chamada à IA a cada resposta de pedido
_RESPOSTAS = SIM | NAO | {"2", "corrigir", "editar"}


async def tratar(
    session: AsyncSession, autor: str, texto: str | None, extrair: Callable[[], Awaitable[ComandoCatalogo | None]]
) -> str | None:
    """Resposta ao admin, "" se o aviso já foi enviado por `extrair` (ele devolveu None), ou None se não é catálogo."""
    resposta = (texto or "").strip().lower().rstrip(".!")
    pendente = await session.get(AlteracaoCatalogo, autor)

    if pendente is not None and resposta in SIM | NAO:
        expirada = security.agora() - pendente.criado_em > PRAZO
        await session.delete(pendente)
        if expirada:
            await session.commit()
            return MSG_EXPIRADA
        if resposta in NAO:
            await session.commit()
            return MSG_DESCARTADA
        return await _aplicar(session, pendente)

    if resposta in _RESPOSTAS or resposta.replace(",", "").isdigit():
        return None

    comando = await extrair()
    if comando is None:
        return ""
    # Qualquer outra mensagem descarta a proposta anterior: um "sim" posterior não pode aplicar algo esquecido
    await session.execute(delete(AlteracaoCatalogo).where(AlteracaoCatalogo.autor == autor))
    if comando.acao == AcaoCatalogo.NENHUMA:
        await session.commit()
        return None
    return await _propor(session, autor, comando)


async def _esclarecer(session: AsyncSession, motivo: str) -> str:
    await session.commit()
    return f"{motivo} Nada foi alterado.\n{EXEMPLO}"


def _preco(valor: float | None) -> Decimal | None:
    if valor is None or not math.isfinite(valor) or not 0 < valor <= PRECO_MAXIMO:
        return None
    preco = Decimal(str(valor)).quantize(Decimal("0.01"))
    return preco or None


async def _propor(session: AsyncSession, autor: str, comando: ComandoCatalogo) -> str:
    nome = " ".join((comando.produto or "").split())[:120]
    if not nome:
        return await _esclarecer(session, "Não entendi qual é o produto.")
    catalogo = list(await session.scalars(select(Produto).order_by(Produto.nome)))
    alvo = normalizar(nome)
    produto = next((p for p in catalogo if normalizar(p.nome) == alvo), None)
    preco = _preco(comando.preco)

    if comando.acao == AcaoCatalogo.CADASTRAR:
        if produto is not None:
            return await _esclarecer(session, f"{produto.nome} já está no catálogo.")
        if preco is None:
            return await _esclarecer(session, f"Qual é o preço de {nome}?")
        unidade = " ".join((comando.unidade or "kg").split())[:20]
        descricao = f"cadastrar {nome} ({unidade}) por {brl(preco)}"
    else:
        if produto is None:
            # Nome parcial nunca é adivinhado: "banana" pode ser "banana prata" ou "banana nanica"
            parecidos = [p.nome for p in catalogo if set(alvo.split()) & set(normalizar(p.nome).split())]
            if parecidos:
                return await _esclarecer(
                    session, f"Qual produto você quis dizer: {', '.join(parecidos)}? Repita com o nome completo."
                )
            return await _esclarecer(session, f"Não encontrei {nome} no catálogo.")
        if comando.unidade and normalizar(comando.unidade) != normalizar(produto.unidade):
            return await _esclarecer(
                session, f"{produto.nome} é vendido por {produto.unidade}, não por {comando.unidade}."
            )
        nome, unidade = produto.nome, produto.unidade
        if comando.acao == AcaoCatalogo.ALTERAR_PRECO:
            if preco is None:
                return await _esclarecer(session, f"Qual é o novo preço de {nome}?")
            descricao = f"preço de {nome} ({unidade}): {brl(produto.preco)} → {brl(preco)}"
        else:
            preco = None
            descricao = f"{comando.acao.value} {nome} ({unidade})"

    session.add(
        AlteracaoCatalogo(
            autor=autor,
            acao=comando.acao.value,
            produto_id=produto.id if produto else None,
            nome=nome,
            unidade=unidade,
            preco=preco,
            descricao=descricao,
            criado_em=security.agora(),
        )
    )
    await session.commit()
    return f"Entendi esta alteração:\n• {descricao}\n\n{PERGUNTA}"


async def _aplicar(session: AsyncSession, alteracao: AlteracaoCatalogo) -> str:
    acao = AcaoCatalogo(alteracao.acao)
    if acao == AcaoCatalogo.CADASTRAR:
        try:
            await produtos.criar(
                session, ProdutoIn(nome=alteracao.nome, unidade=alteracao.unidade, preco=alteracao.preco)
            )
        except produtos.ProdutoDuplicado:
            return await _esclarecer(session, f"{alteracao.nome} já está no catálogo.")
    else:
        ativo = {AcaoCatalogo.INATIVAR: False, AcaoCatalogo.REATIVAR: True}.get(acao)
        await produtos.atualizar(session, alteracao.produto_id, ProdutoPatch(preco=alteracao.preco, ativo=ativo))
    return MSG_APLICADA.format(descricao=alteracao.descricao)
