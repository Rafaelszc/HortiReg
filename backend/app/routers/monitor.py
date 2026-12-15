from fastapi import APIRouter, Depends

from app.routers.auth import get_current_admin
from app.services import monitor

router = APIRouter(prefix="/monitor", tags=["monitor"], dependencies=[Depends(get_current_admin)])


@router.get("/canais")
async def canais():
    """Situação das sessões de WhatsApp e Telegram, para o alerta do painel (DA-DISP-I3-02)."""
    return monitor.situacao()
