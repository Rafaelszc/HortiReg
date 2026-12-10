from datetime import UTC, datetime, timedelta

from pytest_bdd import given, parsers, scenarios, then, when

from app.models import Cliente, ItemPedido, Pedido, StatusPedido
from tests.conftest import itens_do_texto, rodar

scenarios("features/separacao.feature")


def _criar_pedido(telefone, itens, status=StatusPedido.CONFIRMADO, criado_em=None):
    async def _criar(session):
        cliente = Cliente(telefone=telefone)
        session.add(cliente)
        await session.flush()
        session.add(
            Pedido(
                cliente_id=cliente.id,
                status=status,
                criado_em=criado_em or datetime.now(UTC),
                itens=[ItemPedido(nome=n, quantidade=q, unidade=u) for n, q, u in itens],
            )
        )
        await session.commit()

    rodar(_criar)


@given(parsers.parse('pedidos confirmados hoje com "{primeiro}" e "{segundo}"'))
def _confirmados(primeiro, segundo):
    for n, item in enumerate((primeiro, segundo)):
        _criar_pedido(f"558390000000{n}", itens_do_texto(f'"{item}"'))


@given("pedidos que não entram no relatório: um de ontem e um aguardando confirmação")
def _fora():
    item = [("tomate", 100, "kg")]
    _criar_pedido("5583900000008", item, criado_em=datetime.now(UTC) - timedelta(days=1))
    _criar_pedido("5583900000009", item, status=StatusPedido.AGUARDANDO_CONFIRMACAO)


@when("o administrador abre o relatório do dia", target_fixture="relatorio")
def _abre(client, token):
    r = client.get("/pedidos/separacao", headers=token)
    assert r.status_code == 200
    return r.json()


@then(parsers.parse("o relatório tem exatamente: {esperado}"))
def _confere(relatorio, esperado):
    assert [(r["produto"], r["total"], r["unidade"]) for r in relatorio] == itens_do_texto(esperado)
