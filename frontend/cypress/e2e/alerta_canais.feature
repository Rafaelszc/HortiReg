# language: pt
# A API é simulada; a detecção e os prazos são testados no backend (monitor_sessao.feature).
Funcionalidade: Alerta de queda da sessão no painel (DA-DISP-I3-02)

  @smoke @regressao
  Cenário: Reconexão falhou
    Dado que a sessão do WhatsApp está fora com o alerta "Não foi possível reconectar o WhatsApp."
    E que estou logado no painel
    Então vejo o alerta de canal "Não foi possível reconectar o WhatsApp."
