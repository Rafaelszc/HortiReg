"""Nova tentativa quando o envio de uma resposta falha de um jeito que não duplica a mensagem (RK-09)."""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any

import httpx

from app.config import settings

log = logging.getLogger("sgv.envio")

# O servidor recusou antes de entregar. Tempo esgotado na leitura fica de fora: a mensagem pode ter saído.
STATUS_TRANSITORIOS = {429, 502, 503, 504}


def _transitoria(erro: Exception) -> bool:
    if isinstance(erro, (httpx.ConnectError, httpx.ConnectTimeout)):
        return True
    return isinstance(erro, httpx.HTTPStatusError) and erro.response.status_code in STATUS_TRANSITORIOS


async def com_retentativa(enviar: Callable[[], Awaitable[Any]]) -> Any:
    for tentativa in range(1, settings.envio_tentativas):
        try:
            return await enviar()
        except Exception as erro:
            if not _transitoria(erro):
                raise
            # Só o tipo: a URL do Telegram contém o token do bot
            log.warning("Envio falhou (%s) na tentativa %s", type(erro).__name__, tentativa)
            await asyncio.sleep(settings.envio_espera_segundos * tentativa)
    return await enviar()
