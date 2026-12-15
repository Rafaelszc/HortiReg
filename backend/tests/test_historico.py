from datetime import UTC, datetime

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from app.models import Cliente, ItemPedido, Pedido, StatusPedido
from tests.conftest import rodar

scenarios("features/historico.feature")


@given('pedidos de vários dias de "Maria" e "João"')
def _pedidos():
    async def _criar(session):
        maria = Cliente(telefone="5583900000001", nome="Maria")
        joao = Cliente(telefone="5583900000002", nome="João")
        session.add_all([maria, joao])
        await session.flush()
        # 02:00 UTC de 10/11 ainda é 09/11 em Campina Grande (UTC-3): o filtro usa o dia da feira
        for cliente, status, quando in (
            (maria, StatusPedido.CANCELADO, datetime(2026, 11, 10, 2, 0, tzinfo=UTC)),
            (joao, StatusPedido.ENTREGUE, datetime(2026, 11, 10, 15, 0, tzinfo=UTC)),
            (maria, StatusPedido.CONFIRMADO, datetime(2026, 11, 12, 15, 0, tzinfo=UTC)),
        ):
            session.add(
                Pedido(
                    cliente_id=cliente.id,
                    status=status,
                    criado_em=quando,
                    itens=[ItemPedido(nome="tomate", quantidade=1, unidade="kg")],
                )
            )
            await session.flush()
        await session.commit()

    rodar(_criar)


# regex: o primeiro exemplo tem o filtro vazio
@when(parsers.re(r'o administrador filtra por "(?P<filtro>.*)"'), target_fixture="resposta")
def _filtra(client, token, filtro):
    r = client.get(f"/pedidos/historico?{filtro}", headers=token)
    assert r.status_code == 200
    return r


@when("alguém consulta o histórico sem sessão", target_fixture="resposta")
def _sem_sessao(client):
    return client.get("/pedidos/historico")


@then(parsers.parse("a lista mostra os pedidos {ids}"))
def _mostra(resposta, ids):
    assert [p["id"] for p in resposta.json()] == [int(i) for i in ids.split(",")]


@then("a lista vem vazia")
def _vazia(resposta):
    assert resposta.json() == []


@then("o acesso ao histórico é recusado")
def _recusado(resposta):
    assert resposta.status_code == 401


@pytest.mark.parametrize("filtro", ["status=OUTRO", "de=ontem", "cliente=" + "a" * 121])
def test_filtro_invalido(client, token, filtro):
    assert client.get(f"/pedidos/historico?{filtro}", headers=token).status_code == 422
