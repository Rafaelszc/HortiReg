# language: pt
@US-16 @R3
Funcionalidade: Seleção de pedidos para o turno no painel (US-16)

  # CT-34
  @smoke @regressao
  Cenário: Selecionar pedido com endereço válido para o turno da manhã
    Dado que há um pedido confirmado de "Maria" pronto para rota
    E que estou logado no painel
    Quando abro "Pedidos do dia"
    E seleciono o pedido e carrego no turno "MANHA"
    Então o pedido aparece com status "Carregado no turno · Manhã"

  # CT-35
  @regressao @excecao
  Cenário: Pedido sem endereço validado fica bloqueado para seleção
    Dado que há um pedido confirmado hoje de "Carlos" com endereço a corrigir
    E que estou logado no painel
    Quando abro "Pedidos do dia"
    Então a seleção do pedido fica desabilitada
    E vejo o destaque "Endereço a corrigir"
