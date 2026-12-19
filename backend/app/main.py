import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app import models  # noqa: F401  (registra as tabelas no metadata)
from app.config import settings
from app.database import Base, engine
from app.routers import auth, monitor, pedidos, produtos, telegram, webhook
from app.services import estados, expiracao, fila, monitor_telegram, telegram_bot
from app.services import monitor as monitor_sessoes

logging.basicConfig(level=logging.INFO)
# Evita spam de getUpdates nos logs e impede exposição do token do bot na URL do Telegram.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.telegram_webhook_url and not settings.telegram_webhook_secret:
        raise RuntimeError("TELEGRAM_WEBHOOK_URL definido sem TELEGRAM_WEBHOOK_SECRET (BUG-07)")
    # Cria as tabelas se não existirem. (Mais tarde: trocar por migrações com Alembic.)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # create_all não altera enum já existente; status novo da US-10
        await conn.execute(text("ALTER TYPE statuspedido ADD VALUE IF NOT EXISTS 'EXPIRADO'"))
    tarefas = [
        asyncio.create_task(expiracao.rodar_periodicamente()),
        asyncio.create_task(fila.rodar_periodicamente(webhook.processar_mensagem)),
        asyncio.create_task(monitor_sessoes.rodar_periodicamente()),
    ]
    tarefa_polling: asyncio.Task | None = None

    def _iniciar_polling() -> None:
        nonlocal tarefa_polling
        if tarefa_polling is None or tarefa_polling.done():
            tarefa_polling = asyncio.create_task(telegram_bot.rodar_polling())
            tarefas.append(tarefa_polling)

    polling_habilitado = settings.telegram_polling and settings.telegram_bot_token and not settings.telegram_webhook_url
    if polling_habilitado:
        _iniciar_polling()
    if settings.telegram_monitor_ativo:
        tarefas.append(
            asyncio.create_task(
                monitor_telegram.rodar_periodicamente(
                    reiniciar_polling=_iniciar_polling if polling_habilitado else None
                )
            )
        )
    yield
    for tarefa in tarefas:
        if not tarefa.done():
            tarefa.cancel()
    estados.limpar_todos()
    await engine.dispose()


app = FastAPI(title="SGV-WA", version="0.1.0", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(webhook.router)
app.include_router(telegram.router)
app.include_router(pedidos.router)
app.include_router(produtos.router)
app.include_router(monitor.router)


@app.get("/health", tags=["infra"])
async def health():
    # versao: tag da imagem em homologação (APP_VERSAO); o deploy confere qual versão está no ar (SCRUM-51)
    return {"status": "ok", "versao": settings.app_versao}
