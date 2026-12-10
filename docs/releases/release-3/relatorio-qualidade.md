# Relatório de qualidade · Release 3

Registro: Rafael (PO e DevOps da R3). QA da R3: Nidlan. **Situação: parcial, Review da Sprint 4 (10/12/2026).** A `develop` ainda está em `d638ac0` (26/11). Os números da S4 vêm dos PRs abertos (#53 a #59) e da regressão local de cada um. Refazer a seção 1 na `develop` depois dos merges.

Base: Plano de Qualidade v1.1 e Plano de Teste v1.1. Release anterior: [`release-2/relatorio-qualidade.md`](../release-2/relatorio-qualidade.md).

## 1. Ciclo de regressão (Sprint 4)

| Data | Alvo | Comando | Resultado |
|---|---|---|---|
| 10/12 | `develop` `d638ac0`, com `WEBHOOK_TOKEN` em `backend/.env` | `pytest` | 74 passaram, **63 falharam** (BUG-09 reproduzido) |
| 10/12 | PR #53 (BUG-09) | `pytest`, mesmo `.env` | **137/137** |
| 10/12 | PR #55 (BUG-07) | `pytest --cov=app` + `ruff` | **142/142, cobertura 86%**, ruff limpo |
| 10/12 | PR #58 (US-17, sobre o #52) | `pytest --cov=app` + `ruff` + `npm run build` | **156/156, cobertura 87%** (`geocodificacao.py` 99%), build ok |
| 10/12 | PR #56 (CI) | CI de push, de PR e rerun | 3 runs com Cypress verde (antes: falha em todo PR desde 27/11) |
| 10/12 | US-17 manual | `geocodificacao.consultar` contra o Nominatim real | Endereço do Centro de Campina Grande → `OK`; rua inexistente → `NAO_ENCONTRADO` |

Ambiente: Postgres 16 em container (`hortireg_test`), com Gemini, WhatsApp, Telegram e Nominatim simulados (`llm_fake`, `whatsapp_fake`, `telegram_fake`, `geo_fake`).

Não executado: regressão na `develop` integrada (nenhum merge na S4), Cypress local e smoke com o bot real (CT-65).

## 2. Bugs

| ID | Jira | Bug | Severidade | Situação em 10/12 |
|---|---|---|---|---|
| BUG-06 | SCRUM-76 | Reserva de 120 s da fila pode duplicar pedido | Baixa → **Média** (repriorizado) | Aberto, S5 |
| BUG-07 | SCRUM-83 | Webhook do Telegram aceita update forjado | Alta | Corrigido no PR #55 (CT-64); aceito pelo PO; Done no merge |
| BUG-08 | SCRUM-84 | `.pyc` versionados | Baixa | Corrigido no PR #54 |
| BUG-09 | SCRUM-85 | Suíte local falha com `WEBHOOK_TOKEN` | Baixa | Corrigido no PR #53 |
| — | — | CI: Cypress falha em todo PR (Chrome 158) | Alta para o processo (bloqueia a DoD) | Corrigido no PR #56; registrado como risco RK-11 |

Nenhum bug novo encontrado na S4. A falha do CI tem causa externa (atualização do runner), não do código.

## 3. Métricas do plano de qualidade

| ID | Item | Meta | R2 (fechamento) | R3 / S4 (10/12) | Observação |
|---|---|---|---|---|---|
| Q-01 | Cobertura | ≥ 80% | 85,80% | 86% (#55) / 87% (#58) | Subiu com os testes de geocodificação e de secret |
| Q-02 | Bugs Altos abertos | 0 | 1 (BUG-07) | 1 até o merge do #55; depois 0 | — |
| Q-03 | US com Gherkin de sucesso e exceção | 100% | 100% (US-06 a 12) | 100% das US da S4 e S5 refinadas (US-13, 15, 17, 18) e da R4 (US-14, 19 a 22) | US-17 com 4 critérios automatizados (CT-66 a CT-71) + painel (CT-72) |
| Q-04 | PRs com ≥ 1 revisão | 100% | 68% (100% desde 12/11) | N/M: 8 PRs abertos, nenhum mesclado | Proteção de branch exige aprovação |
| Q-05 | CI verde na branch principal | ≥ 90% | `develop` 100% | `develop` sem runs; PRs 20% (4 de 20, sem Dependabot) | Todas as falhas no Cypress (Chrome 158). Depois do #56: 3 de 3 |
| Q-06 | Precisão da IA | ≥ 90% | N/M | N/M | SCRUM-47 (50 áudios) segue pendente |
| Q-07 | Pedidos duplicados em 1.000 mensagens | 0 | 0 | 0 (`test_duplicidade_carga.py` em todo PR) | BUG-06 é o caso que esse teste não cobre |
| Q-08 | Mensagens preservadas com a IA fora | 100% | 100% | 100% (regressão dos PRs) | — |
| Q-09 | Disponibilidade | ≥ 95% | N/M | N/M | Sem homologação acessível |
| Q-10 | Downtime e rollback | ≤ 60 s / ≤ 2 min | 1,5 s / 32,4 s (CI) | Ensaio verde nos PRs #53 e #55 (workflow de deploy) | — |
| Q-11 | Usabilidade | ver plano | N/M | N/M | IMP-11 aberto |
| Q-12 | Fluxos de exceção tratados | 100% | Áudio 7/7, texto 2/2 | + geocodificação 3/3 (não encontrado, ambíguo, serviço fora) + Telegram sem secret | — |
| Q-13 | Vulnerabilidades altas e críticas | 0 | 0 | 0 (pip-audit e npm audit verdes em todos os PRs) | Dependabot passa a ser mensal e agrupado (#57); security updates continuam imediatos; audit continua em todo push |
| Q-14 | Lint, bandit e segredos | 0 | 0 | 0 | `.env.*` ignorado (#54); `.env.save` local não versionado |
| Q-15 | Previsibilidade da sprint | ≤ 20% | S2 11%; S3 N/M | **S4: 100% hoje / 59% no melhor caso** | 29 SP comprometidos; 0 mesclados; 12 em revisão. Ver `docs/sm/sprints/sprint-4/metricas.txt` |

## 4. Configuração do pipeline (DevOps)

Documentada em [`CONTRIBUTING.md`](../../../CONTRIBUTING.md#pipeline-de-ci), seção "Pipeline de CI".

Mudanças da S4:
- **#56**: Cypress no Electron.
- **#57**: Dependabot mensal e agrupado.
- **#59**: back-merge `main` → `develop`.
- **#55**: `TELEGRAM_WEBHOOK_SECRET` passa a ser obrigatório no modo webhook.
- **#58**: novas variáveis `GEOCODER_*` no `.env.example`.
