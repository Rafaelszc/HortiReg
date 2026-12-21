"""US-16: seleção de pedidos confirmados para o turno de entrega (SCRUM-40)."""

from decimal import Decimal

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from sqlalchemy import select

from app.models import Cliente, EnderecoGeo, ItemPedido, Pedido, StatusGeo, StatusPedido, TurnoEntrega
from app.services import geocodificacao
from tests.conftest import ENDERECO, TELEFONE, mensagem, rodar

scenarios("features/turno_selecao_pedidos.feature")


def _criar_pedido_confirmado(
    *,
    telefone: str = TELEFONE,
    nome: str = "Maria",
    endereco: str | None = ENDERECO,
    geo_status: StatusGeo | None = StatusGeo.OK,
) -> int:
    async def _criar(session):
        cliente = await session.scalar(select(Cliente).where(Cliente.telefone == telefone))
        if cliente is None:
            cliente = Cliente(telefone=telefone, nome=nome, endereco=endereco)
            session.add(cliente)
            await session.flush()

        pedido = Pedido(
            cliente_id=cliente.id,
            status=StatusPedido.CONFIRMADO,
            endereco=endereco,
            itens=[
                ItemPedido(nome="tomate", quantidade=Decimal("2"), unidade="kg", preco_unitario=Decimal("6.50")),
            ],
        )
        session.add(pedido)

        if endereco and geo_status is not None:
            chave = geocodificacao.chave(endereco)
            if await session.get(EnderecoGeo, chave) is None:
                lat, lon = (-7.2306, -35.8811) if geo_status == StatusGeo.OK else (None, None)
                session.add(EnderecoGeo(chave=chave, status=geo_status, latitude=lat, longitude=lon))

        await session.commit()
        return pedido.id

    return rodar(_criar)


@given("que existem pedidos confirmados com endereço válido", target_fixture="ctx")
def _pedidos_validos(client, token, whatsapp_fake, llm_fake):
    p1 = _criar_pedido_confirmado(telefone=TELEFONE, nome="Maria", endereco=ENDERECO, geo_status=StatusGeo.OK)
    p2 = _criar_pedido_confirmado(
        telefone="5583988887777",
        nome="João",
        endereco="Rua Maciel Pinheiro, 45, Centro, Campina Grande",
        geo_status=StatusGeo.OK,
    )
    return {
        "client": client,
        "token": token,
        "enviadas": whatsapp_fake,
        "llm": llm_fake,
        "ids": [p1, p2],
        "resposta": None,
    }


@given("que existe um pedido confirmado sem endereço geocodificado", target_fixture="ctx")
def _pedido_sem_geo(client, token, whatsapp_fake, llm_fake):
    p1 = _criar_pedido_confirmado(
        telefone=TELEFONE,
        nome="Carlos",
        endereco="Rua Inexistente, 999, Bairro Fantasma",
        geo_status=StatusGeo.NAO_ENCONTRADO,
    )
    return {
        "client": client,
        "token": token,
        "enviadas": whatsapp_fake,
        "llm": llm_fake,
        "ids": [p1],
        "resposta": None,
    }


@when(parsers.parse('o administrador seleciona os pedidos e define o turno "{turno}"'))
@when(parsers.parse('o administrador tenta selecioná-lo para o turno "{turno}"'))
def _selecionar(ctx, turno):
    ctx["resposta"] = ctx["client"].post(
        "/pedidos/turno",
        headers=ctx["token"],
        json={"pedido_ids": ctx["ids"], "turno": turno},
    )


@then(parsers.parse('os pedidos ficam carregados no turno "{turno}"'))
def _carregados(ctx, turno):
    assert ctx["resposta"].status_code == 200
    dados = ctx["resposta"].json()
    assert len(dados) == len(ctx["ids"])
    assert all(p["status"] == StatusPedido.CARREGADO_NO_TURNO for p in dados)
    assert all(p["turno"] == turno for p in dados)

    # Aparecem na consulta por turno
    r = ctx["client"].get(f"/pedidos/turno?turno={turno}", headers=ctx["token"])
    assert r.status_code == 200
    assert {p["id"] for p in r.json()} == set(ctx["ids"])


@then("o cliente não consegue mais alterá-los pelo WhatsApp")
def _bloqueado_whatsapp(ctx):
    ctx["enviadas"].clear()
    # Tentativa via opção 2 (corrigir)
    r = ctx["client"].post("/webhook/whatsapp", json=mensagem("2"))
    assert r.status_code == 200
    assert "carregado no turno" in ctx["enviadas"][-1][1]

    # Tentativa via opção 3 (cancelar)
    r = ctx["client"].post("/webhook/whatsapp", json=mensagem("3"))
    assert r.status_code == 200
    assert "carregado no turno" in ctx["enviadas"][-1][1]

    # Status no banco permanece CARREGADO_NO_TURNO
    pedido = rodar(lambda s: s.get(Pedido, ctx["ids"][0]))
    assert pedido.status == StatusPedido.CARREGADO_NO_TURNO


@then("o sistema impede a seleção com aviso de endereço a corrigir")
def _impede_selecao(ctx):
    assert ctx["resposta"].status_code == 409
    assert "endereço a corrigir" in ctx["resposta"].json()["detail"].lower()
    pedido = rodar(lambda s: s.get(Pedido, ctx["ids"][0]))
    assert pedido.status == StatusPedido.CONFIRMADO
    assert pedido.turno is None


@then(parsers.parse('o pedido aparece no painel destacado como "{status_geo}"'))
def _destacado_painel(ctx, status_geo):
    r = ctx["client"].get("/pedidos/dia", headers=ctx["token"])
    assert r.status_code == 200
    itens = [p for p in r.json() if p["id"] in ctx["ids"]]
    assert [p["endereco_status"] for p in itens] == [status_geo]


# --- Testes adicionais de borda e contrato ---


@pytest.mark.regressao
def test_turno_exige_autenticacao(client):
    r = client.post("/pedidos/turno", json={"pedido_ids": [1], "turno": TurnoEntrega.MANHA})
    assert r.status_code == 401


@pytest.mark.regressao
def test_turno_recusa_pedido_pendente_sem_cache_geo(client, token):
    pid = _criar_pedido_confirmado(endereco="Rua Nova, 10, Prata, Campina Grande", geo_status=None)
    r = client.post("/pedidos/turno", headers=token, json={"pedido_ids": [pid], "turno": "TARDE"})
    assert r.status_code == 409
    assert "endereço a corrigir" in r.json()["detail"].lower()


@pytest.mark.regressao
def test_turno_recusa_pedido_inexistente_e_nao_confirmado(client, token):
    r = client.post("/pedidos/turno", headers=token, json={"pedido_ids": [9999], "turno": "MANHA"})
    assert r.status_code == 404

    pid = _criar_pedido_confirmado()
    assert client.post("/pedidos/turno", headers=token, json={"pedido_ids": [pid], "turno": "MANHA"}).status_code == 200
    # Tentar carregar de novo o mesmo pedido (já está CARREGADO_NO_TURNO)
    r2 = client.post("/pedidos/turno", headers=token, json={"pedido_ids": [pid], "turno": "TARDE"})
    assert r2.status_code == 409
