# language: pt
@US-15 @R3
Funcionalidade: Notificações de status ao cliente (US-15)
  Como cliente
  Quero saber quando meu pedido sai para entrega
  Para me organizar

  Contexto:
    Dado que o administrador está autenticado

  @smoke @regressao
  Esquema do Cenário: Notificação de saída para entrega no canal do pedido
    Dado um pedido "CONFIRMADO" feito pelo "<canal>"
    Quando o administrador altera o status para "SAIU_PARA_ENTREGA"
    Então o pedido fica "SAIU_PARA_ENTREGA"
    E o cliente recebe pelo "<canal>" o aviso de que o pedido saiu para entrega
    E o painel mostra a notificação como "ENVIADA"

    Exemplos:
      | canal    |
      | WhatsApp |
      | Telegram |

  @regressao @excecao
  Esquema do Cenário: Canal indisponível esgota os reenvios
    Dado um pedido "CONFIRMADO" feito pelo "<canal>"
    E que o canal está indisponível
    Quando o administrador altera o status para "SAIU_PARA_ENTREGA"
    Então o painel mostra a notificação como "PENDENTE"
    Quando passam 10 minutos
    Então houve 1 envio e 3 reenvios
    E o painel mostra a notificação como "FALHOU"
    E o pedido fica "SAIU_PARA_ENTREGA"

    Exemplos:
      | canal    |
      | WhatsApp |
      | Telegram |

  @regressao @excecao
  Cenário: Canal volta antes de esgotar os reenvios
    Dado um pedido "CONFIRMADO" feito pelo "WhatsApp"
    E que o canal está indisponível
    Quando o administrador altera o status para "SAIU_PARA_ENTREGA"
    E o canal volta
    E passam 10 minutos
    Então o cliente recebe pelo "WhatsApp" o aviso de que o pedido saiu para entrega
    E o painel mostra a notificação como "ENVIADA"

  @regressao @excecao
  Esquema do Cenário: Mudança de status inválida
    Dado um pedido "<status>" feito pelo "WhatsApp"
    Quando o administrador altera o status para "SAIU_PARA_ENTREGA"
    Então a mudança é recusada com o código 409
    E o pedido fica "<status>"
    E nenhuma notificação é enviada

    Exemplos:
      | status                 |
      | CANCELADO              |
      | EXPIRADO               |
      | AGUARDANDO_CONFIRMACAO |
