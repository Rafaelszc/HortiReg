import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app import models  # noqa: F401  (registra as tabelas no metadata)
from app.config import settings
from app.database import Base, engine
from app.routers import auth, monitor, pedidos, produtos, telegram, webhook
from app.services import estados, expiracao, fila, notificacao, relatorio_diario, telegram_bot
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
        # create_all não altera enum nem tabela já existentes; status novos da US-10, US-15 e US-16
        await conn.execute(text("ALTER TYPE statuspedido ADD VALUE IF NOT EXISTS 'CARREGADO_NO_TURNO'"))
        await conn.execute(text("ALTER TYPE statuspedido ADD VALUE IF NOT EXISTS 'SAIU_PARA_ENTREGA'"))
        await conn.execute(text("ALTER TYPE statuspedido ADD VALUE IF NOT EXISTS 'EXPIRADO'"))
        # nem acrescenta colunas a tabela existente; turno da US-16 e id da mensagem do BUG-06
        await conn.execute(text("ALTER TABLE pedidos ADD COLUMN IF NOT EXISTS turno VARCHAR(20)"))
        await conn.execute(text("ALTER TABLE pedidos ADD COLUMN IF NOT EXISTS mensagem_id VARCHAR(128)"))
        await conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_pedidos_mensagem_id ON pedidos (mensagem_id)"))
    tarefas = [
        asyncio.create_task(expiracao.rodar_periodicamente()),
        asyncio.create_task(fila.rodar_periodicamente(webhook.processar_mensagem)),
        asyncio.create_task(notificacao.rodar_periodicamente()),
        asyncio.create_task(monitor_sessoes.rodar_periodicamente()),
        asyncio.create_task(relatorio_diario.rodar_periodicamente()),
    ]
    if settings.telegram_polling and settings.telegram_bot_token and not settings.telegram_webhook_url:
        tarefas.append(asyncio.create_task(telegram_bot.rodar_polling()))
    yield
    for tarefa in tarefas:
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
