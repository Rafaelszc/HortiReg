# language: pt
@US-22
Funcionalidade: Histórico de pedidos (US-22)

  Contexto:
    Dado pedidos de vários dias de "Maria" e "João"

  @smoke @regressao
  Esquema do Cenário: Filtro do histórico
    Quando o administrador filtra por "<filtro>"
    Então a lista mostra os pedidos <pedidos>

    Exemplos:
      | filtro                          | pedidos |
      |                                 | 3, 2, 1 |
      | cliente=mar                     | 3, 1    |
      | cliente=5583900000002           | 2       |
      | status=CANCELADO                | 1       |
      | de=2026-11-10&ate=2026-11-10    | 2       |
      | de=2026-11-10                   | 3, 2    |
      | cliente=maria&status=CONFIRMADO | 3       |

  @regressao @excecao
  Esquema do Cenário: Filtro sem resultado
    Quando o administrador filtra por "<filtro>"
    Então a lista vem vazia

    Exemplos:
      | filtro         |
      | cliente=pedro  |
      | cliente=%25    |
      | ate=2026-01-01 |

  @regressao @seguranca
  Cenário: Histórico exige autenticação
    Quando alguém consulta o histórico sem sessão
    Então o acesso ao histórico é recusado
