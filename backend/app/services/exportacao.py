"""Exportação do relatório de separação: PDF e mensagem de WhatsApp, com o mesmo conteúdo da tela (US-14)."""

from datetime import date, timedelta, timezone

from fpdf import FPDF

from app.config import settings
from app.services import security

TITULO = "Separação do dia"
SUBTITULO = "Total dos pedidos confirmados hoje"
VAZIO = "Nada a separar hoje"


def hoje() -> date:
    return security.agora().astimezone(timezone(timedelta(hours=settings.fuso_horario_utc))).date()


def quantidade(total: float) -> str:
    """Número como o painel mostra: pt-BR, até 3 casas, sem zeros sobrando."""
    inteiro, decimais = f"{total:,.3f}".split(".")
    inteiro = inteiro.replace(",", ".")
    decimais = decimais.rstrip("0")
    return f"{inteiro},{decimais}" if decimais else inteiro


def _cabecalho() -> str:
    return f"{TITULO} ({hoje():%d/%m/%Y})"


def mensagem(linhas: list[dict]) -> str:
    corpo = [f"• {x['produto']}: {quantidade(x['total'])} {x['unidade']}" for x in linhas] or [VAZIO]
    return "\n".join([f"*{_cabecalho()}*", SUBTITULO, "", *corpo])


def _latin1(texto: str) -> str:
    """As fontes nativas do PDF só têm latin-1; o que não couber (emoji, por exemplo) vira "?"."""
    return texto.encode("latin-1", "replace").decode("latin-1")


def pdf(linhas: list[dict]) -> bytes:
    doc = FPDF()
    doc.add_page()
    doc.set_font("Helvetica", "B", 16)
    doc.cell(0, 10, _latin1(_cabecalho()), new_x="LMARGIN", new_y="NEXT")
    doc.set_font("Helvetica", "", 11)
    doc.cell(0, 8, _latin1(SUBTITULO), new_x="LMARGIN", new_y="NEXT")
    doc.ln(2)
    if not linhas:
        doc.cell(0, 8, _latin1(VAZIO))
        return bytes(doc.output())
    with doc.table(col_widths=(3, 1), text_align=("LEFT", "RIGHT")) as tabela:
        tabela.row(("Produto", "Total"))
        for x in linhas:
            tabela.row((_latin1(x["produto"]), _latin1(f"{quantidade(x['total'])} {x['unidade']}")))
    return bytes(doc.output())
