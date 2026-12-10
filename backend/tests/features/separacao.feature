# language: pt
@US-13
Funcionalidade: Relatório consolidado de separação (US-13)

  @smoke @regressao
  Cenário: Total por produto do dia
    Dado pedidos confirmados hoje com "2 kg de tomate" e "10 kg de tomate"
    E pedidos que não entram no relatório: um de ontem e um aguardando confirmação
    Quando o administrador abre o relatório do dia
    Então o relatório tem exatamente: "12 kg de tomate"

  @regressao @excecao
  Cenário: Mesmo produto em unidades diferentes
    Dado pedidos confirmados hoje com "3 kg de tomate" e "1 caixa de tomate"
    Quando o administrador abre o relatório do dia
    Então o relatório tem exatamente: "1 caixa de tomate" e "3 kg de tomate"

  @regressao
  Cenário: Grafias diferentes do mesmo produto somam juntas
    Dado pedidos confirmados hoje com "1 kg de maçã" e "2 kg de Maca"
    Quando o administrador abre o relatório do dia
    Então o relatório tem exatamente: "3 kg de maçã"
