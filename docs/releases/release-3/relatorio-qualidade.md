# Relatório de qualidade · Release 3 (Fechamento)

QA da R3: Nidlan Hendell. **Situação: fechado na Review da Sprint 5 (22/12/2026), após os merges da Release 3 na `develop` (`6fd9463`, PRs #52 a #88).**

Base: Plano de Qualidade v1.3 e Plano de Teste v1.4. Release anterior: [`release-2/relatorio-qualidade.md`](../release-2/relatorio-qualidade.md). Matriz completa de casos: [`docs/qa/casos-de-teste.md`](../../qa/casos-de-teste.md).

## 1. Ciclo de regressão final (Release 3 — Sprints 4 e 5)

| Data | Alvo | Comando / Pipeline | Resultado |
|---|---|---|---|
| 10/12 | Sprint 4 (`f450576`, PRs #52 a #60: BUG-07/08/09, US-17, CI Electron) | `pytest --cov=app` + `ruff` + Cypress Electron | **156/156**, cobertura 87%, CI verde |
| 10/12 a 15/12 | PRs #65 a #70 (US-13, US-14, US-22, US-18, DA-DISP-I3-02, RK-09) | CI GitHub Actions (backend + security + Cypress Electron) | **100% verdes** (todos mesclados com revisão) |
| 19/12 | PRs #80 e #81 (US-15 notificações, BUG-06 fila duplicada) | CI GitHub Actions | **100% verdes** |
| 20/12 | PRs #85, #86, #87 e #88 (US-16 turno, DA-DISP-I1-02/RK-04 pico, relatório Telegram, RK-07 contagem) | CI GitHub Actions | **100% verdes** |
| **20/12** | **Regressão final na `develop` integrada (`6fd9463`, pós-PR #88)** | **CI completo ([run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715))** | **100% verde: `pytest --cov=app --cov-fail-under=80` (≥ 80% garantido pelo gate), `ruff`, `bandit`, `pip-audit`, `npm audit`, `gitleaks`, build do painel e Cypress Electron (7 specs E2E) todos aprovados** |

Ambiente: Postgres 16 descartável (`hortireg_test`), com Gemini, WhatsApp, Telegram e Nominatim simulados (`llm_fake`, `whatsapp_fake`, `telegram_fake`, `geo_fake`).

Não executado nesta release (registrado como limitação conhecida para a R4):
- Medição estatística de precisão da IA no conjunto de 50 áudios de referência (CT-48 / `SCRUM-47`, IMP-08).
- Sessão presencial/remota de usabilidade com 5 a 10 pessoas (CT-50 e CT-53 / Q-11, IMP-11).
- Execução do script `k6` (`deploy/carga/pico_feira.js`) contra servidor de homologação externo (o cenário de 50 pedidos com 30% áudio foi validado via `test_pico_carga.py` no PR #86).

## 2. Bugs encontrados × corrigidos na Release 3

| ID | Jira | Bug | Severidade | Situação em 22/12 |
|---|---|---|---|---|
| BUG-06 | SCRUM-76 | Reserva de 120 s da fila pode duplicar pedido | Média | **Corrigido e mesclado** no PR #81 (`c24d12e`, CT-73); Done |
| BUG-07 | SCRUM-83 | Webhook do Telegram aceita update forjado | Alta | **Corrigido e mesclado** no PR #55 (`177c12d`, CT-64); Done |
| BUG-08 | SCRUM-84 | `.pyc` versionados | Baixa | **Corrigido e mesclado** no PR #54 (`6668406`); Done |
| BUG-09 | SCRUM-85 | Suíte local falha com `WEBHOOK_TOKEN` | Baixa | **Corrigido e mesclado** no PR #53 (`1b6cb9a`); Done |
| — | — | CI: Cypress falha em todo PR (Chrome 158) | Alta (processo) | **Corrigido e mesclado** no PR #56 (`8b71f79`, RK-11); Done |

**Total Release 3: 0 bugs novos de código abertos; todos os 4 bugs pendentes (BUG-06 a BUG-09) e a falha do CI foram corrigidos e validados na `develop`. Bugs em aberto no fechamento da R3: 0.**

## 3. Métricas do plano de qualidade (Fechamento R3)

| ID | Item | Meta | R2 (fechamento) | R3 (fechamento, 22/12) | Observação |
|---|---|---|---|---|---|
| Q-01 | Cobertura de testes | ≥ 80% | 85,80% | **≥ 80% (gate CI verde; 87% medido na S4 + novas suítes S5)** | [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) verde com `--cov-fail-under=80` |
| Q-02 | Bugs críticos e altos abertos | 0 | 1 (BUG-07) | **0** (0 bugs abertos de qualquer severidade) | BUG-07 (#55) e BUG-06 (#81) fechados |
| Q-03 | US com Gherkin de sucesso e exceção | 100% | 100% | **100%** | Todas as US da R3 entregues com `.feature` em `backend/tests/features/` e/ou `frontend/cypress/e2e/` |
| Q-04 | PRs integrados com ≥ 1 revisão | 100% | 68% | **100%** (PRs #52 a #88) | Proteção de branch ativa na `develop` |
| Q-05 | CI verde na branch principal | ≥ 90% | `develop` 100% | **100% na `develop`** após PR #56 (10/12 a 22/12) | Zero falhas na `develop` na S5; [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| Q-06 | Precisão da extração da IA | ≥ 90% | N/M | N/M | Conjunto de 50 áudios (`SCRUM-47`, IMP-08) segue pendente para R4 |
| Q-07 | Pedidos duplicados em 1.000 mensagens | 0 | 0 | **0** | `test_duplicidade_carga.py` + BUG-06 corrigido no PR #81 (`test_fila.py`) |
| Q-08 | Mensagens preservadas com a IA fora | 100% | 100% | **100%** | Regressão verde (`fila_retentativa.feature`) |
| Q-09 | Disponibilidade e detecção de queda | ≥ 95% / ≤ 2 min | N/M | **Parcial (detecção e pico automatizados; sem servidor externo)** | PR #69 (`monitor_sessao.feature`, alerta no painel) e PR #86 (`test_pico_carga.py`, 50 pedidos, 0 perdas) |
| Q-10 | Downtime por deploy e rollback | ≤ 60 s / ≤ 2 min | 1,5 s / 32,4 s (CI) | **Aprovado no CI** | Ensaio de deploy/rollback rodando no pipeline |
| Q-11 | Usabilidade (teste com 5 a 10 pessoas) | ver plano | N/M | N/M | Sessão pendente (IMP-11); resumo com contagem entregue no PR #88 (RK-07) |
| Q-12 | Fluxos de exceção com mensagem tratada | 100% | Áudio 7/7, texto 2/2 | **100% dos fluxos automatizados** | Catálogo consolidado em `docs/qa/mensagens-de-erro.md` + `mensagens_erro.feature` (PR #70) |
| Q-13 | Vulnerabilidades altas e críticas | 0 | 0 | **0** | `pip-audit` e `npm audit` verdes no [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| Q-14 | Lint, bandit e segredos | 0 | 0 | **0** | `ruff`, `bandit` e `gitleaks` verdes no [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| Q-15 | Previsibilidade da sprint | ≤ 20% | S2 11%; S3 N/M | **S4: 59%** (12/29 SP); **S5: entrega ampla (PRs #65 a #88)** | Consolidar cálculo final de SP da S5 pelo SM (Julio) |

## 4. Verificação da DoD por item entregue (Sprint 5)

Evidência comum de regressão integrada: `develop` `6fd9463` · [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) (100% verde).

| Item | PR | PR revisado | Gherkin / Testes (QA) | CI verde | Veredito QA |
|---|---|---|---|---|---|
| US-13 (`SCRUM-37`) Relatório de separação | #65 (`f6c1f91`) | ✅ | ✅ `separacao.feature` (API + Cypress) | ✅ | **Aprovado (QA)** |
| US-14 (`SCRUM-38`) Exportar relatório (R4 antecipada) | #66 (`d8e4822`) | ✅ | ✅ `exportacao.feature` | ✅ | **Aprovado (QA)** |
| US-22 (`SCRUM-46`) Histórico de pedidos (R4 antecipada) | #67 (`54ed125`) | ✅ | ✅ `historico.feature` (API + Cypress) | ✅ | **Aprovado (QA)** |
| US-18 (`SCRUM-42`) Catálogo por chat | #68 (`8bac34a`) | ✅ | ✅ `catalogo_mensagem.feature` (CT-38, CT-39) | ✅ | **Aprovado (QA)** |
| DA-DISP-I3-02 (`SCRUM-54`) / RK-06 (`SCRUM-61`) Monitor de sessão | #69 (`cffe9da`) | ✅ | ✅ `monitor_sessao.feature` + Cypress `alerta_canais.feature` (CT-55) | ✅ | **Aprovado (QA)** |
| RK-09 (`SCRUM-64`) Mensagens de erro | #70 (`9f14de3`) | ✅ | ✅ `mensagens_erro.feature` + `docs/qa/mensagens-de-erro.md` (CT-56) | ✅ | **Aprovado (QA)** |
| US-15 (`SCRUM-39`) Notificações de status | #80 (`ef415c1`) | ✅ | ✅ `notificacao_status.feature` (API + Cypress, CT-32, CT-33) | ✅ | **Aprovado (QA)** |
| BUG-06 (`SCRUM-76`) Duplicidade na fila | #81 (`c24d12e`) | ✅ | ✅ `test_fila.py` (CT-73) | ✅ | **Aprovado (QA)** |
| US-16 (`SCRUM-40`) Seleção de turno | #85 (`7fc734e`) | ✅ | ✅ `turno_selecao_pedidos.feature` (API + Cypress, CT-34, CT-35) | ✅ | **Aprovado (QA)** |
| DA-DISP-I1-02 (`SCRUM-48`) / RK-04 (`SCRUM-59`) Pico de carga | #86 (`3dbb48b`) | ✅ | ✅ `test_pico_carga.py` + `k6` (CT-49) | ✅ | **Aprovado (QA)** |
| RK-07 (`SCRUM-62`) Resumo com contagem de itens | #88 (`6fd9463`) | ✅ | ✅ testes automatizados + regressão | ✅ | **Aprovado (QA)** |

## 5. Valores finais para a planilha `Definition_of_Done_HortiReg` (critérios do QA)

### Aba "DoD da Sprint" — Coluna Sprint 5
| Nº | Critério | Sprint 5 | Evidência |
|---|---|---|---|
| 2 | US concluídas atendem à DoD de US | **Sim** | Seção 4 (PRs #65 a #88 revisados, Gherkin e CI verdes) |
| 7 | Bugs da sprint registrados com evidência e severidade | **Sim** | 0 bugs novos; BUG-06 fechado no PR #81 |
| 8 | Nenhum bug crítico ou alto aberto sem plano | **Sim** | 0 bugs abertos na R3 |
| 9 | Regressão dos itens afetados executada | **Sim** | [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) (`develop` `6fd9463`) |
| 21 | Cenários Gherkin automatizados e passando no CI | **Sim** | 21 arquivos `.feature` (API) + 7 specs Cypress Electron |
| 22 | Mensagens do bot e telas revisadas | **Sim** | PR #70 (`docs/qa/mensagens-de-erro.md`) e PR #88 |

### Aba "DoD da Release" — Coluna Release 3
| Nº | Critério | Release 3 | Evidência e observação |
|---|---|---|---|
| 4 | Ciclo de regressão executado antes da apresentação | **Sim** | [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) (`develop` `6fd9463`) |
| 7 | Relatório de qualidade da release | **Sim** | `docs/releases/release-3/relatorio-qualidade.md` |
| 25 | Teste de resiliência executado (IA e sessão) sem perda | **Sim** | `fila_retentativa.feature` + `monitor_sessao.feature` (PR #69) + `test_pico_carga.py` (PR #86) |
| 27 | Teste de usabilidade com 5 a 10 pessoas realizado | **Não** | Sessão pendente (IMP-11); replanejada para a Release 4 |
| 28 | Drivers arquiteturais da release verificados nas issues | **Sim** | DA-DISP-I3-02 (#69) e DA-DISP-I1-02 (#86) verificados no CI (k6 em homologação externa pendente para R4) |
