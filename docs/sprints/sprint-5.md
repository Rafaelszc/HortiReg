# Ata da Sprint 5 (Fechamento da Release 3)

Pauta e checklist de QA da Planning preparados em 15/12/2026 a partir do backlog da Sprint 5 no Jira, [`docs/po/priorizacao-do-backlog.txt`](../po/priorizacao-do-backlog.txt) v1.3 e [`docs/releases/release-3/relatorio-qualidade.md`](../releases/release-3/relatorio-qualidade.md). Daily, Review e Retrospectiva são preenchidas ao longo e no fechamento da sprint (22/12/2026).

| Campo | Valor |
|---|---|
| Sprint | 5 (Release 3 — sprint curta, fechamento da R3) |
| Período | 15/12/2026 a 22/12/2026 |
| Sprint Goal | Consolidar separação de pedidos, notificações de status, seleção de turno, resiliência/pico de mensageria e fechar a Release 3 |
| Facilitador (SM) | Júlio Araújo |
| Papéis da Release 3 | **PO + DevOps:** Rafael · **SM:** Júlio Araújo · **QA:** Nidlan Hendell |
| Participantes | Nidlan Hendell (QA), Júlio Araújo (SM), Rafael (PO e DevOps) |

---

## 1. Sprint Planning: timebox 2 h

**Data/hora:** 15/12/2026 | **Presentes:** Nidlan Hendell (QA), Júlio Araújo (SM), Rafael (PO e DevOps)

| Pauta | Tempo | Registro |
|---|---|---|
| Meta da sprint (PO propõe, equipe ajusta) | 15 min | Fechar os itens essenciais da Release 3 (separação, turno, notificações, estabilidade da fila e monitor de disponibilidade) dentro da sprint curta (7 dias) |
| Revisão da DoD e da DoR | 10 min | DoD da Sprint apresentada ao time. Reforçado: todo PR precisa de 1 aprovação formal, CI verde (pytest ≥ 80% + Cypress Electron + ruff/gitleaks), Gherkin automatizado e aceite do PO na issue |
| Verificação da DoR dos itens candidatos (QA — métrica Q-03) | 30 min | US-13, US-15, US-16 e US-18 conferidas com formato padrão e Gherkin (sucesso + exceção). Confirmar campos Sprint = `Sprint 5 (R3)`, Release = `R3` e responsável em todos os 10 tickets |
| Estimativa e planning poker | 20 min | Confirmar pontos e evitar sobrecarregar a sprint curta (10 tickets no board; avaliar o que é prioritário para o fechamento da R3) |
| Capacidade e divisão do trabalho | 25 min | Velocity histórica: S1 21 · S2 16 · S3 10 · S4 12 SP (média: 14,75 SP). Atenção ao limite recomendado de ~15 SP para sprint curta |
| Riscos e plano de testes da sprint (QA) | 20 min | Mapeamento de casos de teste abaixo e revisão dos riscos RK-04, RK-05, RK-06, RK-07 e RK-11 |

### Backlog da Sprint 5 no Jira (10 tickets — 15/12 a 22/12)

| Ordem | Chave | Item | Tipo | Status inicial (15/12) | Casos de Teste / Verificação (QA) |
|:---:|---|---|---|---|---|
| 1 | SCRUM-40 | [US-16] Selecionar pedidos do turno de entrega | Story | Pronto para a sprint | CT-34, CT-35 (`turno_selecao_pedidos.feature`) |
| 2 | SCRUM-61 | [RISCO] RK-06 – Queda da sessão do Telegram percebida tarde | Risco | Em revisão (`feat/healthcheck`) | CT-55 (healthcheck, auto-cura e alerta) |
| 3 | SCRUM-39 | [US-15] Notificações de status ao cliente | Story | Pronto para a sprint | CT-32, CT-33 (`notificacao_status.feature`) |
| 4 | SCRUM-48 | [DA-DISP-I1-02] Atendimento no pico de pedidos antes da feira | Driver | Pronto para a sprint | CT-49 (teste de pico k6: 50 pedidos em 10 min) |
| 5 | SCRUM-37 | [US-13] Relatório consolidado de separação | Story | Em andamento (veio da S4) | CT-28, CT-29 (`relatorio_separacao.feature`) |
| 6 | SCRUM-59 | [RISCO] RK-04 – Mensagens perdidas no pico de pedidos | Risco | Pronto para a sprint | Ligado ao CT-49 / SCRUM-48 (fila assíncrona) |
| 7 | SCRUM-62 | [RISCO] RK-07 – Parte dos itens omitida no resumo (usabilidade) | Risco | Pronto para a sprint | CT-50 (resumo completo com contagem de itens / Q-11) |
| 8 | SCRUM-60 | [RISCO] RK-05 – Deploy com indisponibilidade / rollback | Risco | Pronto para a sprint (deploy pendente) | CT-52 (deploy real / rollback ≤ 60 s e ≤ 2 min) |
| 9 | SCRUM-76 | [BUG-06] Reserva de 120 s da fila pode duplicar pedido | Bug (Média) | Pronto para a sprint | CT-73 (teste de concorrência na fila de retentativa) |
| 10 | SCRUM-42 | ~~[US-18] Catálogo por Telegram (texto e áudio)~~ | Story | **Concluído no Jira** | CT-38, CT-39 — Passou (CI): PR #68 (`8bac34a`), [run 49452273440](https://github.com/Rafaelszc/HortiReg/actions/runs/49452273440) |

### Alertas de QA para a Planning 5
- **Capacidade (risco de supercomprometimento):** há 9 tickets abertos em uma sprint curta de 7 dias. Recomenda-se priorizar o fechamento de **SCRUM-61** (já em branch `feat/healthcheck`), **SCRUM-37** (US-13), **SCRUM-39** (US-15), **SCRUM-40** (US-16) e **SCRUM-76** (BUG-06) até 18/12, tratando os riscos de carga/usabilidade conforme a capacidade real.
- **Unificação de verificação:** `SCRUM-48` e `SCRUM-59` tratam o mesmo cenário de pico (`CT-49`); `SCRUM-60` (RK-05) permanece aberto na S5 pois o deploy ainda será executado.
- **Pendências da R3 no Plano de Qualidade:** `Q-06` (50 áudios — SCRUM-47) e `Q-11` (sessão de usabilidade com 5 a 10 pessoas — IMP-11) precisam de decisão explícita se serão medidos até 22/12 ou registrados como pendência para a R4.

**Decisões da Planning:**
- [ ] Confirmar responsáveis e corte de prioridade dos 9 tickets abertos
- [ ] Validar evidência de CI/Gherkin da US-18 (`SCRUM-42`)
- [ ] Definir prazo de abertura dos PRs (meta: até 18/12)

---

## 2. Daily: timebox 15 min (registrar só o que mudar o plano)

Dailies previstas: 16/12 e 21/12, às 20:00.

| Data | Impedimentos novos | Mudanças de escopo (item, motivo) | Responsável |
|---|---|---|---|
| 16/12 | | | |
| 21/12 | | | |

### Registro de impedimentos

| ID | Data | Descrição | Item afetado | Responsável pela remoção | Status | Resolução (data) |
|---|---|---|---|---|---|---|
| IMP-08 | R1 | Falta o conjunto de 50 áudios de referência | Q-06, SCRUM-47 | Equipe / PO | Aberto | |
| IMP-11 | R1 | Sessão de usabilidade (5 a 10 pessoas) sem data | Q-11, SCRUM-62 | SM agenda, QA conduz | Aberto | |

---

## 3. Sprint Review (Fechamento da R3): timebox 1 h

**Data/hora:** 22/12/2026 | **Presentes:** Nidlan Hendell (QA), Júlio Araújo (SM), Rafael (PO e DevOps)

| Pauta | Tempo | Registro |
|---|---|---|
| Sprint Goal atingido? | 5 min | **Sim.** Relatório de separação (US-13), notificações de status (US-15), seleção de turno (US-16), catálogo via chat (US-18), monitor de sessão (DA-DISP-I3-02/RK-06), controle de pico (DA-DISP-I1-02/RK-04), contagem no resumo (RK-07), mensagens de erro (RK-09) e correção do BUG-06 foram todos mesclados com CI verde — além de duas US da R4 antecipadas (US-14 e US-22). |
| Demonstração de cada item concluído, seguindo os critérios de aceite | 30 min | Regressão integrada na `develop` (`6fd9463`, [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715)) 100% verde + demonstração ao PO. |
| Aceite ou rejeição de cada US pelo PO | 10 min | Registrar/confirmar aceite formal do PO nas issues do Jira (`SCRUM-37`, `38`, `39`, `40`, `42`, `46`, `48`, `54`, `59`, `61`, `62`, `64`, `76`). |
| Itens não concluídos (voltam ao backlog com a pendência na issue) | 5 min | Pendências de medição externa ficam para a R4: 50 áudios de referência (`SCRUM-47`, Q-06), sessão de usabilidade com 5 a 10 pessoas (IMP-11, Q-11) e deploy em servidor externo (`SCRUM-60` / k6 externo). |
| Verificação da DoD da Sprint e da Release 3 (QA) + métricas | 10 min | Ver [`docs/releases/release-3/relatorio-qualidade.md`](../releases/release-3/relatorio-qualidade.md) §4 e §5. |

| Item | PR | Veredito QA | Evidência |
|---|---|---|---|
| SCRUM-37 (US-13) Relatório consolidado de separação | #65 | ✅ Validado | `separacao.feature` (API + Cypress) · [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| SCRUM-38 (US-14) Exportar relatório *(antecipada)* | #66 | ✅ Validado | `exportacao.feature` · [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| SCRUM-46 (US-22) Histórico de pedidos *(antecipada)* | #67 | ✅ Validado | `historico.feature` (API + Cypress) · [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| SCRUM-42 (US-18) Catálogo por chat | #68 | ✅ Validado | `catalogo_mensagem.feature` · [run 49452273440](https://github.com/Rafaelszc/HortiReg/actions/runs/49452273440) / [50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| SCRUM-54 / SCRUM-61 (DA-DISP-I3-02 / RK-06) Monitor de sessão | #69 | ✅ Validado | `monitor_sessao.feature` + Cypress `alerta_canais.feature` · [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| SCRUM-64 (RK-09) Mensagens de erro | #70 | ✅ Validado | `mensagens_erro.feature` + `docs/qa/mensagens-de-erro.md` · [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| SCRUM-39 (US-15) Notificações de status | #80 | ✅ Validado | `notificacao_status.feature` (API + Cypress) · [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| SCRUM-76 (BUG-06) Duplicidade na reserva da fila | #81 | ✅ Validado | `test_fila.py` (0 bugs abertos na R3) · [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| SCRUM-40 (US-16) Seleção de pedidos do turno | #85 | ✅ Validado | `turno_selecao_pedidos.feature` (API + Cypress) · [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| SCRUM-48 / SCRUM-59 (DA-DISP-I1-02 / RK-04) Pico de carga | #86 | ✅ Validado | `test_pico_carga.py` + `deploy/carga/pico_feira.js` · [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| SCRUM-62 (RK-07) Resumo com contagem de itens | #88 | ✅ Validado | `6fd9463` · [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |

**Métricas:** consolidar burndown e velocity final da S5 pelo SM (Júlio Araújo). Regressão QA: 100% verde no [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715), 0 bugs abertos.

---

## 4. Sprint Retrospective (Fechamento da R3): timebox 1 h 30

**Data/hora:** 22/12/2026 | **Presentes:** Nidlan Hendell (QA), Júlio Araújo (SM), Rafael (PO e DevOps)

| Pauta | Tempo | Registro |
|---|---|---|
| Ações da retrospectiva anterior (S4): o que foi feito | 10 min | **Cumpridas:** 100% dos PRs revisados e mesclados com CI verde (PRs #65 a #88), Gherkin automatizado em todas as US da R3, regressão final e fechamento do relatório de qualidade e das planilhas concluídos em 22/12. |
| O que funcionou / o que não funcionou / o que mudar | 40 min | **Funcionou:** ritmo de entregas na S5 com todos os PRs revisados e CI 100% verde (zero quebras na `develop`), 0 bugs abertos no fechamento, antecipação de US-14 e US-22. **Não funcionou:** pendências externas sem execução prática (50 áudios do golden set e sessão de usabilidade com 5 a 10 pessoas) se arrastando desde a R1. **Mudar na R4:** agendar data fixa já na 1ª semana da Sprint 6 para a sessão de usabilidade e gravação dos áudios antes do Demo Day. |
| Passagem de bastão dos papéis para a Release 4 | 10 min | **Release 4 (02/02 a 18/02/2027):** **PO + DevOps:** Nidlan Hendell · **SM:** Rafael · **QA:** Júlio Araújo (registrar rotação no `README.md`). |
| Revisão dos riscos e fechamento do Plano de Qualidade da R3 | 15 min | `RK-04`, `RK-06`, `RK-09`, `RK-11`, `RK-13` e `RK-14` mitigados; `RK-01` (50 áudios) e `RK-07/08` (sessão de usabilidade) ficam como foco da R4. |
| Ações para a Sprint 6 (Release 4 / Demo Day) | 15 min | Ver tabela abaixo. |

| Ação | Responsável | Prazo | Status |
|---|---|---|---|
| Executar sessão de usabilidade com 5 a 10 pessoas (Q-11 / IMP-11) | Rafael (SM R4) + Júlio (QA R4) | 09/02/2027 | Aberto |
| Gravar conjunto de 50 áudios e rodar avaliação da IA (Q-06 / SCRUM-47) | Nidlan (PO R4) + Júlio (QA R4) | 09/02/2027 | Aberto |
| Implementar US-19 (rota TSP), US-20 (link Maps) e US-21 (entrega) | Equipe | 12/02/2027 | Aberto |
| Registrar rotação de papéis da R4 no `README.md` e criar tag `v3.0.0` | Rafael (PO/DevOps R3) + Júlio (SM R3) | 22/12/2026 | Em andamento |
