# language: pt
@US-18
Funcionalidade: Catálogo por mensagem do administrador (US-18)

  Contexto:
    Dado um número de administrador autorizado
    E a banana no catálogo por 4.00

  @smoke @regressao
  Cenário: Alteração de preço por texto
    Quando envia o texto que muda o preço da banana para 6.50
    Então o bot repete a alteração "R$ 4,00 → R$ 6,50" e pede confirmação
    E o preço da banana continua 4.00
    Quando o administrador responde "sim"
    Então o preço da banana passa a 6.50

  @regressao
  Cenário: Alteração de preço por áudio
    Quando envia um áudio que muda o preço da banana para 6.50
    E o administrador responde "sim"
    Então o preço da banana passa a 6.50

  @regressao @excecao
  Cenário: Administrador recusa a alteração
    Quando envia o texto que muda o preço da banana para 6.50
    E o administrador responde "não"
    Então o preço da banana continua 4.00

  @regressao @excecao
  Cenário: Produto inexistente
    Quando envia o comando "alterar_preco" do produto "jaca" com preço 10.00
    Então o bot pede esclarecimento com "Não encontrei jaca"
    E o preço da banana continua 4.00

  @regressao @excecao
  Cenário: Comando ambíguo sem preço
    Quando envia o comando "alterar_preco" do produto "banana" sem preço
    Então o bot pede esclarecimento com "Qual é o novo preço de banana?"
    E o preço da banana continua 4.00

  @regressao @seguranca
  Cenário: Número não autorizado não altera o catálogo
    Quando um número não autorizado envia o texto que muda o preço e responde "sim"
    Então o preço da banana continua 4.00
    E a mensagem não é interpretada como comando de catálogo
