# language: pt
@disponibilidade
Funcionalidade: Queda da sessão de mensageria (DA-DISP-I3-02)

  Contexto:
    Dado a sessão do WhatsApp ativa

  @smoke @regressao
  Cenário: Queda detectada e reconexão automática
    Quando a sessão é derrubada
    Então a queda é detectada na verificação seguinte e a reconexão é pedida
    Quando a sessão volta 60 segundos depois
    Então o canal aparece conectado e sem alerta

  @regressao @excecao
  Cenário: Reconexão falha e o administrador é alertado
    Quando a sessão é derrubada
    E continua fora por 4 minutos
    Então o administrador vê o alerta no painel

  @regressao @excecao
  Cenário: Engine de integração parada
    Quando a Evolution API para de responder
    E continua fora por 4 minutos
    Então o administrador vê o alerta no painel
