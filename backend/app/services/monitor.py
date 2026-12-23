"""Saúde das sessões de mensageria: detecta a queda, tenta reconectar e alerta o admin (DA-DISP-I3-02).

Os tempos saem dos logs "sgv.monitor" (queda detectada, tentativa de reconexão, alerta e recuperação).
O estado fica em memória: com a API reiniciada, a queda é detectada de novo na primeira verificação.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.config import settings
from app.services import security, telegram, whatsapp

log = logging.getLogger("sgv.monitor")

NOMES = {"whatsapp": "WhatsApp", "telegram": "Telegram"}


@dataclass
class Canal:
    conectado: bool = True
    estado: str = "open"
    desde: datetime | None = None  # momento em que a queda foi detectada
    alerta: bool = False


_canais: dict[str, Canal] = {}


def limpar() -> None:
    _canais.clear()


def situacao() -> list[dict]:
    """Estado de cada canal monitorado, no formato do painel."""
    return [
        {
            "canal": nome,
            "conectado": c.conectado,
            "desde": c.desde.isoformat() if c.desde else None,
            "alerta": c.alerta,
            "mensagem": _mensagem(nome, c),
        }
        for nome, c in _canais.items()
    ]


def _mensagem(nome: str, canal: Canal) -> str | None:
    if canal.conectado:
        return None
    if not canal.alerta:
        return f"A conexão com o {NOMES[nome]} caiu. Tentando reconectar…"
    ajuda = (
        "Abra a Evolution API e confira se é preciso ler o QR code de novo."
        if nome == "whatsapp"
        else "Confira o token do bot, o endereço do webhook e a internet do servidor."
    )
    return f"Não foi possível reconectar o {NOMES[nome]}. Os pedidos não estão chegando. {ajuda}"


async def _estado_whatsapp() -> str:
    return await whatsapp.estado_sessao()


async def _reconectar_whatsapp(estado: str, fora_ha: timedelta) -> None:
    if estado == "close":
        await whatsapp.conectar_sessao()
    elif estado == "connecting" and fora_ha >= timedelta(seconds=settings.monitor_reiniciar_segundos):
        await whatsapp.reiniciar_sessao()  # travada em "connecting"
    # "indisponivel": a Evolution não responde; não há a quem pedir a reconexão (o Docker reinicia o container)


async def _estado_telegram() -> str:
    """"open" se o bot responde e, no modo webhook, se o Telegram ainda aponta para a nossa URL."""
    await telegram.obter_me()
    if settings.telegram_webhook_url:
        info = (await telegram.info_webhook()).get("result", {})
        if info.get("url") != settings.telegram_webhook_url:
            return "sem_webhook"
    return "open"


async def _reconectar_telegram(estado: str, fora_ha: timedelta) -> None:
    # No polling o próprio laço insiste a cada 5 s; só o webhook precisa ser registrado de novo
    if estado == "sem_webhook":
        await telegram.configurar_webhook(
            settings.telegram_webhook_url, secret_token=settings.telegram_webhook_secret or None
        )


Consulta = Callable[[], Awaitable[str]]
Reconexao = Callable[[str, timedelta], Awaitable[None]]


async def _consultar(consulta: Consulta) -> str:
    try:
        return await consulta()
    except Exception as erro:
        # Só o tipo: a mensagem do httpx traz a URL, que no Telegram contém o token do bot
        log.warning("Falha ao consultar a sessão: %s", type(erro).__name__)
        return "indisponivel"


async def _verificar_canal(nome: str, consulta: Consulta, reconectar: Reconexao) -> None:
    estado = await _consultar(consulta)
    canal = _canais.setdefault(nome, Canal())
    agora = security.agora()
    canal.estado = estado

    if estado == "open":
        if not canal.conectado:
            log.info("Canal %s reconectado %.0fs após a detecção da queda", nome, (agora - canal.desde).total_seconds())
        canal.conectado, canal.desde, canal.alerta = True, None, False
        return

    if canal.conectado:
        canal.conectado, canal.desde = False, agora
        log.warning("Queda detectada no canal %s (estado=%s)", nome, estado)

    fora_ha = agora - canal.desde
    if not canal.alerta and fora_ha >= timedelta(seconds=settings.monitor_alerta_segundos):
        canal.alerta = True
        log.error("ALERTA: canal %s sem reconectar há %.0fs", nome, fora_ha.total_seconds())

    try:
        log.info("Tentando reconectar o canal %s (estado=%s)", nome, estado)
        await reconectar(estado, fora_ha)
    except Exception as erro:
        log.warning("Tentativa de reconexão do canal %s falhou: %s", nome, type(erro).__name__)


async def verificar() -> None:
    """Uma rodada de verificação dos canais configurados."""
    tarefas = []
    if settings.evolution_api_key:
        tarefas.append(_verificar_canal("whatsapp", _estado_whatsapp, _reconectar_whatsapp))
    if settings.telegram_bot_token:
        tarefas.append(_verificar_canal("telegram", _estado_telegram, _reconectar_telegram))
    await asyncio.gather(*tarefas)


async def rodar_periodicamente() -> None:
    """Laço do lifespan."""
    while True:
        await asyncio.sleep(settings.monitor_intervalo_segundos)
        try:
            await verificar()
        except Exception:
            log.exception("Erro ao verificar as sessões")
