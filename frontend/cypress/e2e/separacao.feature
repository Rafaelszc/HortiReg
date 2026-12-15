# language: pt
# Critérios da SCRUM-37. A API é simulada (cy.intercept); soma e filtro do dia são testados no backend
# (backend/tests/features/separacao.feature).
@US-13
Funcionalidade: Relatório de separação no painel (US-13)

  @smoke @regressao
  Cenário: Total por produto e unidade
    Dado que o relatório do dia tem 12 "kg" de "tomate" e 1 "caixa" de "tomate"
    E que estou logado no painel
    Quando abro a aba "Separação"
    Então vejo as linhas de separação "tomate 12 kg" e "tomate 1 caixa"

  @US-14 @regressao @excecao
  Cenário: Falha ao enviar mantém o relatório na tela
    Dado que o relatório do dia tem 12 "kg" de "tomate" e 1 "caixa" de "tomate"
    E que o envio por WhatsApp falha com "Não consegui enviar pelo WhatsApp."
    E que estou logado no painel
    Quando abro a aba "Separação"
    E envio o relatório no meu WhatsApp
    Então vejo o erro de exportação "Não consegui enviar pelo WhatsApp."
    E vejo as linhas de separação "tomate 12 kg" e "tomate 1 caixa"
