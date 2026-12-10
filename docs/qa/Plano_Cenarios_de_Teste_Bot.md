# Plano de Cenários de Teste — Bot de Pedidos (HortiReg)

Este documento reúne os cenários funcionais, de borda, de segurança e de operação administrativa para validação do fluxo de pedidos via mensageria (Telegram / WhatsApp) integrado à LLM e ao catálogo dinâmico.

---

## 1. Montagem, Edição e Cancelamento de Pedido (Fluxo de Carrinho)

### CT-01: Pedido direto e confirmação imediata (Caminho Feliz)
- **Pré-condição:** Catálogo ativo contendo Tomate (R$ 4,00/kg) e Alface Crespa (R$ 2,50/maço).
- **Ação:** O cliente envia `"Quero 2kg de tomate e 1 maço de alface"`, recebe o resumo com total de R$ 10,50 e responde `"1"` (ou `"Sim"`).
- **Resultado esperado:** O pedido muda de `PENDENTE` para `CONFIRMADO` no banco, o cliente recebe mensagem de confirmação e o administrador recebe o resumo do pedido.

### CT-02: Pedido, adição de novos itens e confirmação
- **Pré-condição:** Cliente inicia um pedido com `"2kg de tomate"`.
- **Ação:** Após receber o resumo inicial, o cliente envia `"Bota também 1 maço de alface"` e, ao receber o novo resumo atualizado, responde `"Confirmar"`.
- **Resultado esperado:** O bot soma o novo item ao pedido pendente, recalcula o valor total (R$ 10,50) e grava ambos os itens no pedido confirmado.

### CT-03: Pedido, adição de mais itens e cancelamento
- **Pré-condição:** Cliente inicia um pedido e acrescenta itens extras antes de fechar.
- **Ação:** Após visualizar o resumo atualizado, o cliente envia `"Cancelar"` (ou `"2"`).
- **Resultado esperado:** O pedido pendente é marcado como `CANCELADO`, não entra no relatório de separação e o bot confirma o cancelamento.

### CT-04: Pedido, remoção parcial de itens e confirmação
- **Pré-condição:** Cliente solicita 3 itens (`"2kg tomate, 1kg batata e 1 maço coentro"`).
- **Ação:** Ao ver o resumo, o cliente envia `"Tira a batata"` e, após receber o resumo recalculado, responde `"1"`.
- **Resultado esperado:** Apenas Tomate e Coentro permanecem no pedido confirmado, com subtotal recalculado sem a batata.

### CT-05: Remoção de todos os itens do carrinho pendente
- **Pré-condição:** Cliente possui um pedido pendente com 2 itens.
- **Ação:** O cliente solicita a remoção dos dois itens (`"Tira tudo"` ou remove um por um até zerar).
- **Resultado esperado:** O carrinho pendente é esvaziado/cancelado automaticamente e o bot informa que não há mais itens no pedido.

### CT-06: Alteração de quantidade de um item já adicionado
- **Pré-condição:** Cliente pediu `"1kg de cenoura"`.
- **Ação:** Antes de confirmar, o cliente envia `"Na verdade coloca 2,5kg de cenoura"` e depois confirma.
- **Resultado esperado:** A quantidade do item é substituída para `2,5 kg` (não somada como `3,5 kg`) e o valor total é recalculado corretamente.

### CT-07: Tentativa de confirmação sem pedido pendente
- **Pré-condição:** Cliente não possui nenhum pedido em estado `PENDENTE`.
- **Ação:** O cliente envia `"1"` ou `"Sim"`.
- **Resultado esperado:** O bot informa que não há pedido aguardando confirmação e orienta o cliente a enviar os itens desejados.

---

## 2. Entrada Multimodal (Áudio e Texto) e Linguagem Natural

### CT-08: Pedido completo via mensagem de voz (áudio limpo)
- **Pré-condição:** Produtos solicitados estão ativos no catálogo.
- **Ação:** O cliente grava um áudio pedindo *"Dois quilos de tomate, um maço de alface e meio quilo de cenoura"*.
- **Resultado esperado:** O backend baixa o áudio, valida formato/duração, extrai os 3 itens via LLM e devolve o resumo textual para confirmação.

### CT-09: Fluxo híbrido (pedido por áudio, edição por texto)
- **Pré-condição:** Pedido iniciado por mensagem de áudio com 3 itens.
- **Ação:** O cliente digita `"Tira o coentro"` e em seguida digita `"1"` para confirmar.
- **Resultado esperado:** O contexto do pedido pendente é mantido independentemente do canal de entrada ser áudio ou texto.

### CT-10: Áudio com autocorreção na mesma fala
- **Pré-condição:** Cebola e Alface ativos no catálogo.
- **Ação:** O cliente envia um áudio dizendo *"Manda 1kg de cebola... quer dizer, bota 2kg de cebola logo, e dois maços de alface"*.
- **Resultado esperado:** A LLM interpreta a correção do falante e extrai `2 kg` de cebola e `2 maços` de alface.

### CT-11: Áudio inválido, mudo ou acima do limite de duração
- **Pré-condição:** Limite máximo de duração configurado em `services/audio.py`.
- **Ação:** O cliente envia um áudio em branco/ruído incompreensível ou um áudio de 5 minutos.
- **Resultado esperado:** O sistema rejeita o áudio sem quebrar o webhook e solicita que o cliente envie um áudio mais curto ou escreva o pedido.

### CT-12: Envio de mídia não suportada (foto, figurinha ou documento)
- **Pré-condição:** Chat ativo com o bot.
- **Ação:** O cliente envia uma imagem, sticker ou arquivo PDF.
- **Resultado esperado:** O bot responde de forma amigável informando que processa apenas mensagens de texto ou áudio.

---

## 3. Ambiguidades, Catálogo Dinâmico e Itens Indisponíveis

### CT-13: Pedido parcialmente atendido (item disponível + item fora do catálogo)
- **Pré-condição:** Tomate está ativo; Morango não existe ou está inativo no catálogo.
- **Ação:** O cliente envia `"2kg de tomate e 1kg de morango"`.
- **Resultado esperado:** O bot informa que Morango não está disponível hoje, monta o resumo apenas com os 2kg de Tomate e pergunta se deseja confirmar assim.

### CT-14: Todos os itens solicitados indisponíveis
- **Pré-condição:** Nenhum dos itens pedidos consta no catálogo ativo.
- **Ação:** O cliente envia `"2kg de inhame e 1 maço de couve"`.
- **Resultado esperado:** O bot informa que os itens não estão disponíveis, exibe os produtos disponíveis no dia e não cria pedido vazio.

### CT-15: Quantidade ou unidade de medida ambígua
- **Pré-condição:** Tomate vendido por `kg` e Alface por `maço`.
- **Ação:** O cliente envia `"Quero dois de tomate e um de alface"`.
- **Resultado esperado:** A LLM sinaliza dúvida/ambiguidade na unidade de medida e o bot pede confirmação se seriam `2 kg` de tomate e `1 maço` de alface antes de fechar.

### CT-16: Item desativado pelo administrador durante a negociação
- **Pré-condição:** Cliente tem pedido pendente contendo Cenoura; administrador desativa Cenoura no painel antes da confirmação.
- **Ação:** O cliente envia `"1"` para confirmar o pedido.
- **Resultado esperado:** O sistema revalida a disponibilidade no momento da confirmação, bloqueia o fechamento com item esgotado e solicita revisão do pedido.

### CT-17: Consulta de catálogo / saudação inicial
- **Pré-condição:** Catálogo possui itens ativos cadastrados.
- **Ação:** O cliente envia `/start` ou `"Bom dia, o que tem na horta hoje?"`.
- **Resultado esperado:** O bot responde com saudação e lista os produtos disponíveis no dia com suas respectivas unidades e preços.

---

## 4. Endereço de Entrega e Histórico do Cliente

### CT-18: Primeiro pedido de cliente sem endereço cadastrado
- **Pré-condição:** Cliente novo sem endereço salvo no banco.
- **Ação:** O cliente monta o pedido e confirma os itens.
- **Resultado esperado:** Antes de finalizar o registro para entrega, o bot solicita o endereço de entrega e salva no cadastro do cliente.

### CT-19: Cliente recorrente com endereço já cadastrado
- **Pré-condição:** Cliente já possui endereço registrado de pedido anterior.
- **Ação:** O cliente confirma os itens de um novo pedido.
- **Resultado esperado:** O bot exibe o endereço salvo anteriormente e pergunta se a entrega será no mesmo local ou em um novo endereço.

### CT-20: Repetição do último pedido com todos os itens ativos
- **Pré-condição:** Cliente possui um pedido confirmado anterior e todos os itens continuam disponíveis.
- **Ação:** O cliente envia `"Manda o mesmo pedido da semana passada"`.
- **Resultado esperado:** O bot recupera os itens do último pedido confirmado, aplica os preços vigentes do catálogo atual e exibe o resumo para confirmação.

### CT-21: Repetição do último pedido com item fora de estoque
- **Pré-condição:** Último pedido continha 3 itens, mas 1 deles foi desativado no catálogo hoje.
- **Ação:** O cliente solicita repetir o último pedido.
- **Resultado esperado:** O bot monta o resumo com os 2 itens disponíveis, avisa qual item ficou de fora por indisponibilidade e aguarda confirmação.

---

## 5. Expiração, Concorrência e Idempotência

### CT-22: Expiração automática por inatividade (`expiracao.py`)
- **Pré-condição:** Cliente recebeu o resumo do pedido e não respondeu dentro do tempo limite configurado.
- **Ação:** O agendador (`APScheduler`) executa a verificação de pedidos pendentes expirados.
- **Resultado esperado:** O pedido é atualizado para `EXPIRADO` no banco e o bot envia uma notificação avisando o cliente que o pedido expirou por inatividade.

### CT-23: Resposta de confirmação após pedido expirado
- **Pré-condição:** Pedido do cliente já foi marcado como `EXPIRADO`.
- **Ação:** O cliente envia `"1"` após o prazo limite.
- **Resultado esperado:** O bot informa que o pedido anterior já expirou e pergunta se deseja enviar os itens novamente.

### CT-24: Idempotência de webhook (mensagens duplicadas)
- **Pré-condição:** Mensagem com `message_id` / `update_id` já processada e registrada em `MensagemProcessada`.
- **Ação:** O gateway de mensageria reenvia o mesmo payload de webhook duas vezes.
- **Resultado esperado:** O backend ignora o reenvio duplicado (`200 OK`), sem duplicar itens no carrinho nem enviar mensagens repetidas ao cliente.

### CT-25: Envio de novo pedido completo enquanto já existe um pendente
- **Pré-condição:** Cliente tem um pedido pendente aguardando confirmação.
- **Ação:** O cliente envia uma nova lista diferente sem confirmar nem cancelar a anterior.
- **Resultado esperado:** O bot pergunta se o cliente deseja adicionar os novos itens ao pedido pendente ou substituir pelo novo pedido.

---

## 6. Segurança e Operação Administrativa

### CT-26: Rejeição de webhook sem token válido (`webhook_auth.py`)
- **Pré-condição:** `TELEGRAM_WEBHOOK_SECRET` ou token da Evolution API configurado no `.env`.
- **Ação:** Uma requisição `POST` chega ao endpoint de webhook sem o cabeçalho de autenticação ou com token incorreto.
- **Resultado esperado:** A API retorna `401 Unauthorized` e não processa o payload.

### CT-27: Atualização de preço pelo administrador via chat
- **Pré-condição:** Mensagem enviada a partir do `TELEGRAM_ADMIN_CHAT_ID` autorizado.
- **Ação:** O administrador envia `"Atualiza o tomate para 5,50"`.
- **Resultado esperado:** O preço do Tomate é atualizado no banco de dados e o bot responde confirmando a alteração.

### CT-28: Pausa de produto esgotado pelo administrador via chat
- **Pré-condição:** Produto Coentro está ativo e mensagem vem do chat administrativo autorizado.
- **Ação:** O administrador envia `"Acabou o coentro"`.
- **Resultado esperado:** O produto Coentro é marcado como indisponível no catálogo imediatamente.

### CT-29: Bloqueio de comandos administrativos para clientes comuns
- **Pré-condição:** Remetente possui `chat_id` diferente do `TELEGRAM_ADMIN_CHAT_ID`.
- **Ação:** Um cliente comum envia `"Muda o preço do tomate para 1 real"`.
- **Resultado esperado:** O sistema não executa alteração no catálogo e trata a mensagem apenas como interação comum de cliente.

### CT-30: Envio do relatório consolidado de separação ao administrador
- **Pré-condição:** Existem múltiplos pedidos com status `CONFIRMADO` no período.
- **Ação:** A rotina de consolidação diária é acionada.
- **Resultado esperado:** O bot envia ao `TELEGRAM_ADMIN_CHAT_ID` a soma total por produto (ex.: `Tomate: 8 kg`, `Alface: 5 maços`) seguida do detalhamento individual por cliente.
