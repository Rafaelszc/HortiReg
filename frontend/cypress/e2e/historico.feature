# language: pt
# A API é simulada; os filtros são testados no backend (historico.feature).
@US-22
Funcionalidade: Histórico de pedidos no painel (US-22)

  @smoke @regressao @excecao
  Cenário: Filtro sem resultado e limpeza em um toque
    Dado um histórico com um pedido de "Maria"
    E que estou logado no painel
    Quando abro o histórico
    E filtro o histórico pelo cliente "Pedro"
    Então vejo "Nenhum pedido encontrado" no histórico
    Quando limpo os filtros
    Então vejo o pedido de "Maria" no histórico
