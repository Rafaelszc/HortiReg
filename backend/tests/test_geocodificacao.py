"""US-17: geocodificação e validação do endereço do pedido (SCRUM-41)."""

import httpx
import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import select

from app.config import settings
from app.models import EnderecoGeo, Pedido, StatusGeo
from app.services import geocodificacao
from tests.conftest import ENDERECO, mensagem, rodar

scenarios("features/pedido_geocodificacao.feature")

LONGE = (-7.1195, -34.8450)  # João Pessoa: mesma rua, outra cidade


@given(
    "um cliente com endereço salvo e um pedido de 2 kg de tomate aguardando confirmação",
    target_fixture="ctx",
)
def _pedido(catalogo, cliente_com_endereco, client, whatsapp_fake, llm_fake, geo_fake, token):
    ctx = {"client": client, "enviadas": whatsapp_fake, "llm": llm_fake, "geo": geo_fake, "token": token}
    llm_fake["responder"](("tomate", 2, "kg"))
    assert client.post("/webhook/whatsapp", json=mensagem("quero 2 kg de tomate")).status_code == 200
    return ctx


@given("que o serviço de mapas encontra o endereço")
@when("o serviço de mapas passa a encontrar o endereço")
def _encontra(ctx):
    ctx["geo"]["candidatos"] = [(-7.2306, -35.8811)]


@given("que o serviço de mapas não encontra o endereço")
def _nao_encontra(ctx):
    ctx["geo"]["candidatos"] = []


@given("que o serviço de mapas devolve o endereço em dois lugares distantes")
def _ambiguo(ctx):
    ctx["geo"]["candidatos"] = [(-7.2306, -35.8811), LONGE]


@given("que o serviço de mapas está fora do ar")
def _fora(ctx):
    ctx["geo"]["fora_do_ar"] = True


@given("o cliente confirmou o pedido")
@when("o cliente confirma o pedido")
def _confirma(ctx):
    ctx["enviadas"].clear()
    assert ctx["client"].post("/webhook/whatsapp", json=mensagem("1")).status_code == 200


@when(parsers.parse('o cliente envia o endereço "{texto}"'))
def _envia_endereco(ctx, texto):
    rua, numero, bairro, cidade = (p.strip() for p in texto.split(","))
    ctx["llm"]["responder"](endereco={"rua": rua, "numero": numero, "bairro": bairro, "cidade": cidade})
    assert ctx["client"].post("/webhook/whatsapp", json=mensagem(texto)).status_code == 200


@when("o cliente faz e confirma outro pedido no mesmo endereço")
def _outro_pedido(ctx):
    ctx["llm"]["responder"](("tomate", 1, "kg"))
    ctx["client"].post("/webhook/whatsapp", json=mensagem("quero 1 kg de tomate"))
    ctx["client"].post("/webhook/whatsapp", json=mensagem("1"))


def _painel(ctx) -> list[dict]:
    r = ctx["client"].get("/pedidos/dia", headers=ctx["token"])
    assert r.status_code == 200
    return r.json()


@then(parsers.parse('o pedido aparece no painel como "{status}"'))
def _status_painel(ctx, status):
    assert [p["endereco_status"] for p in _painel(ctx)] == [status]


@then("o endereço do pedido é convertido em coordenadas")
def _coordenadas(ctx):
    geo = rodar(lambda s: s.get(EnderecoGeo, geocodificacao.chave(ENDERECO)))
    assert geo.status == StatusGeo.OK
    assert (geo.latitude, geo.longitude) == (-7.2306, -35.8811)


def _esclarecimentos(ctx) -> list[str]:
    return [t for _, t in ctx["enviadas"] if "Não encontramos o endereço" in t]


@then("o cliente recebe um pedido de esclarecimento do endereço")
def _esclarecimento(ctx):
    assert len(_esclarecimentos(ctx)) == 1


@then("o cliente não recebe pedido de esclarecimento")
def _sem_esclarecimento(ctx):
    assert _esclarecimentos(ctx) == []


@then(parsers.parse('o endereço do pedido passa a ser "{texto}"'))
def _endereco_pedido(ctx, texto):
    pedido = rodar(lambda s: s.scalar(select(Pedido)))
    assert pedido.endereco == texto


@then(parsers.parse("o serviço de mapas foi consultado {n:d} vez"))
def _consultas(ctx, n):
    assert ctx["geo"]["chamadas"] == n


# Unidade


def test_classificar_candidatos():
    assert geocodificacao.classificar([]) == StatusGeo.NAO_ENCONTRADO
    assert geocodificacao.classificar([(-7.2306, -35.8811)]) == StatusGeo.OK
    perto = [(-7.2306, -35.8811), (-7.2310, -35.8815)]  # ~60 m: mesma rua
    assert geocodificacao.classificar(perto) == StatusGeo.OK
    assert geocodificacao.classificar([(-7.2306, -35.8811), LONGE]) == StatusGeo.AMBIGUO


def test_consulta_completa_a_cidade_padrao():
    assert geocodificacao._consulta("Rua das Flores, 120") == "Rua das Flores, 120, Campina Grande, PB"
    assert geocodificacao._consulta(ENDERECO) == ENDERECO


def test_pedido_sem_endereco_fica_a_corrigir():
    assert rodar(lambda s: geocodificacao.validar(s, None)) == geocodificacao.A_CORRIGIR


def test_geocoder_desligado_nao_consulta(geo_fake, monkeypatch):
    monkeypatch.setattr(settings, "geocoder_ativo", False)
    assert rodar(lambda s: geocodificacao.validar(s, ENDERECO)) == geocodificacao.PENDENTE
    assert geo_fake["chamadas"] == 0


def test_consultar_chama_o_nominatim(monkeypatch):
    """O cliente HTTP real, com transporte simulado: User-Agent, país e cidade padrão."""
    pedidos = []

    def responder(request: httpx.Request) -> httpx.Response:
        pedidos.append(request)
        return httpx.Response(200, json=[{"lat": "-7.23", "lon": "-35.88"}])

    real = httpx.AsyncClient

    def cliente(**kw):
        return real(transport=httpx.MockTransport(responder), **kw)

    monkeypatch.setattr(geocodificacao.httpx, "AsyncClient", cliente)

    async def sem_espera(_):
        return None

    monkeypatch.setattr(geocodificacao.asyncio, "sleep", sem_espera)
    candidatos = rodar(lambda _s: _consultar_real("Rua das Flores, 120"))
    assert candidatos == [(-7.23, -35.88)]
    req = pedidos[0]
    assert req.headers["User-Agent"] == settings.geocoder_user_agent
    assert req.url.params["countrycodes"] == "br"
    assert req.url.params["q"].endswith("Campina Grande, PB")


_consultar_real = geocodificacao.consultar  # guardada antes da fixture autouse trocar


@pytest.mark.parametrize("erro", [httpx.ConnectError("x"), ValueError("json")])
def test_falha_do_servico_nao_vai_para_o_cache(geo_fake, monkeypatch, erro):
    async def falha(_):
        raise erro

    monkeypatch.setattr(geocodificacao, "consultar", falha)
    assert rodar(lambda s: geocodificacao.validar(s, ENDERECO)) == geocodificacao.PENDENTE
    assert rodar(lambda s: s.get(EnderecoGeo, geocodificacao.chave(ENDERECO))) is None
