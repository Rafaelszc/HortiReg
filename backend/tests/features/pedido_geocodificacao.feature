# language: pt
# Critérios da SCRUM-41. O Nominatim é simulado (fixture geo_fake).
@US-17 @R3
Funcionalidade: Geocodificação e validação de endereços (US-17)

  Contexto:
    Dado um cliente com endereço salvo e um pedido de 2 kg de tomate aguardando confirmação

  # CT-66
  @smoke @regressao
  Cenário: Endereço geocodificado
    Dado que o serviço de mapas encontra o endereço
    Quando o cliente confirma o pedido
    Então o endereço do pedido é convertido em coordenadas
    E o pedido aparece no painel como "PRONTO_PARA_ROTA"
    E o cliente não recebe pedido de esclarecimento

  # CT-67
  @regressao @excecao
  Cenário: Endereço não encontrado
    Dado que o serviço de mapas não encontra o endereço
    Quando o cliente confirma o pedido
    Então o pedido aparece no painel como "A_CORRIGIR"
    E o cliente recebe um pedido de esclarecimento do endereço

  # CT-68
  @regressao @excecao
  Cenário: Endereço ambíguo
    Dado que o serviço de mapas devolve o endereço em dois lugares distantes
    Quando o cliente confirma o pedido
    Então o pedido aparece no painel como "A_CORRIGIR"
    E o cliente recebe um pedido de esclarecimento do endereço

  # CT-69
  @regressao @excecao
  Cenário: Serviço de mapas fora do ar
    Dado que o serviço de mapas está fora do ar
    Quando o cliente confirma o pedido
    Então o pedido aparece no painel como "PENDENTE"
    E o cliente não recebe pedido de esclarecimento

  # CT-70
  @regressao
  Cenário: Cliente corrige o endereço depois do aviso
    Dado que o serviço de mapas não encontra o endereço
    E o cliente confirmou o pedido
    Quando o serviço de mapas passa a encontrar o endereço
    E o cliente envia o endereço "Rua João Pessoa, 45, Centro, Campina Grande"
    Então o pedido aparece no painel como "PRONTO_PARA_ROTA"
    E o endereço do pedido passa a ser "Rua João Pessoa, 45, Centro, Campina Grande"

  # CT-71
  @regressao
  Cenário: Mesmo endereço não é consultado de novo (cache)
    Dado que o serviço de mapas encontra o endereço
    E o cliente confirmou o pedido
    Quando o cliente faz e confirma outro pedido no mesmo endereço
    Então o serviço de mapas foi consultado 1 vez
