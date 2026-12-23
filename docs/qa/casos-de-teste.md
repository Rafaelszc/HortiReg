# Casos de teste e rastreabilidade

QA: Nidlan Hendell (Release 3). Fonte dos IDs: Plano de Teste v1.1, seção 8. Atualizado em 22/12/2026 (regressão final da R3 na `develop` `6fd9463`, pós-PR #88: CI 100% verde no [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715), 21 `.feature` na API e 7 specs Cypress Electron).

Cada caso aponta para a US (issue do Jira), para o cenário automatizado que o verifica e para a última execução. O cenário passando no CI é a evidência do critério de aceite. Os arquivos de teste ficam em:

- API e bot: `backend/tests/features/*.feature`, com os passos em `backend/tests/test_*.py`.
- Painel: `frontend/cypress/e2e/*.feature`.

**Status:** Especificado: `.feature` escrito pelo QA com `@wip` (não roda no CI), aguardando os passos · Passou (CI) · Passou (local): ainda não está na `develop` · Falhou: tem bug aberto · Bloqueado · Pendente: a US ainda não foi feita · Manual.

## Release 1 (Sprint 1)

| CT | US / issue | Cenário automatizado | Status | Evidência |
|---|---|---|---|---|
| CT-01 | US-01 / SCRUM-25 | Job `backend` do `ci.yml` (PR com testes passando) | Passou (CI) | Runs verdes na `main` (2/2) |
| CT-02 | US-01 / SCRUM-25 | Jobs `security` (bandit, pip-audit, npm audit) e `backend` | Passou (CI) | O pipeline barrou a branch da US-06 (BUG-05 / SCRUM-75) |
| CT-03 | US-02 / SCRUM-26 | `login.feature` "Login do administrador com credenciais válidas"; Cypress `login.feature` "Login com credenciais válidas" | Passou (CI) | Regressão de 11/11 |
| CT-04 | US-02 / SCRUM-26 | Sem cenário: comando de administração por WhatsApp só chega com a US-18 | Pendente | Escopo da R3 |
| CT-05 | US-02 / SCRUM-26 | `login.feature` "Bloqueio após 5 senhas incorretas seguidas" e "Login com senha incorreta não revela se o login existe" | Passou (CI) | Regressão de 11/11 |
| CT-06 | US-03 / SCRUM-27 | `produtos.feature` "Cadastrar produto no catálogo"; Cypress "Cadastrar produto e alterar o preço" | Passou (CI) | Regressão de 11/11 |
| CT-07 | US-03 / SCRUM-27 | `produtos.feature` "Não permite produto com nome repetido", "Não permite preço negativo", "Não permite nome vazio" | Passou (CI) | Regressão de 11/11 |
| CT-08 | US-04 / SCRUM-28 | `produtos.feature` "Alterar o preço de um produto" | Passou (CI) | Regressão de 11/11 |
| CT-09 | US-04 / SCRUM-28 | `produtos.feature` "Pedido já feito mantém o preço antigo", "Inativar produto o tira dos novos pedidos"; Cypress "Inativar produto" | Passou (CI) | O produto é inativado, nunca excluído |
| CT-10 | US-05 / SCRUM-29 | `pedido.feature` "Pedido por texto com itens do catálogo" | Passou (CI) | Regressão de 11/11 |
| CT-11 | US-05 / SCRUM-29 | `pedido.feature` "Mensagem sem nenhum item do catálogo" | Passou (CI) | Regressão de 11/11 |
| CT-12 | US-05 / SCRUM-29 | `pedido.feature` "Mensagem tentando alterar as regras do sistema" | Passou (CI) | Regressão de 11/11 |
| CT-61 | US-05 / BUG-01 (SCRUM-71) | `pedido.feature` "IA devolve quantidade negativa ou zero" | Passou (CI) | PR #16; [run 43144352377](https://github.com/Rafaelszc/HortiReg/actions/runs/43144352377) |

## Release 2 (Sprints 2 e 3)

| CT | US / issue | Cenário automatizado | Status | Evidência |
|---|---|---|---|---|
| CT-13 | US-06 / SCRUM-30 | `pedido_audio.feature` "Pedido por áudio com nomes regionais" | Passou (CI) | PR #18 (BUG-05 / SCRUM-75 corrigido); [run 43144352377](https://github.com/Rafaelszc/HortiReg/actions/runs/43144352377). Homologação com nota de voz real pendente (sem ambiente) |
| CT-14a a CT-14g | US-06 / SCRUM-30 | `pedido_audio.feature`: 7 cenários `@excecao` (áudio longo, formato, ininteligível, arquivo grande, falha no download, IA fora do ar, tempo esgotado) | Passou (CI) | PR #18; [run 43144352377](https://github.com/Rafaelszc/HortiReg/actions/runs/43144352377) |
| CT-15, CT-16 | US-07 / SCRUM-31 | `pedido_itens_ambiguos.feature` (`@wip`) | Especificado | Cenários prontos; faltam os passos e a implementação |
| CT-17 | US-08 / SCRUM-32 | `pedido_confirmacao.feature` "Cliente confirma o pedido" (`1` e `confirmar`) | Passou (CI) | PR #13; [run 43144352377](https://github.com/Rafaelszc/HortiReg/actions/runs/43144352377) |
| CT-18 | US-08 / SCRUM-32 | `pedido_confirmacao.feature` "Resposta ambígua à confirmação" | Passou (CI) | PR #13; corrige o BUG-02 (SCRUM-72); [run 43144352377](https://github.com/Rafaelszc/HortiReg/actions/runs/43144352377) |
| CT-19 | US-08 / SCRUM-32 | `pedido_confirmacao.feature` "Confirmação vinda de outro número" | Passou (CI) | PR #13; o log não traz o telefone; [run 43144352377](https://github.com/Rafaelszc/HortiReg/actions/runs/43144352377) |
| CT-19b | US-08 / SCRUM-32 | `pedido_confirmacao.feature` "Cliente cancela ou pede correção" | Passou (CI) | PR #13; [run 43144352377](https://github.com/Rafaelszc/HortiReg/actions/runs/43144352377) |
| CT-20, CT-20b, CT-21 | US-09 / SCRUM-33 | `pedido_correcao_cancelamento.feature` (`@wip`) | Especificado | Sprint 3 |
| CT-22 | US-10 / SCRUM-34 | `pedido_expiracao.feature` "Pedido expira sem confirmação" | Passou (CI) | PR #14; [run 43144352377](https://github.com/Rafaelszc/HortiReg/actions/runs/43144352377) |
| CT-23 | US-10 / SCRUM-34 | `pedido_expiracao.feature` "Confirmação depois da expiração" | Passou (CI) | PR #14; [run 43144352377](https://github.com/Rafaelszc/HortiReg/actions/runs/43144352377) |
| CT-23b | US-10 / SCRUM-34 | `pedido_expiracao.feature` "Pedido dentro do prazo não expira" | Passou (CI) | PR #14; [run 43144352377](https://github.com/Rafaelszc/HortiReg/actions/runs/43144352377) |
| CT-24, CT-25, CT-25b | US-11 / SCRUM-35 | `pedido_endereco.feature` (3 cenários), com testes complementares em `test_endereco.py`; o CT-25b verifica a LGPD (endereço fora dos logs) | Passou (CI) | PR #31; [run 45924966506](https://github.com/Rafaelszc/HortiReg/actions/runs/45924966506) |
| CT-26, CT-27 | US-12 / SCRUM-36 | API: `backend/tests/features/pedidos_do_dia.feature` (lista do dia, dia vazio, exige autenticação); painel: Cypress `pedidos_do_dia.feature` (2 cenários) | Passou (CI) | PR #29; [run 45924966506](https://github.com/Rafaelszc/HortiReg/actions/runs/45924966506); Cypress no [run 45923644250](https://github.com/Rafaelszc/HortiReg/actions/runs/45923644250) |

### Bot do Telegram (SCRUM-80 / SCRUM-81, PR #32)

Sem `.feature` (Gherkin) no PR: os casos abaixo são verificados por testes unitários em `backend/tests/test_telegram.py` (14 testes). Falta o Gherkin exigido pela DoD (Q-03, DoD nº 21).

| CT | US / issue | Verificação | Status | Evidência |
|---|---|---|---|---|
| CT-62 | SCRUM-80/81 | Pedido por texto e por áudio no Telegram, com resumo, botões e confirmação por `1`/`2`/`3` ou callback (`test_telegram.py`) | Passou (CI), sem Gherkin | PR #32; [run 45924966506](https://github.com/Rafaelszc/HortiReg/actions/runs/45924966506) |
| CT-63 | SCRUM-80/81 | Idempotência por `update_id`, grupo ignorado, `/start` e `/ajuda`, rotas `/telegram/*` exigem admin | Passou (CI), sem Gherkin | PR #32; [run 45924966506](https://github.com/Rafaelszc/HortiReg/actions/runs/45924966506) |
| CT-64 | Segurança / SCRUM-83 (BUG-07) | `webhook_seguranca.feature`: `POST /webhook/telegram` sem secret configurado recusa update forjado (HTTP 503) e exige secret no modo webhook | Passou (CI) | PR #55 mesclado em 10/12 (`177c12d`); 142/142, cobertura 86%; fecha BUG-07 |
| CT-65 | SCRUM-80/81 | Smoke manual com o bot real (`@HortRegBot`): texto, áudio, endereço, 1/2/3, botões | Manual, pendente | Precisa do token do bot na homologação |

## Release 3 (Sprints 4 e 5)

| CT | US / issue | Cenário automatizado | Status | Evidência |
|---|---|---|---|---|
| CT-66 a CT-71 | US-17 / SCRUM-41 | `pedido_geocodificacao.feature`: geocodificação de endereço ao confirmar (OK, não encontrado, ambíguo, serviço fora, cache) | Passou (CI) | PR #58 (`665506a`); regressão final [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| CT-72 | US-17 / SCRUM-41 | Selo de status de geocodificação no painel (Cypress / build) | Passou (CI) | PR #58 (`665506a`); [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| CT-28, CT-29 | US-13 / SCRUM-37 | API `separacao.feature` + Cypress `separacao.feature`: total por produto do dia e mesmo produto em unidades diferentes | Passou (CI) | PR #65 (`f6c1f91`); [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| CT-30, CT-31 | US-14 / SCRUM-38 | `exportacao.feature` (antecipada da R4): exportação do relatório em PDF/WhatsApp e tratamento de falha | Passou (CI) | PR #66 (`d8e4822`); [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| CT-32, CT-33 | US-15 / SCRUM-39 | API `notificacao_status.feature` + Cypress `notificacao_status.feature`: saída para entrega e sessão indisponível | Passou (CI) | PR #80 (`ef415c1`); [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| CT-34, CT-35 | US-16 / SCRUM-40 | API `turno_selecao_pedidos.feature` + Cypress `turno_selecao_pedidos.feature`: seleção de turno e bloqueio sem endereço validado | Passou (CI) | PR #85 (`7fc734e`); [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| CT-38, CT-39 | US-18 / SCRUM-42 | `catalogo_mensagem.feature`: alteração de preço por mensagem e comando ambíguo/inexistente | Passou (CI) | PR #68 (`8bac34a`), [run 49452273440](https://github.com/Rafaelszc/HortiReg/actions/runs/49452273440) e [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| CT-46, CT-47 | US-22 / SCRUM-46 | API `historico.feature` + Cypress `historico.feature` (antecipada da R4): filtro do histórico e filtro sem resultado | Passou (CI) | PR #67 (`54ed125`); [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| CT-73 | BUG-06 / SCRUM-76 | `test_fila.py`: mensagem reprocessada na reserva da fila não cria segundo pedido | Passou (CI) | PR #81 (`c24d12e`); [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| CT-74 | RK-07 / SCRUM-62 | Resumo do pedido com contagem total de itens e conferência automática | Passou (CI) | PR #88 (`6fd9463`); [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |

## Release 4 (planejados)

CT-40 a CT-45 (US-19, US-20 e US-21) estão Pendentes para a Sprint 6 (R4). US-14 (CT-30/31) e US-22 (CT-46/47) foram antecipadas e entregues na R3.

## Drivers arquiteturais e segurança

| CT | Driver / issue | Verificação | Status | Evidência |
|---|---|---|---|---|
| CT-48 | DA-CONF-I1-01 / SCRUM-47 | Script com os 50 áudios de referência | Pendente | O conjunto de referência ainda não existe |
| CT-49 | DA-DISP-I1-02 / SCRUM-48, RK-04 / SCRUM-59 | `test_pico_carga.py` (50 pedidos, 30% áudio, 0 perdas, semáforo LLM e `/monitor/desempenho`) + script k6 `deploy/carga/pico_feira.js` | Passou (CI) | PR #86 (`3dbb48b`); [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715). Execução k6 em homologação externa pendente para R4 |
| CT-50 | DA-USAB-I1-03 / SCRUM-49 | Teste de usabilidade | Manual, pendente | — |
| CT-51 | DA-CONF-I2-01 / SCRUM-50, RK-02 / SCRUM-57 | `pedido.feature` "Webhook reenviado não gera pedido duplicado" e `test_duplicidade_carga.py` (1.000 mensagens, 20% reenviadas) | Passou (CI) | 0 duplicados; PR #15; [run 43144352377](https://github.com/Rafaelszc/HortiReg/actions/runs/43144352377) |
| CT-52 | DA-DISP-I2-02 / SCRUM-51 | `deploy/ensaio-rollback.sh`: deploy normal + deploy com falha injetada (banco inacessível) na homologação local | Passou (CI) | PR #30 em revisão. Local: 2,5 s fora do ar, rollback em 41,8 s; CI [run 45691331085](https://github.com/Rafaelszc/HortiReg/actions/runs/45691331085): 1,5 s e 32,4 s. Registro: `docs/releases/release-2/deploys-homologacao.csv` |
| CT-53 | DA-USAB-I2-03 / SCRUM-52 | Cronometrar a troca de preço no painel | Manual, pendente | Medir junto com o Q-11 |
| CT-54 | DA-CONF-I3-01 / SCRUM-53 | `fila_retentativa.feature`: 7 cenários (gravação e aviso, reprocessamento quando a IA volta, falha de 30 min com 3 clientes, reenvio durante a falha, prazo esgotado, áudio na retentativa, ordem de chegada) | Passou (CI) | PR #26 (mesclado em 25/11); regressão final [run 45684180353](https://github.com/Rafaelszc/HortiReg/actions/runs/45684180353). Fecha o BUG-03 (SCRUM-73) |
| CT-55 | DA-DISP-I3-02 / SCRUM-54, RK-06 / SCRUM-61 | `monitor_sessao.feature` + `test_monitor.py` + Cypress `alerta_canais.feature` (detecção de queda, reconexão e alerta) | Passou (CI) | PR #69 (`cffe9da`); [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| CT-56 | DA-USAB-I3-03 / SCRUM-55, RK-09 / SCRUM-64 | `mensagens_erro.feature` + `pedido_audio.feature` + `pedido.feature` + catálogo `docs/qa/mensagens-de-erro.md` | Passou (CI) | PR #70 (`9f14de3`); [run 50716889715](https://github.com/Rafaelszc/HortiReg/actions/runs/50716889715) |
| CT-57 | Segurança / US-05 | `webhook_seguranca.feature`: sem token, token incorreto, token na URL, token no cabeçalho, sem token configurado (dev) | Passou (CI) | BUG-04 (SCRUM-74) corrigido no PR #19; [run 43144352377](https://github.com/Rafaelszc/HortiReg/actions/runs/43144352377) |
| CT-58 | Segurança / US-05 | Injeção de comando ou SQL tratada como texto | Parcial | Injeção no prompt coberta pelo CT-12; SQL só por ORM parametrizado, sem cenário próprio |
| CT-59 | Segurança / US-02 | `test_auth_unidade.py::test_pedidos_exigem_admin`, `produtos.feature` "Catálogo exige autenticação" | Passou (CI) | Regressão de 11/11 |
| CT-60 | Segurança / US-01 | gitleaks e pip-audit no CI | Passou (CI) | O gitleaks detectou o BUG-05 (SCRUM-75) |
