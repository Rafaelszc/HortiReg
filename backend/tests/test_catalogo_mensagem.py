from datetime import timedelta
from decimal import Decimal

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import select

from app.config import settings
from app.models import Produto
from app.schemas.catalogo import AcaoCatalogo, ComandoCatalogo
from app.services import admin_catalogo, llm, telegram_bot
from tests.conftest import TELEFONE, mensagem, mensagem_audio, rodar

scenarios("features/catalogo_mensagem.feature")

OUTRO = "5583911112222"
CHAT = 777


@pytest.fixture
def comando(monkeypatch):
    """Gemini falso do catálogo: devolve o comando configurado."""
    estado = {"resposta": ComandoCatalogo(), "chamadas": 0}

    async def interpretar_catalogo(texto=None, audio=None, audio_mime="audio/ogg"):
        estado["chamadas"] += 1
        return estado["resposta"]

    monkeypatch.setattr(llm, "interpretar_catalogo", interpretar_catalogo)
    return estado


def _preco(valor: str, produto: str = "banana", acao=AcaoCatalogo.ALTERAR_PRECO) -> ComandoCatalogo:
    return ComandoCatalogo(acao=acao, produto=produto, preco=float(valor) if valor else None)


def _cadastrar(nome: str, preco: str = "4.00"):
    async def _criar(session):
        session.add(Produto(nome=nome, unidade="kg", preco=Decimal(preco)))
        await session.commit()

    rodar(_criar)


def _produto(nome: str = "banana") -> Produto | None:
    return rodar(lambda s: s.scalar(select(Produto).where(Produto.nome == nome)))


@given("um número de administrador autorizado", target_fixture="ctx")
def _autorizado(monkeypatch, client, whatsapp_fake, llm_fake, audio_fake, comando):
    monkeypatch.setattr(settings, "admin_numbers", TELEFONE)

    def enviar(texto, telefone=TELEFONE):
        assert client.post("/webhook/whatsapp", json=mensagem(texto, telefone)).status_code == 200

    return {"client": client, "enviar": enviar, "enviadas": whatsapp_fake, "comando": comando, "llm": llm_fake}


@given(parsers.parse("a banana no catálogo por {preco}"))
def _banana(preco):
    _cadastrar("banana", preco)


@when(parsers.parse("envia o texto que muda o preço da banana para {preco}"))
def _texto(ctx, preco):
    ctx["comando"]["resposta"] = _preco(preco)
    ctx["enviar"](f"mudar preço da banana para {preco}")


@when(parsers.parse("envia um áudio que muda o preço da banana para {preco}"))
def _audio(ctx, preco):
    ctx["comando"]["resposta"] = _preco(preco)
    assert ctx["client"].post("/webhook/whatsapp", json=mensagem_audio()).status_code == 200


@when(parsers.parse('envia o comando "{acao}" do produto "{produto}" com preço {preco}'))
def _comando_com_preco(ctx, acao, produto, preco):
    ctx["comando"]["resposta"] = _preco(preco, produto, AcaoCatalogo(acao))
    ctx["enviar"]("comando do admin")


@when(parsers.parse('envia o comando "{acao}" do produto "{produto}" sem preço'))
def _comando_sem_preco(ctx, acao, produto):
    ctx["comando"]["resposta"] = _preco("", produto, AcaoCatalogo(acao))
    ctx["enviar"]("comando do admin")


@when(parsers.parse('o administrador responde "{texto}"'))
def _responde(ctx, texto):
    ctx["enviar"](texto)


@when(parsers.parse('um número não autorizado envia o texto que muda o preço e responde "{texto}"'))
def _intruso(ctx, texto):
    ctx["comando"]["resposta"] = _preco("0.01")
    ctx["enviar"]("mudar preço da banana para 0,01", OUTRO)
    ctx["enviar"](texto, OUTRO)


@then(parsers.parse('o bot repete a alteração "{trecho}" e pede confirmação'))
def _repete(ctx, trecho):
    _, texto = ctx["enviadas"][-1]
    assert trecho in texto and admin_catalogo.PERGUNTA in texto


@then(parsers.parse('o bot pede esclarecimento com "{trecho}"'))
def _esclarece(ctx, trecho):
    _, texto = ctx["enviadas"][-1]
    assert trecho in texto and "Nada foi alterado" in texto


@then(parsers.parse("o preço da banana continua {preco}"))
@then(parsers.parse("o preço da banana passa a {preco}"))
def _preco_atual(preco):
    assert _produto().preco == Decimal(preco)


@then("a mensagem não é interpretada como comando de catálogo")
def _sem_comando(ctx):
    assert ctx["comando"]["chamadas"] == 0


def _admin(monkeypatch, client, comando_resposta, comando):
    monkeypatch.setattr(settings, "admin_numbers", TELEFONE)
    comando["resposta"] = comando_resposta
    return lambda texto: client.post("/webhook/whatsapp", json=mensagem(texto))


@pytest.mark.parametrize("acao,ativo", [(AcaoCatalogo.INATIVAR, False), (AcaoCatalogo.REATIVAR, True)])
def test_inativar_e_reativar(monkeypatch, client, whatsapp_fake, comando, acao, ativo):
    _cadastrar("coentro")
    enviar = _admin(monkeypatch, client, ComandoCatalogo(acao=acao, produto="coentro"), comando)
    enviar("coentro")
    enviar("sim")
    assert _produto("coentro").ativo is ativo
    assert whatsapp_fake[-1][1].startswith("✅")


def test_cadastro_e_nome_parcial(monkeypatch, client, whatsapp_fake, comando):
    _cadastrar("banana prata")
    novo = ComandoCatalogo(acao=AcaoCatalogo.CADASTRAR, produto="jaca", preco=12, unidade="un")
    enviar = _admin(monkeypatch, client, novo, comando)
    enviar("cadastra jaca por 12 a unidade")
    enviar("sim")
    assert (_produto("jaca").preco, _produto("jaca").unidade) == (Decimal("12.00"), "un")

    comando["resposta"] = _preco("5", "banana")
    enviar("banana 5 reais")
    assert "banana prata" in whatsapp_fake[-1][1]
    assert _produto("banana prata").preco == Decimal("4.00")


def test_outra_mensagem_descarta_a_proposta_e_confirmacao_expira(monkeypatch, client, whatsapp_fake, comando, llm_fake,
                                                                 relogio):
    _cadastrar("banana")
    enviar = _admin(monkeypatch, client, _preco("9"), comando)
    enviar("banana a 9 reais")
    comando["resposta"] = ComandoCatalogo()
    enviar("bom dia")
    enviar("sim")
    assert _produto().preco == Decimal("4.00")

    comando["resposta"] = _preco("9")
    enviar("banana a 9 reais")
    relogio["agora"] += admin_catalogo.PRAZO + timedelta(seconds=1)
    enviar("sim")
    assert whatsapp_fake[-1][1] == admin_catalogo.MSG_EXPIRADA
    assert _produto().preco == Decimal("4.00")


def test_pedido_do_admin_continua_funcionando(monkeypatch, client, whatsapp_fake, comando, llm_fake):
    enviar = _admin(monkeypatch, client, ComandoCatalogo(), comando)
    llm_fake["responder"](("tomate", 2, "kg"))
    enviar("quero 2 kg de tomate")
    assert "Entendi seu pedido #1" in whatsapp_fake[-1][1]
    enviar("3")
    assert "cancelado" in whatsapp_fake[-1][1]
    assert comando["chamadas"] == 1  # a opção "3" não vai para a IA


def test_catalogo_pelo_telegram(monkeypatch, client, telegram_fake, comando):
    _cadastrar("banana")
    monkeypatch.setattr(settings, "telegram_admin_ids", str(CHAT))
    comando["resposta"] = _preco("6.5")

    def update(n, texto):
        chat = {"id": CHAT, "type": "private"}
        return {"update_id": n, "message": {"chat": chat, "from": {"first_name": "Ana"}, "text": texto}}

    client.portal.call(telegram_bot.processar_update, update(1, "mudar preço da banana para 6,50"))
    assert admin_catalogo.PERGUNTA in telegram_fake["enviadas"][-1][1]
    client.portal.call(telegram_bot.processar_update, update(2, "sim"))
    assert _produto().preco == Decimal("6.50")
