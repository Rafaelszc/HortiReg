# Ata da Sprint 4

Pauta da Planning preparada em 01/12/2026, antes da cerimônia, a partir da priorização do backlog, [relatório de qualidade da R2](../releases/release-2/relatorio-qualidade.md). Tudo marcado como **proposta** deve ser confirmado ou corrigido pela equipe na Planning. Daily, Review e Retrospectiva são preenchidas durante a sprint.

| Campo | Valor |
|---|---|
| Sprint | 4 (Release 3) |
| Período | 01/12 a 10/12/2026 pelo calendário; 01/12 a 16/12/2026 no Jira (alinhar) |
| Sprint Goal | Relatório de separação, endereços validados, seleção por turno e uma base mais segura e estável (Jira) |
| Facilitador (SM) | Júlio Araújo |
| Participantes | Nidlan Hendell (QA), Julio Araújo (SM), Rafael (PO e DevOps) |

---

## 1. Sprint Planning: timebox 2 h

**Data/hora:** 01/12/2026, 11:00

| Pauta | Tempo | Registro |
|---|---|---|
| Meta da sprint (PO propõe, equipe ajusta) | 15 min | Meta cadastrada no Jira (cabeçalho) |
| Revisão da DoD e da DoR | 10 min | Pendente da S3: bot do Telegram marcado Done sem DoD. Reforçar que issue só vai para Done com Gherkin, CI verde e aceite do PO |
| Verificação da DoR dos itens candidatos (US no padrão, critérios Gherkin, estimativa) | 30 min | Conferir Gherkin de US-13, US-16 e US-17 (Q-03). Status Ready no Jira para as três. SCRUM-80/81 sem US nem Gherkin: PO decide se viram US-23/US-24 |
| Estimativa e planning poker dos itens sem pontos | 30 min | Todos os 8 itens já têm pontos no Jira. US-13 caiu de 8 para 5 SP e US-16 de 5 para 2 SP em relação à priorização do backlog: confirmar |
| Capacidade e divisão do trabalho (velocity anterior, pontos por pessoa) | 20 min | Velocity: S1 21, S2 16, S3 10 SP. Ver análise de capacidade abaixo |
| Riscos da sprint (revisar a planilha: probabilidade, severidade, providências) | 15 min | Ver riscos candidatos abaixo |

### Itens candidatos

Backlog da sprint ativa "Sprint 4 (R3)" no Jira, consultado em 01/12/2026, na ordem do board. Todos em To Do / Ready.

| Ordem | Chave | Item | Tipo | Prioridade | Pontos | Responsável |
|---|---|---|---|---|---|---|
| 1 | SCRUM-37 | US-13 Relatório consolidado de separação | Story | Medium | 5 | Julio |
| 2 | SCRUM-54 | DA-DISP-I3-02 Detecção e recuperação da queda da sessão do Telegram | Driver | High | 5 | Julio |
| 3 | SCRUM-40 | US-16 Selecionar pedidos do turno de entrega | Story | High | 2 | Nidlan |
| 4 | SCRUM-41 | US-17 Geocodificação e validação de endereços | Story | Medium | 3 | Rafael |
| 5 | SCRUM-61 | RK-06 Queda da sessão do Telegram percebida só horas depois | Risco | High | 5 | Nidlan |
| 6 | SCRUM-83 | BUG-07 Webhook do Telegram aceita update forjado | Bug | Highest | 5 | Nidlan |
| 7 | SCRUM-84 | BUG-08 `__pycache__/*.pyc` versionados | Bug | Low | 1 | Rafael |
| 8 | SCRUM-85 | BUG-09 Suíte local falha com `WEBHOOK_TOKEN` no `.env` | Bug | Low | 3 | Rafael |

Total: 29 SP (Nidlan 12, Julio 10, Rafael 7).

Fora da sprint no Jira: US-07 (SCRUM-31) e US-09 (SCRUM-33), que voltaram da S3; US-15; `telegram.feature` para fechar a DoD do bot (SCRUM-80/81).

### Análise de capacidade

- Velocity em queda: 21 → 16 → 10 SP. Média das três sprints: 15,7 SP.
- 29 SP é quase o triplo da velocity da S3. Contando só Story, são 10 SP (US-13, US-16, US-17), igual à S3; os outros 19 SP são driver, risco e bugs.
- SCRUM-54 e SCRUM-61 tratam o mesmo problema (queda da sessão do Telegram, RK-06). Juntos somam 10 SP, com responsáveis diferentes. Confirmar se não é pontuação dupla.
- BUG-07 (Highest) está na posição 6. Proposta: subir para o topo, por ser o único bug Alto aberto (Q-02).
- O Jira termina a sprint em 16/12; o calendário prevê 10/12 e a Planning da S5 em 15/12. Alinhar as datas.
- Decidir se US-07 e US-09 voltam para esta sprint ou se o PO as despriorizou.

**Itens comprometidos:** (chave, pontos, responsável)

| Chave | Item | Pontos | Responsável |
|---|---|---|---|
| | | | |

**Capacidade:** velocity anterior 10 pts; comprometido ___ pts (Jira: 29); por pessoa: Nidlan ___ / Julio ___ / Rafael ___ (Jira: 12 / 10 / 7).

### Riscos candidatos

| Risco | Probabilidade | Severidade | Providência proposta |
|---|---|---|---|
| BUG-07 segue aberto e a API é exposta | Alta, se exposta | Alta | Primeiro item da sprint; teste de regressão do secret |
| Comprometer 29 SP com velocity de 10 | Alta | Média | Cortar ou ordenar por prioridade; registrar o que fica para a S5 |
| US-07 e US-09 fora da sprint pela segunda vez | Certa | Média | PO registra a decisão no backlog |
| Queda da sessão do Telegram (RK-06, SCRUM-54/61) | Alta | Alta | Health check e alerta; unificar SCRUM-54 e SCRUM-61 |
| PRs acumulados nos últimos dias (S2 e S3) | Alta | Média | PR aberto até a metade da sprint (05/12) |
| Precisão da IA não medida (Q-06, RK-01) | Média | Alta | Golden set de 50 áudios (SCRUM-47) |
| Usabilidade nunca medida (Q-11) | Alta | Média | Agendar a sessão com 5 a 10 pessoas nesta sprint (IMP-11) |
| Aceite do PO não registrado (IMP-09) | Alta | Baixa | Aceite na issue durante a Review |

**Decisões:**
- 
- 

---

## 2. Daily: timebox 15 min (registrar só o que mudar o plano)

Dailies previstas: 02/12, 07/12 e 09/12, às 20:00.

| Data | Impedimentos novos | Mudanças de escopo (item, motivo) | Responsável |
|---|---|---|---|
| 02/12 | | | |
| 07/12 | | | |
| 09/12 | | | |

### Registro de impedimentos

Herdados da S3 com status em 01/12. Atualizar a cada daily.

| ID | Data | Descrição | Item afetado | Responsável pela remoção | Status | Resolução |
|---|---|---|---|---|---|---|
| IMP-07 | R1 | Homologação sem WhatsApp real nem Gemini | US-06, US-08, US-10, US-11; Q-09 | Rafael (DevOps) | Fechado | |
| IMP-08 | R1 | Falta o conjunto de 50 áudios de referência | Q-06, SCRUM-47, US-07 | Nidlan | Aberto | |
| IMP-11 | R1 | Sessão de usabilidade sem data | Q-11 | Julio | Aberto | |
| IMP-12 | 26/11 | Webhook do Telegram forjável (BUG-07, SCRUM-83) | SCRUM-80/81; Q-02 | Nidlan | Fechado | |

### Mudanças de escopo durante a sprint

Escopo novo só entra com aprovação do PO registrada aqui (lição da S3).

| Data | Item | Entrou / Saiu | Pontos | Motivo | Aprovado por |
|---|---|---|---|---|---|
| 10/12 | SCRUM-83 (BUG-07) | Trocou de responsável: Nidlan → Rafael | 5 | O único bug Alto aberto (Q-02) não tinha sido iniciado. O código ainda aceitava update forjado | Rafael (PO) |
| 10/12 | Trabalho de DevOps sem SP: #56 (CI), #57 (Dependabot), #59 (back-merge) | Entrou | 0 | O CI vermelho em todo PR desde 27/11 bloqueava a DoD de qualquer item | Rafael (PO) |

---

## 3. Sprint Review: timebox 1 h

**Data/hora:** 10/12/2026 (preparada pelo PO; confirmar presentes na cerimônia) | **Presentes:** ___

| Pauta | Tempo | Registro |
|---|---|---|
| Sprint Goal atingido? | 5 min | **Não.** Endereços validados (US-17) e base mais segura (BUG-07) chegaram em PR. Relatório de separação (US-13) e seleção por turno (US-16) não chegaram |
| Demonstração de cada item concluído, seguindo os critérios de aceite | 30 min | Demonstração pelos cenários Gherkin no CI de cada PR (tabela abaixo) |
| Aceite ou rejeição de cada US pelo PO | 10 min | Registrado também na issue do Jira (IMP-09) |
| Itens não concluídos (voltam ao backlog com a pendência na issue) | 5 min | US-13 e SCRUM-54 (Júlio, em desenvolvimento); US-16 e SCRUM-61 (Nidlan, sem decisão: ver backlog) |
| Verificação da DoD da Sprint (QA) e métricas (burndown, velocity) | 10 min | Seções abaixo e [`metricas.txt`](../sm/sprints/sprint-4/metricas.txt) |

| Item | Aceito / Rejeitado | Motivo | Evidência |
|---|---|---|---|
| SCRUM-83 BUG-07 (5 SP) | **Aceito pelo PO**; vai para Done no merge do PR | Recusa update sem secret (503), não sobe com URL sem secret, regressão CT-64 | PR #55; `webhook_seguranca.feature`; 142 testes passando, cobertura 86% |
| SCRUM-84 BUG-08 (1 SP) | **Aceito pelo PO**; vai para Done no merge do PR | `git ls-files \| grep -c pyc` → 0; `.gitignore` cobre `__pycache__`, `*.pyc`, `.env.*` | PR #54 |
| SCRUM-85 BUG-09 (3 SP) | **Aceito pelo PO**; vai para Done no merge do PR | Suíte com 137 testes passando com `WEBHOOK_TOKEN` em `backend/.env` (antes: 63 falhas) | PR #53 |
| SCRUM-41 US-17 (3 SP) | **Aceito pelo PO**; vai para Done no merge do #52 e do #58 | 4 critérios + cache cobertos (CT-66 a CT-71) e selo no painel (CT-72) | PR #58; teste manual com o Nominatim real |
| SCRUM-37 US-13 (5 SP) | Não avaliado | Sem PR na data da Review | Júlio implementando |
| SCRUM-54 DA-DISP-I3-02 (5 SP) | Não avaliado | Sem PR | Júlio implementando |
| SCRUM-40 US-16 (2 SP) | Não avaliado | Não iniciado | — |
| SCRUM-61 RK-06 (5 SP) | Não avaliado | Sem PR | — |

> Os 4 itens aceitos são do próprio PO (Rafael). Pelo acordo de revisão, o aceite precisa do testemunho do SM (Julio), e a revisão do PR precisa de outra pessoa.

**Métricas:** planejado 29 pts. Concluído e mesclado até 10/12: 0 pts. Em revisão com aceite do PO: 12 pts. Variação: 100% hoje, 59% no melhor caso (meta do Q-15: até 20%). Detalhes, burndown e CI em [`docs/sm/sprints/sprint-4/`](../sm/sprints/sprint-4/).

### Verificação da DoD de item (US e bugs entregues)

Critérios da DoD do Jira de cada item. ✅ = atende; ⏳ = depende do merge ou de revisão de outra pessoa.

| Critério | BUG-07 (#55) | BUG-08 (#54) | BUG-09 (#53) | US-17 (#58) |
|---|---|---|---|---|
| PR revisado (1 aprovação, merge commit) | ⏳ | ⏳ | ⏳ | ⏳ (e #52 antes) |
| Critérios de aceite validados (Gherkin automatizado) | ✅ CT-64 | ✅ (verificação do repositório) | ✅ suíte inteira | ✅ CT-66 a CT-72 |
| Testes passando | ✅ 142 | ✅ | ✅ 137 | ✅ 156 |
| CI verde | ✅ API/segurança; Cypress depois do #56 | ✅ API; Cypress depois do #56 | ✅ API; Cypress depois do #56 | ⏳ Cypress depois do #56 |
| Homologação (se exigida) | n/a | n/a | n/a | n/a (teste manual com o Nominatim real) |
| Documentação atualizada | ✅ `.env.example` | ✅ `.gitignore` | n/a | ✅ README, CLAUDE.md, `.env.example` |
| Sem segredo; webhook autenticado; sem dado pessoal em log (DoD 20, 23) | ✅ | ✅ (`.env.*` ignorado) | ✅ | ✅ (endereço não vai para log) |
| Aceite do PO (testemunhado pelo SM, pois o PO também é o autor: CONTRIBUTING, Revisão) | ✅ PO 10/12; ⏳ SM | ✅ PO; ⏳ SM | ✅ PO; ⏳ SM | ✅ PO; ⏳ SM |

### Verificação da DoD da Sprint

| # | Critério | Situação |
|---|---|---|
| 1 | Sprint Goal atingido | ❌ Não (ver acima) |
| 2 | Itens concluídos atendem à DoD de item | ⏳ 4 itens esperando revisão e merge |
| 3 | Não concluídos voltam ao backlog com pendência | ✅ US-13 e SCRUM-54 com nota na priorização; os do Nidlan ficam como decisão pendente |
| 4 | Incremento demonstrado | ✅ Pelos cenários no CI dos PRs |
| 5 | Aceite registrado nas issues | ✅ Comentário nas issues SCRUM-41, 83, 84 e 85 |
| 6 | CI verde na develop | ✅ Sem push na sprint; o CI dos PRs volta a ficar verde com o #56 |
| 7 | Bugs registrados com evidência | ✅ BUG-07 a 09 (regressão de 26/11) |
| 8 | Nenhum bug Alto sem plano | ✅ BUG-07 com correção em PR |
| 9 | Regressão completa | ✅ Local nos PRs; ⏳ refazer na develop depois dos merges |
| 10 | Board atualizado | ✅ Jira em 10/12 |
| 12–13 | Atas da Review e da Retro | ✅ Review preparada; ⏳ Retro na cerimônia |
| 16 | Métricas registradas | ✅ `metricas.txt` + `Burndown.png` |
| 17 | Backlog repriorizado | ✅ `docs/po/priorizacao-do-backlog.txt` v1.3 + rank no Jira |
| 18 | Riscos atualizados | ✅ `docs/sm/registro-de-riscos.txt` v1.3 |
| 19 | Próximos itens com DoR | ✅ US-13, 14, 15, 17, 18, 19, 20, 21 e 22 refinadas no Jira (Gherkin + DoR) |
| 20 | Segredos fora do repositório | ✅ gitleaks verde; `.env.*` ignorado (#54) |

---

## 4. Sprint Retrospective: timebox 1 h 30

**Data/hora:** ____, ___ | **Presentes:** ___

| Pauta | Tempo | Registro |
|---|---|---|
| Ações da retrospectiva anterior: o que foi feito | 10 min | Ver tabela abaixo |
| O que funcionou / o que não funcionou / o que mudar | 40 min | |
| Distribuição do trabalho entre integrantes | 10 min | |
| Revisão dos riscos e do plano de qualidade | 15 min | |
| Ações para a próxima sprint | 15 min | |

### Ações da S3: o que foi feito

| Ação (Retrospectiva da S3) | Responsável | Prazo | Status |
|---|---|---|---|
| Corrigir o BUG-07 e escrever `telegram.feature` | Nidlan + Rafael | 03/12/2026 | |
| Decidir se SCRUM-80/81 viram US e voltar para "In Review" até a DoD fechar | Julio | 01/12/2026 | |
| Replanejar US-07 e US-09 com divisão de carga diferente | Nidlan + Julio | 01/12/2026 | |
| Registrar o aceite do PO nas issues da R2 | Julio | 01/12/2026 | |
| Escrever as atas no dia de cada cerimônia | Nidlan | Contínuo | |
| Registrar as métricas da S3 (Q-15) | Nidlan | 01/12/2026 | |
| Abrir PR até a metade da sprint | Equipe | Contínuo | |

### Ações para a Sprint 5

| Ação | Responsável | Prazo | Status |
|---|---|---|---|
| | | | |
