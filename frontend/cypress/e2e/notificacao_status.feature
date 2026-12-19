# language: pt
# Critérios da SCRUM-39. A API é simulada; envio, reenvio e recusa são testados no backend (notificacao_status.feature).
@US-15 @R3
Funcionalidade: Saída para entrega no painel (US-15)

  @smoke @regressao
  Cenário: Marcar pedido confirmado como saiu para entrega
    Dado um pedido ativo de "Maria" com status "CONFIRMADO"
    E que estou logado no painel
    Quando marco o pedido como saiu para entrega
    Então vejo o pedido ativo com o status "Saiu para entrega"
    E não há botão de saída para entrega

  @regressao @excecao
  Cenário: Aviso que não chegou ao cliente aparece como pendente
    Dado um pedido ativo de "Maria" que saiu para entrega sem o cliente ser avisado
    E que estou logado no painel
    Então vejo o destaque de notificação "Notificação pendente"

  @regressao @excecao
  Cenário: Mudança recusada mostra o motivo
    Dado um pedido ativo de "Maria" com status "CONFIRMADO"
    E que a mudança de status é recusada com "O pedido #1 está cancelado; essa mudança de status não é permitida."
    E que estou logado no painel
    Quando marco o pedido como saiu para entrega
    Então vejo o erro "O pedido #1 está cancelado; essa mudança de status não é permitida." nos pedidos ativos
