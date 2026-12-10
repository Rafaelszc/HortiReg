# language: pt
# Catálogo das situações: docs/qa/mensagens-de-erro.md
Funcionalidade: Toda situação de erro responde ao cliente em linguagem simples (RK-09 / DA-USAB-I3-03)

  @regressao @excecao
  Esquema do Cenário: Tipo de mensagem não suportado no WhatsApp
    Quando o cliente envia pelo WhatsApp uma mensagem do tipo "<tipo>"
    Então recebe a mensagem de erro "Ainda não consigo ler esse tipo de mensagem"

    Exemplos:
      | tipo            |
      | imageMessage    |
      | videoMessage    |
      | documentMessage |
      | stickerMessage  |
      | locationMessage |
      | contactMessage  |

  @regressao @excecao
  Cenário: Reação no WhatsApp não gera resposta
    Quando o cliente envia pelo WhatsApp uma mensagem do tipo "reactionMessage"
    Então não recebe nenhuma mensagem

  @regressao @excecao
  Esquema do Cenário: Tipo de mensagem não suportado no Telegram
    Quando o cliente envia pelo Telegram uma mensagem do tipo "<tipo>"
    Então recebe a mensagem de erro "Ainda não consigo ler esse tipo de mensagem"

    Exemplos:
      | tipo     |
      | photo    |
      | sticker  |
      | location |
      | document |

  @smoke @regressao @excecao
  Esquema do Cenário: Erro inesperado nunca vira silêncio
    Dado que o catálogo está com defeito
    Quando o cliente pede tomate pelo <canal>
    Então recebe a mensagem de erro "Tive um problema ao tratar sua mensagem"

    Exemplos:
      | canal    |
      | WhatsApp |
      | Telegram |

  @regressao @excecao
  Esquema do Cenário: Erros do pedido no Telegram
    Dado a situação "<situacao>" no Telegram
    Quando o cliente envia a mensagem da situação
    Então recebe a mensagem de erro "<trecho>"

    Exemplos:
      | situacao                    | trecho                                          |
      | IA fora do ar no texto      | Não consegui processar seu pedido agora         |
      | pedido sem itens            | Não consegui entender os itens                  |
      | áudio longo                 | Seu áudio ficou longo demais                    |
      | áudio em outro formato      | Não consegui abrir esse tipo de áudio           |
      | áudio ininteligível         | Não consegui entender seu áudio                 |
      | falha ao baixar o áudio     | Não consegui ouvir seu áudio agora              |
      | confirmação sem pedido      | Você não tem nenhum pedido aguardando           |
      | item fora do catálogo       | preço a confirmar                               |
      | resposta ambígua            | Não entendi sua resposta                        |
      | endereço incompleto         | Ainda não posso confirmar                       |
      | confirmação expirada        | expirou e não pode mais ser confirmado          |

  @regressao @excecao
  Cenário: Confirmação sem pedido no WhatsApp
    Quando o cliente envia "1" pelo WhatsApp
    Então recebe a mensagem de erro "Você não tem nenhum pedido aguardando"

  @regressao @excecao
  Cenário: Pedido sem itens no WhatsApp
    Quando o cliente envia "bom dia" pelo WhatsApp
    Então recebe a mensagem de erro "Não consegui entender os itens"
