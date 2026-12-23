# language: pt
@US-16 @R3
Funcionalidade: Seleção de pedidos para o turno de entrega (US-16)

  # CT-34
  @smoke @regressao
  Cenário: Seleção de pedidos para o turno
    Dado que existem pedidos confirmados com endereço válido
    Quando o administrador seleciona os pedidos e define o turno "MANHA"
    Então os pedidos ficam carregados no turno "MANHA"
    E o cliente não consegue mais alterá-los pelo WhatsApp

  # CT-35
  @regressao @excecao
  Cenário: Pedido sem endereço validado não pode ser selecionado
    Dado que existe um pedido confirmado sem endereço geocodificado
    Quando o administrador tenta selecioná-lo para o turno "TARDE"
    Então o sistema impede a seleção com aviso de endereço a corrigir
    E o pedido aparece no painel destacado como "A_CORRIGIR"
