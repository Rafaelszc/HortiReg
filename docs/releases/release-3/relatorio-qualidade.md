# Relatório de qualidade · Release 3

QA da R3: Nidlan Hendell (atualizado em **15/12/2026**, pós-merges da Sprint 4 na `develop` `f450576`). Registro inicial da Review S4: Rafael (PO e DevOps da R3). **Situação: parcial (fechamento da Sprint 4 / início da Sprint 5).** Será fechado na Review da Sprint 5 (22/12/2026), com a regressão final da R3.

Base: Plano de Qualidade v1.1 e Plano de Teste v1.1. Release anterior: [`release-2/relatorio-qualidade.md`](../release-2/relatorio-qualidade.md). Matriz completa de casos: [`docs/qa/casos-de-teste.md`](../../qa/casos-de-teste.md).

## 1. Ciclo de regressão (Sprint 4)

| Data | Alvo | Comando | Resultado |
|---|---|---|---|
| 10/12 | `develop` `d638ac0`, com `WEBHOOK_TOKEN` em `backend/.env` | `pytest` | 74 passaram, **63 falharam** (BUG-09 reproduzido) |
| 10/12 | PR #53 (BUG-09) — mesclado (`1b6cb9a`) | `pytest`, mesmo `.env` | **137/137** |
| 10/12 | PR #55 (BUG-07) — mesclado (`177c12d`) | `pytest --cov=app` + `ruff` | **142/142, cobertura 86%**, ruff limpo |
| 10/12 | PR #58 (US-17, sobre o #52) — mesclado (`665506a`) | `pytest --cov=app` + `ruff` + `npm run build` | **156/156, cobertura 87%** (`geocodificacao.py` 99%), build ok |
| 10/12 | PR #56 (CI) — mesclado (`8b71f79`) | CI de push, de PR e rerun | 3 runs com Cypress Electron verde (antes: falha em todo PR desde 27/11) |
| 10/12 | US-17 manual | `geocodificacao.consultar` contra o Nominatim real | Endereço do Centro de Campina Grande → `OK`; rua inexistente → `NAO_ENCONTRADO` |
| **10/12** | **`develop` integrada (`f450576`, PRs #52 a #60 mesclados)** | **CI GitHub Actions (pós-merge #60)** | **Todos os PRs da S4 mesclados com revisão e CI verde (anexar link do run de `f450576` no fechamento da R3)** |

Ambiente: Postgres 16 em container (`hortireg_test`), com Gemini, WhatsApp, Telegram e Nominatim simulados (`llm_fake`, `whatsapp_fake`, `telegram_fake`, `geo_fake`).

Não executado ainda na S4: smoke manual com o bot real (`@HortRegBot`, CT-65) e medição de precisão da IA com 50 áudios (CT-48).

## 2. Bugs

| ID | Jira | Bug | Severidade | Situação em 15/12 |
|---|---|---|---|---|
| BUG-06 | SCRUM-76 | Reserva de 120 s da fila pode duplicar pedido | Baixa → **Média** (repriorizado) | **Aberto**, planejado na Sprint 5 |
| BUG-07 | SCRUM-83 | Webhook do Telegram aceita update forjado | Alta | **Corrigido e mesclado** no PR #55 (`177c12d`, CT-64); Done |
| BUG-08 | SCRUM-84 | `.pyc` versionados | Baixa | **Corrigido e mesclado** no PR #54 (`6668406`); Done |
| BUG-09 | SCRUM-85 | Suíte local falha com `WEBHOOK_TOKEN` | Baixa | **Corrigido e mesclado** no PR #53 (`1b6cb9a`); Done |
| — | — | CI: Cypress falha em todo PR (Chrome 158) | Alta para o processo (bloqueia a DoD) | **Corrigido e mesclado** no PR #56 (`8b71f79`); registrado como risco RK-11 |

**Total S4: 0 bugs novos de código encontrados; 3 bugs anteriores (BUG-07, 08, 09) + falha de CI corrigidos e mesclados; 1 bug Médio aberto (BUG-06) para a Sprint 5.**

## 3. Métricas do plano de qualidade

| ID | Item | Meta | R2 (fechamento) | R3 / S4 (pós-merges, 15/12) | Observação |
|---|---|---|---|---|---|
| Q-01 | Cobertura | ≥ 80% | 85,80% | **87%** (156/156 no PR #58 mesclado) | Atinge a meta (`geocodificacao.py` 99%) |
| Q-02 | Bugs Altos abertos | 0 | 1 (BUG-07) | **0** | Atinge após merge do PR #55 (único aberto: BUG-06, Média) |
| Q-03 | US com Gherkin de sucesso e exceção | 100% | 100% (US-06 a 12) | **100%** (US-13, 15, 17, 18 e R4 refinadas) | US-17 com 6 cenários API (CT-66 a CT-71) + painel (CT-72) |
| Q-04 | PRs com ≥ 1 revisão | 100% | 68% (100% desde 12/11) | **100%** (PRs #52 a #60 mesclados com aprovação) | Proteção de branch ativa exigindo aprovação |
| Q-05 | CI verde na branch principal | ≥ 90% | `develop` 100% | PRs 20% antes do #56; **100% após PR #56** | Falhas anteriores por causa externa (Chrome 158 no runner) |
| Q-06 | Precisão da IA | ≥ 90% | N/M | N/M | SCRUM-47 (50 áudios) segue pendente |
| Q-07 | Pedidos duplicados em 1.000 mensagens | 0 | 0 | 0 (`test_duplicidade_carga.py` em todo PR) | BUG-06 (concorrência na reserva da fila) entra na S5 |
| Q-08 | Mensagens preservadas com a IA fora | 100% | 100% | 100% (regressão dos PRs) | — |
| Q-09 | Disponibilidade | ≥ 95% | N/M | N/M | Sem homologação acessível; RK-06/healthcheck em PR na S5 |
| Q-10 | Downtime e rollback | ≤ 60 s / ≤ 2 min | 1,5 s / 32,4 s (CI) | Ensaio verde nos PRs #53 e #55 (workflow de deploy) | — |
| Q-11 | Usabilidade | ver plano | N/M | N/M | IMP-11 aberto (sessão de 5 a 10 pessoas pendente) |
| Q-12 | Fluxos de exceção tratados | 100% | Áudio 7/7, texto 2/2 | + geocodificação 3/3 + Telegram sem secret | — |
| Q-13 | Vulnerabilidades altas e críticas | 0 | 0 | 0 (`pip-audit` e `npm audit` verdes) | Dependabot mensal e agrupado (#57) |
| Q-14 | Lint, bandit e segredos | 0 | 0 | 0 | `.env.*` ignorado (#54) |
| Q-15 | Previsibilidade da sprint | ≤ 20% | S2 11%; S3 N/M | **S4: 59%** (12 de 29 SP entregues) | Fora da meta; detalhes em `docs/sm/sprints/sprint-4/metricas.txt` |

## 4. Configuração do pipeline (DevOps)

Documentada em [`CONTRIBUTING.md`](../../../CONTRIBUTING.md#pipeline-de-ci), seção "Pipeline de CI".

Mudanças da S4 (todas mescladas na `develop` em 10/12):
- **#56**: Cypress no Electron.
- **#57**: Dependabot mensal e agrupado.
- **#59**: back-merge `main` → `develop`.
- **#55**: `TELEGRAM_WEBHOOK_SECRET` passa a ser obrigatório no modo webhook.
- **#58**: novas variáveis `GEOCODER_*` no `.env.example`.

## 5. Execução dos casos e DoD verificada pelo QA (Sprint 4)

### Resumo de execução (Plano de Teste §13)

| Métrica | Sprint 4 (pós-merges) |
|---|---|
| Casos novos/retestados na sprint | 8 (CT-64 do BUG-07 + CT-66 a CT-72 da US-17) |
| Automatizados e executados | 8 (+ regressão completa: 156 testes na API) |
| Passaram / Falharam | 8 / 0 (100% de aprovação) |
| Bugs abertos (crítico ou alto) | 0 (BUG-07 fechado no PR #55) |
| Drivers verificados na S4 | Nenhum novo fechado na `develop` (DA-DISP-I3-02 / CT-55 em revisão na branch `feat/healthcheck`) |

### Valores para a planilha `Definition_of_Done_HortiReg` (aba "DoD da Sprint", coluna Sprint 4 — critérios do QA)

| Nº | Critério | Sprint 4 | Evidência e observação |
|---|---|---|---|
| 2 | US concluídas atendem à DoD de US | Sim (parcial no escopo) | Os 4 itens entregues (BUG-07, BUG-08, BUG-09, US-17) foram mesclados com revisão, testes e aceite do PO; os demais voltaram ao backlog |
| 7 | Bugs da sprint registrados com evidência e severidade | Sim | BUG-07 a BUG-09 no Jira (SCRUM-83 a 85) e BUG-06 (SCRUM-76) repriorizado para S5 |
| 8 | Nenhum bug crítico ou alto aberto sem plano | Sim | 0 críticos/altos abertos após merge do PR #55 (BUG-07) |
| 9 | Regressão dos itens afetados executada | Sim | 156/156 testes (87% cobertura) + Cypress Electron verde (#56, #58) |
| 21 | Gherkin da US automatizado e passando no CI | Sim | `pedido_geocodificacao.feature` (CT-66 a CT-71) e `webhook_seguranca.feature` (CT-64) |
| 22 | Mensagens do bot revisadas (sem silêncio) | Sim | Mensagens de erro de geocodificação (3/3) e webhook sem secret tratadas |
