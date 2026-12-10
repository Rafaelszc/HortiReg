# language: pt
@US-14
Funcionalidade: Exportar ou enviar o relatório de separação (US-14)

  Contexto:
    Dado um relatório do dia com "12 kg de tomate"

  @smoke @regressao
  Cenário: Exportação em PDF
    Quando o administrador exporta o relatório em PDF
    Então recebe um PDF com "tomate" e "12 kg"

  @smoke @regressao
  Cenário: Envio ao WhatsApp do administrador
    Quando o administrador envia o relatório no seu WhatsApp
    Então o número do administrador recebe a mensagem com "tomate: 12 kg"

  @regressao @excecao
  Cenário: Falha no envio
    Dado que o WhatsApp está fora do ar
    Quando o administrador envia o relatório no seu WhatsApp
    Então vê a mensagem de erro "Não consegui enviar pelo WhatsApp"
    E o relatório continua disponível

  @regressao @excecao
  Cenário: Falha na geração do arquivo
    Dado que a geração do PDF falha
    Quando o administrador exporta o relatório em PDF
    Então vê a mensagem de erro "Não consegui gerar o PDF"
    E o relatório continua disponível
