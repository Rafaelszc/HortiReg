# Risco RK-06 — Disponibilidade do Bot do Telegram (`@HortRegBot`)

Mapeamento técnico, análise de riscos, estratégia de failover e checklist de verificação da **Sprint 4** para o risco **RK-06 (Disponibilidade)** do projeto HortiReg / SGV-WA.

---

## 1. Revisão do Risco RK-06 (WhatsApp/Evolution → Telegram Bot API)

Na versão original do backlog, o RK-06 descrevia desconexões e risco de banimento de número por uso de API não oficial do WhatsApp (**Evolution API / Baileys**). Com a adoção da **Bot API oficial do Telegram** (`https://api.telegram.org`), o perfil do risco muda:

- **Eliminado:** desconexão de sessão via QR Code, logout forçado e risco de banimento de chip/número de telefone.
- **Permanece (com novas causas):** indisponibilidade silenciosa do bot por falha de webhook/SSL, conflito de instâncias em polling (`409 Conflict`), token revogado (`401`), queda do container/servidor ou indisponibilidade do Gemini (`503` / `429`).

### Texto atualizado para o Jira

```text
Risco RK-06 (Disponibilidade) | Responsável: Júlio | P=2 S=4 Risco=8 (Mitigar) | Palavra-guia: Mais tarde

Defeito
A queda ou indisponibilidade do bot do Telegram (webhook fora do ar, falha no polling, token inválido ou erro na API) ser percebida só horas depois

Causa
Ausência de monitoramento ativo da saúde do bot e do webhook; queda silenciosa do container da API, certificado HTTPS expirado, conflito de instâncias no polling (409 Conflict) ou revogação do token no BotFather

Detecção
Healthcheck periódico do bot (getMe e getWebhookInfo) e do endpoint /health; monitoramento externo de disponibilidade; alerta automático ao administrador; testes simulados de falha (token inválido e queda do webhook/polling)

Consequências
Clientes sem resposta, acúmulo de mensagens pendentes e perda temporária do canal principal de vendas

Providência
Healthcheck do bot a cada minuto com recuperação automática do webhook/polling e alerta ao administrador em caso de falhas consecutivas (DA-DISP-I3-02); monitoramento externo do /health; plano B com canal alternativo de contato manual. Responsável: Júlio (verificação), com Rafael na implementação. Sprint 4.
```

---

## 2. Polling vs. Webhook e Conflito de Instâncias (`409 Conflict`)

| Aspecto | Long Polling (`getUpdates`) — *Dev local* | Webhook (`POST /webhook/telegram`) — *Produção* |
|---|---|---|
| **Quem inicia a conexão** | Nossa API pergunta ao Telegram em loop | Telegram envia `POST` HTTPS para nossa API |
| **Múltiplas instâncias** | **Proibido** no mesmo token (`409 Conflict` por disputa de `offset`) | **Suportado** atrás de *load balancer* (sem `409`) |
| **Cuidado de governança** | Usar bot/token exclusivo de dev (ex.: `@HortRegDevBot`) | Nunca rodar polling local com o token de produção (pois `deleteWebhook` derruba a produção) |

### Estratégia de Failover (Servidor Principal + Servidor Reserva)

Caso o projeto utilize um servidor reserva de emergência, existem duas formas de fazer a troca de canal quando o servidor principal cai:

1. **Load Balancer / Failover de DNS (recomendado — transparente):**
   - O webhook do Telegram aponta para **uma única URL** (ex.: `https://api.hortireg.com/webhook/telegram`) atrás de um *load balancer* (Cloudflare, Nginx, AWS ALB, etc.).
   - O *load balancer* verifica `GET /health` nos dois servidores. Se o principal falhar, redireciona automaticamente os `POST` para o servidor reserva em segundos — **sem precisar chamar `setWebhook`**.
2. **Troca ativa de Webhook via `setWebhook` (sem *load balancer*):**
   - Um monitor (ou o próprio servidor reserva checando `/health` do principal) detecta a queda e chama `setWebhook` apontando o bot para a URL HTTPS do servidor reserva (com o mesmo `TELEGRAM_WEBHOOK_SECRET`).
   - O Telegram passa a entregar as novas mensagens e reenvia a fila acumulada (`pending_update_count`) ao servidor reserva.
   - **Requisito comum aos dois modelos:** ambos os servidores devem compartilhar o mesmo **PostgreSQL** (e **Redis**, para estados de conversa) para não perder pedidos em andamento durante a troca.

---

## 3. Arquitetura de Mitigação em 5 Camadas

1. **Camada 1 — Coleta de saúde (Telegram + Gemini):**
   - `getMe` (valida conectividade e token / detecta `401`).
   - `getWebhookInfo` em produção (valida `url`, `last_error_message` e `pending_update_count`).
   - Estado da task de polling em dev (`ultimo_poll_ok` e detecção específica de `409 Conflict`).
   - Contador de falhas consecutivas reais no `llm.py` (detecta `503`/`429` do Gemini sem gastar cota com pings artificiais).
2. **Camada 2 — Rotina periódica a cada 60s (`DA-DISP-I3-02`):**
   - Tarefa assíncrona no `lifespan` mantendo **1 único objeto fixo em memória** (< 1 KB, sem crescimento contínuo de RAM).
   - Limiar de 2–3 falhas consecutivas antes de disparar alerta (evita falsos positivos).
   - Endpoint `GET /telegram/health` retornando `200 OK` (saudável) ou `503 Service Unavailable` (degradado).
3. **Camada 3 — Recuperação automática (auto-cura):**
   - *Webhook apagado (`url == ""`):* re-registra automaticamente via `setWebhook`.
   - *Task de polling morta por erro transitório:* reinicia com *backoff* exponencial (5s → 10s → 20s → 60s).
   - *Erros que exigem ação humana (`401`, `409`, SSL expirado):* não entra em loop agressivo; marca `503` e alerta o suporte.
4. **Camada 4 — Alertas redundantes + Monitor externo:**
   - **Separação Cliente vs. Suporte:** cliente recebe apenas mensagem amigável (`MSG_IA_FALHA`); suporte/feirante recebe alerta diagnóstico claro (Telegram vs. Gemini), **sem dados pessoais (LGPD) nem tokens**.
   - **Redundância de canais:** canal principal independente do Telegram (ex.: webhook Discord/Slack) + canal secundário (e-mail / monitor externo), com *cooldown* (ex.: 15 min) e aviso de recuperação (`✅`).
   - **Monitor externo:** *Pull* (UptimeRobot / Better Stack consultando `/telegram/health` a cada 1 min em produção) e/ou *Push / Heartbeat* (Healthchecks.io recebendo ping da nossa API a cada 1 min — funciona inclusive em `localhost`).
5. **Camada 5 — Verificação e testes automatizados (QA):**
   - Simulação de `401`, `409`, webhook apagado, erro consecutivo no Gemini, respeito ao *cooldown* e aviso de recuperação.

---

## 4. Checklist de Rastreabilidade (12 Pontos)

| # | Ponto / Risco observado | Solução técnica / operacional | Evidência / Teste | Status |
|---|---|---|---|---|
| **01** | Revisão do RK-06 (Evolution → Telegram oficial) | Atualização do risco no Jira (P=2, S=4, Risco=8) e documentação | Card no Jira + este documento | Em revisão |
| **02** | Saúde de conexão e token (`401`) | Healthcheck periódico com `getMe` (`telegram.obter_me()`) | Teste simulando `401` → `503` + alerta (`test_monitor_telegram.py`) | Concluído |
| **03** | Saúde do Webhook (SSL / URL / fila) | Healthcheck com `getWebhookInfo` (`url`, `last_error_message`, `pending_update_count`) | Teste simulando webhook apagado/erro (`test_monitor_telegram.py`) | Concluído |
| **04** | Saúde do Polling e conflito (`409`) | Monitoramento de `ultimo_poll_ok` e detecção específica de `409 Conflict` | Teste simulando `409` → alerta sem loop infinito (`test_monitor_telegram.py`) | Concluído |
| **05** | Indisponibilidade / cota do Gemini (`503`/`429`) | Fallback automático de modelo + contador de falhas consecutivas reais no `llm.py` | Teste de 3 falhas consecutivas + recuperação (`test_monitor_telegram.py`) | Concluído |
| **06** | Rotina 60s (`DA-DISP-I3-02`) e memória | Loop de 60s com estado fixo (< 1 KB) e limiar de falhas consecutivas | Teste do limiar anti-ruído e estrutura de tamanho fixo | Concluído |
| **07** | Endpoint de saúde dedicado | `GET /telegram/health` (`200`/`503`) + `POST /telegram/health/verificar` (admin) | Testes HTTP validando `200`/`503` e payload | Concluído |
| **08** | Recuperação automática (auto-cura) | Auto `setWebhook`, restart de polling com backoff e pausa em `401`/`409` | Testes dos 3 cenários (A, B e C) em `test_monitor_telegram.py` | Concluído |
| **09** | Redundância de alertas + *cooldown* | Discord/Slack + Telegram de suporte + *cooldown* + aviso de recuperação (`✅`) | Teste de *cooldown* e recuperação (`test_monitor_telegram.py`) | Concluído |
| **10** | Cliente vs. Suporte + LGPD/Segurança | Mensagem simples ao cliente; diagnóstico limpo ao suporte; `httpx` silenciado | Logs sem token nem dados pessoais | Concluído |
| **11** | Monitor externo (queda total do container) | UptimeRobot / Better Stack (Pull no `/telegram/health`) ou Healthchecks.io (`HEARTBEAT_URL`) | Suporte implementado + testado; configurar conta externa no deploy | Pronto p/ deploy |
| **12** | Governança de tokens e Plano B operacional | Tokens separados dev vs. prod + canal manual alternativo para clientes | Registrado neste documento e em `telegram-bot.md` | Documentado |

---

## 5. Implementações Futuras — Canal de Alerta por E-mail

Como evolução da redundância de alertas (Camada 4), planeja-se adicionar o envio de **alertas por e-mail** diretamente para a conta de suporte (feirante e responsáveis técnicos) em `backend/app/services/alertas.py`:

- **Opções de implementação:**
  - **SMTP assíncrono** (`aiosmtplib` ou `smtplib` em thread) usando conta dedicada (ex.: Gmail App Password, Brevo ou Zoho).
  - **API HTTP transacional** (ex.: Resend, Mailgun ou SendGrid via `httpx`, sem novas bibliotecas pesadas).
- **Variáveis previstas no `.env`:** `ALERTA_EMAIL_DESTINO` (lista separada por vírgula), `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` (ou `EMAIL_API_KEY`).
- **Comportamento:** integrado ao mesmo `_despachar()` de `alertas.py`, respeitando o mesmo *cooldown* anti-spam e enviando assunto claro (`[HortiReg] Alerta de disponibilidade — Telegram/Gemini` e `[HortiReg] Serviço recuperado`).

---

## 6. Como configurar o monitor externo e testar sob demanda

A rota `GET /telegram/health` é pública propositalmente (não expõe tokens nem dados pessoais) para ser consumida por monitores externos e *load balancers*.

### Opção A — Monitoramento Pull (Produção com URL pública HTTPS) — ex.: UptimeRobot / Better Stack

1. Crie uma conta gratuita no **UptimeRobot** (ou **Better Stack**).
2. Clique em **Add New Monitor** → tipo **HTTP(s)**.
3. Informe a URL pública da API:
   ```text
   https://<seu-dominio-da-api>/telegram/health
   ```
4. Defina o intervalo de checagem (1 min ou 5 min).
5. Configure os contatos de alerta (e-mail, Discord, Slack ou app mobile).
6. **Como funciona:** enquanto a API retornar `200 OK`, o status fica verde. Se retornar `503` (Telegram ou Gemini degradado) ou der *timeout*/*connection refused* (container/servidor caiu), o monitor dispara alerta automaticamente.

### Opção B — Monitoramento Push / Heartbeat (funciona até em `localhost` sem URL pública) — Healthchecks.io

1. Crie uma conta gratuita em **https://healthchecks.io** e clique em **Add Check**.
2. Defina **Period = 1 minute** e **Grace Time = 2 minutes** (tolerância antes de alertar).
3. Configure os canais de notificação (e-mail, Discord, Slack, etc.).
4. Copie a URL de ping gerada (`https://hc-ping.com/<seu-uuid>`) e cole no `.env`:
   ```env
   HEARTBEAT_URL=https://hc-ping.com/<seu-uuid>
   TELEGRAM_MONITOR_ATIVO=true
   ```
5. Reinicie o container (`docker compose up -d api`). A cada 60s, se Telegram e Gemini estiverem saudáveis, `monitor_telegram.py` faz um `GET` nessa URL. Se a API cair ou ficar degradada por mais de 2 minutos, o Healthchecks.io dispara o alerta.

### Verificação sob demanda (QA / Admin)

Para não precisar aguardar o ciclo de 60 segundos durante testes ou auditoria:

```bash
# 1. Obter token de administrador
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"login":"admin","senha":"<SUA_SENHA>"}' | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 2. Disparar verificação imediata
curl -i -X POST http://localhost:8000/telegram/health/verificar \
  -H "Authorization: Bearer $TOKEN"
```

A rota executa `monitor_telegram.verificar_uma_vez()` imediatamente e devolve `200` (saudável) ou `503` (degradado) com o diagnóstico JSON completo.
