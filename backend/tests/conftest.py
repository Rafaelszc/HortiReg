"""Fixtures: banco de teste real (Postgres) e Gemini/WhatsApp falsos."""

import asyncio
import itertools
import re
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app import models  # noqa: F401
from app.config import settings
from app.database import Base
from app.main import app
from app.models import Admin, Cliente, Produto
from app.schemas.pedido import EnderecoExtraido, ItemExtraido, PedidoExtraido
from app.services import (
    alertas,
    estados,
    geocodificacao,
    llm,
    monitor_telegram,
    security,
    telegram,
    telegram_bot,
    whatsapp,
)

LOGIN = "admin"
SENHA = "senha-de-teste-123"
TELEFONE = "5583999990000"
ENDERECO = "Rua das Flores, 120, Catolé, Campina Grande"

# Engine própria e sem pool: cada rodar() usa um loop novo, e o app usa o dele no TestClient.
_engine = create_async_engine(settings.database_url, poolclass=NullPool)
_Sessao = async_sessionmaker(_engine, expire_on_commit=False)


def rodar(fn: Callable[[Any], Awaitable[Any]]) -> Any:
    """Executa fn(session) num loop próprio e fecha as conexões ao final."""

    async def _run():
        async with _Sessao() as session:
            return await fn(session)

    return asyncio.run(_run())


async def _recriar_schema(_session) -> None:
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)


@pytest.fixture(scope="session", autouse=True)
def schema():
    rodar(_recriar_schema)


@pytest.fixture(autouse=True)
def banco_limpo(schema):
    tabelas = ", ".join(t.name for t in Base.metadata.sorted_tables)

    async def _limpar(session):
        await session.execute(text(f"TRUNCATE {tabelas} RESTART IDENTITY CASCADE"))
        await session.commit()

    rodar(_limpar)
    estados.limpar_todos()
    alertas.limpar_estado()
    llm.limpar_status()
    telegram_bot.limpar_status_polling()
    monitor_telegram.limpar_status()


@pytest.fixture(autouse=True)
def sem_segredos_do_env(monkeypatch):
    """BUG-09: backend/.env não vaza para os testes; quem testa o token liga explicitamente."""
    monkeypatch.setattr(settings, "webhook_token", "")
    monkeypatch.setattr(settings, "telegram_webhook_secret", "")


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def admin():
    async def _criar(session):
        session.add(Admin(login=LOGIN, senha_hash=security.hash_senha(SENHA)))
        await session.commit()

    rodar(_criar)


@pytest.fixture
def token(client, admin):
    r = client.post("/auth/login", json={"login": LOGIN, "senha": SENHA})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def catalogo():
    async def _criar(session):
        session.add_all(
            [
                Produto(nome="tomate", unidade="kg", preco=Decimal("6.50")),
                Produto(nome="banana", unidade="caixa", preco=Decimal("32.00")),
                Produto(nome="macaxeira", unidade="kg", preco=Decimal("5.00"), ativo=False),
            ]
        )
        await session.commit()

    rodar(_criar)


@pytest.fixture
def cliente_com_endereco():
    """Cliente do TELEFONE com endereço salvo: sem ele o pedido não pode ser confirmado (US-11)."""

    async def _criar(session):
        session.add(Cliente(telefone=TELEFONE, nome="Maria", endereco=ENDERECO))
        await session.commit()

    rodar(_criar)


@pytest.fixture(autouse=True)
def geo_fake(monkeypatch):
    """Nominatim falso (US-17), ligado em todo teste para nenhum chamar a rede. Padrão: endereço encontrado."""
    estado: dict[str, Any] = {"candidatos": [(-7.2306, -35.8811)], "chamadas": 0, "fora_do_ar": False}

    async def consultar(endereco: str) -> list[tuple[float, float]]:
        estado["chamadas"] += 1
        if estado["fora_do_ar"]:
            raise httpx.ConnectError("Nominatim fora do ar")
        return estado["candidatos"]

    monkeypatch.setattr(geocodificacao, "consultar", consultar)
    return estado


@pytest.fixture
def whatsapp_fake(monkeypatch):
    """Guarda as mensagens enviadas em vez de chamar a Evolution API."""
    enviadas: list[tuple[str, str]] = []

    async def enviar_texto(numero: str, texto: str) -> None:
        enviadas.append((numero, texto))

    monkeypatch.setattr(whatsapp, "enviar_texto", enviar_texto)
    return enviadas


@pytest.fixture
def telegram_fake(monkeypatch):
    """Guarda mensagens e callbacks enviados em vez de chamar a Bot API do Telegram."""
    estado: dict[str, Any] = {
        "enviadas": [],
        "callbacks": [],
        "audio_dados": b"audio-telegram-falso",
        "audio_erro": None,
        "audio_baixados": 0,
    }

    async def enviar_texto(chat_id: int | str, texto: str, parse_mode=None, reply_markup=None) -> dict:
        estado["enviadas"].append((chat_id, texto, reply_markup))
        return {"ok": True}

    async def responder_callback(callback_query_id: str, texto=None) -> dict:
        estado["callbacks"].append((callback_query_id, texto))
        return {"ok": True}

    async def baixar_audio(file_id: str) -> bytes:
        estado["audio_baixados"] += 1
        if estado["audio_erro"]:
            raise estado["audio_erro"]
        return estado["audio_dados"]

    monkeypatch.setattr(telegram, "enviar_texto", enviar_texto)
    monkeypatch.setattr(telegram, "responder_callback", responder_callback)
    monkeypatch.setattr(telegram, "baixar_audio", baixar_audio)
    return estado


@pytest.fixture
def llm_fake(monkeypatch):
    """Gemini falso: devolve os itens configurados em `resposta`."""
    estado: dict[str, Any] = {"resposta": PedidoExtraido(), "chamadas": 0, "erro": None, "demora": 0}

    async def extrair_pedido(texto=None, audio=None, audio_mime="audio/ogg"):
        estado["chamadas"] += 1
        estado["texto"] = texto
        estado["audio"] = audio
        estado["audio_mime"] = audio_mime
        if estado["erro"]:
            raise estado["erro"]
        await asyncio.sleep(estado["demora"])
        return estado["resposta"]

    monkeypatch.setattr(llm, "extrair_pedido", extrair_pedido)

    def responder(*itens: tuple[str, float, str], endereco: dict | None = None) -> None:
        estado["resposta"] = PedidoExtraido(
            itens=[ItemExtraido(nome=n, quantidade=q, unidade=u) for n, q, u in itens],
            endereco=EnderecoExtraido(**endereco) if endereco else None,
        )

    estado["responder"] = responder
    return estado


@pytest.fixture
def audio_fake(monkeypatch):
    """Evolution falsa para o download do áudio: `dados` é o conteúdo; `erro`, se definido, é lançado."""
    estado: dict[str, Any] = {"dados": b"audio-falso", "erro": None, "baixados": 0}

    async def baixar_audio(message_key: dict) -> bytes:
        estado["baixados"] += 1
        if estado["erro"]:
            raise estado["erro"]
        return estado["dados"]

    monkeypatch.setattr(whatsapp, "baixar_audio", baixar_audio)
    return estado


def itens_do_texto(texto: str) -> list[tuple[str, float, str]]:
    """'"2 kg de tomate" e "1 caixa de banana"' -> [("tomate", 2.0, "kg"), ("banana", 1.0, "caixa")]."""
    itens = []
    for trecho in re.findall(r'"([^"]+)"', texto):
        qtd, unidade, nome = re.fullmatch(r"(\S+) (\S+) de (.+)", trecho).groups()
        itens.append((nome, float(qtd), unidade))
    return itens


_ids = itertools.count(1)


def mensagem(texto: str, telefone: str = TELEFONE, msg_id: str | None = None) -> dict:
    """Evento messages.upsert da Evolution API com uma mensagem de texto (id novo a cada chamada)."""
    return {
        "event": "messages.upsert",
        "data": {
            "key": {"remoteJid": f"{telefone}@s.whatsapp.net", "fromMe": False, "id": msg_id or f"MSG{next(_ids)}"},
            "pushName": "Maria",
            "message": {"conversation": texto},
        },
    }


def mensagem_audio(
    segundos: int | None = 30, mimetype: str = "audio/ogg; codecs=opus", telefone: str = TELEFONE
) -> dict:
    """Evento messages.upsert com uma nota de voz (audioMessage no lugar do texto)."""
    evento = mensagem("", telefone)
    audio = {"mimetype": mimetype, "ptt": True}
    if segundos is not None:
        audio["seconds"] = segundos
    evento["data"]["message"] = {"audioMessage": audio}
    return evento


@pytest.fixture
def relogio(monkeypatch):
    """Relógio controlável para testar bloqueio e expiração."""
    estado = {"agora": datetime.now(UTC)}
    monkeypatch.setattr(security, "agora", lambda: estado["agora"])
    return estado
