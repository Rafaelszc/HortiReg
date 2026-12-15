import base64

import httpx

from app.config import settings
from app.services import envio


def _headers() -> dict[str, str]:
    return {"apikey": settings.evolution_api_key}


async def enviar_texto(numero: str, texto: str) -> None:
    """Envia uma mensagem de texto via Evolution API."""
    url = f"{settings.evolution_url}/message/sendText/{settings.evolution_instance}"

    async def _enviar() -> None:
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(url, headers=_headers(), json={"number": numero, "text": texto})
            r.raise_for_status()

    await envio.com_retentativa(_enviar)


async def baixar_audio(message_key: dict) -> bytes:
    """Pede à Evolution API o áudio de uma mensagem (em base64) e devolve os bytes."""
    url = f"{settings.evolution_url}/chat/getBase64FromMediaMessage/{settings.evolution_instance}"
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(
            url, headers=_headers(), json={"message": {"key": message_key}, "convertToMp4": False}
        )
        r.raise_for_status()
        return base64.b64decode(r.json()["base64"])


async def _instancia(metodo: str, acao: str) -> dict:
    url = f"{settings.evolution_url}/instance/{acao}/{settings.evolution_instance}"
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.request(metodo, url, headers=_headers())
        r.raise_for_status()
        return r.json()


async def estado_sessao() -> str:
    """Estado da sessão do WhatsApp na Evolution: "open", "connecting" ou "close"."""
    return (await _instancia("GET", "connectionState"))["instance"].get("state") or "close"


async def conectar_sessao() -> None:
    await _instancia("GET", "connect")


async def reiniciar_sessao() -> None:
    await _instancia("POST", "restart")
