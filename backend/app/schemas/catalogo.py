"""Comando de catálogo que a LLM extrai da mensagem do administrador (US-18)."""

from enum import Enum

from pydantic import BaseModel, Field


class AcaoCatalogo(str, Enum):
    NENHUMA = "nenhuma"  # a mensagem não fala do catálogo
    ALTERAR_PRECO = "alterar_preco"
    CADASTRAR = "cadastrar"
    INATIVAR = "inativar"
    REATIVAR = "reativar"


class ComandoCatalogo(BaseModel):
    acao: AcaoCatalogo = AcaoCatalogo.NENHUMA
    produto: str | None = Field(default=None, description="Nome do produto, no singular e minúsculo")
    preco: float | None = Field(default=None, description="Novo preço em reais. Ex: 6.5")
    unidade: str | None = Field(default=None, description="Uma de: kg, g, un, maço, caixa, dúzia, saco")
