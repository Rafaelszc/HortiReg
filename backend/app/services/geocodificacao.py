"""Geocodificação e validação do endereço de entrega (US-17).

Converte o endereço do pedido em coordenadas no Nominatim (OpenStreetMap), com cache em `EnderecoGeo`.
Não encontrado ou ambíguo → pedido "endereço a corrigir" e o cliente é avisado. Serviço fora do ar → pedido
fica "pendente" (não é culpa do endereço) e nada vai para o cache.
LGPD: endereço e coordenadas nunca vão para o log.
"""

import asyncio
import logging
import math

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import Cliente, EnderecoGeo, Pedido, StatusGeo, StatusPedido
from app.services.catalogo import normalizar

log = logging.getLogger(__name__)

PRONTO_PARA_ROTA = "PRONTO_PARA_ROTA"
A_CORRIGIR = "A_CORRIGIR"
PENDENTE = "PENDENTE"

MSG_CORRIGIR = (
    "⚠️ Não encontramos o endereço do pedido #{id} no mapa. "
    'Mande de novo com rua, número, bairro e cidade. Exemplo: "Rua das Flores, 120, Catolé, Campina Grande".'
)

_trava = asyncio.Lock()  # Nominatim aceita no máximo 1 requisição por segundo


def chave(endereco: str) -> str:
    return normalizar(endereco)[:255]


def _consulta(endereco: str) -> str:
    """Sem cidade no texto, usa a cidade da feira (o cliente quase nunca escreve)."""
    cidade = settings.geocoder_cidade_padrao.split(",")[0]
    return endereco if normalizar(cidade) in normalizar(endereco) else f"{endereco}, {settings.geocoder_cidade_padrao}"


async def consultar(endereco: str) -> list[tuple[float, float]]:
    """Coordenadas candidatas devolvidas pelo Nominatim. Levanta httpx.HTTPError se o serviço falhar."""
    async with _trava:
        async with httpx.AsyncClient(timeout=settings.geocoder_timeout_segundos) as client:
            r = await client.get(
                f"{settings.geocoder_url}/search",
                params={"q": _consulta(endereco), "format": "jsonv2", "countrycodes": "br", "limit": 3},
                headers={"User-Agent": settings.geocoder_user_agent},
            )
        r.raise_for_status()
        await asyncio.sleep(1)
    return [(float(c["lat"]), float(c["lon"])) for c in r.json()]


def _km(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def classificar(candidatos: list[tuple[float, float]]) -> StatusGeo:
    """O sistema nunca adivinha: candidatos espalhados (ex.: rua com o mesmo nome em dois bairros) = ambíguo."""
    if not candidatos:
        return StatusGeo.NAO_ENCONTRADO
    if any(_km(candidatos[0], c) > settings.geocoder_ambiguo_km for c in candidatos[1:]):
        return StatusGeo.AMBIGUO
    return StatusGeo.OK


def _status_pedido(geo: EnderecoGeo | None) -> str:
    if geo is None:
        return PENDENTE
    return PRONTO_PARA_ROTA if geo.status == StatusGeo.OK else A_CORRIGIR


async def validar(session: AsyncSession, endereco: str | None) -> str:
    """Status do endereço para a rota; consulta o serviço só se a chave não estiver no cache."""
    if not endereco:
        return A_CORRIGIR
    geo = await session.get(EnderecoGeo, chave(endereco))
    if geo is None and settings.geocoder_ativo:
        try:
            candidatos = await consultar(endereco)
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            log.warning("Geocodificação indisponível: %s", type(exc).__name__)
            return PENDENTE
        status = classificar(candidatos)
        lat, lon = candidatos[0] if status == StatusGeo.OK else (None, None)
        geo = EnderecoGeo(chave=chave(endereco), status=status, latitude=lat, longitude=lon)
        session.add(geo)
        await session.commit()
    return _status_pedido(geo)


async def aviso_confirmacao(session: AsyncSession, pedido: Pedido) -> str | None:
    """Chamado depois de confirmar: texto de esclarecimento para o cliente, ou None se o endereço serve."""
    if await validar(session, pedido.endereco) == A_CORRIGIR:
        return MSG_CORRIGIR.format(id=pedido.id)
    return None


async def corrigir_pedidos(session: AsyncSession, cliente: Cliente) -> None:
    """Endereço novo do cliente substitui o dos pedidos confirmados marcados "a corrigir" e é validado."""
    if not cliente.endereco:
        return
    pedidos = list(
        await session.scalars(
            select(Pedido).where(Pedido.cliente_id == cliente.id, Pedido.status == StatusPedido.CONFIRMADO)
        )
    )
    status = await status_de(session, [p.endereco for p in pedidos])
    a_corrigir = [p for p in pedidos if status[p.endereco] == A_CORRIGIR]
    if not a_corrigir:
        return
    for pedido in a_corrigir:
        pedido.endereco = cliente.endereco
    await session.commit()
    await validar(session, cliente.endereco)


async def status_de(session: AsyncSession, enderecos: list[str | None]) -> dict[str | None, str]:
    """Status de vários endereços numa consulta só, sem chamar o serviço (para o painel)."""
    chaves = {e: chave(e) for e in enderecos if e}
    geos = {}
    if chaves:
        consulta = select(EnderecoGeo).where(EnderecoGeo.chave.in_(chaves.values()))
        geos = {g.chave: g for g in await session.scalars(consulta)}
    return {e: (_status_pedido(geos.get(chaves[e])) if e else A_CORRIGIR) for e in enderecos}
