# Catálogo de mensagens de erro (RK-09 / DA-USAB-I3-03)

Toda situação de erro responde ao cliente em linguagem simples, dizendo o que fazer. Cada linha aponta o teste
`@excecao` (arquivo em `backend/tests/features/`) que a cobre.

| Situação | Mensagem (início) | WhatsApp | Telegram |
| --- | --- | --- | --- |
| Foto, vídeo, documento, figurinha, localização ou contato | Ainda não consigo ler esse tipo de mensagem | `mensagens_erro` | `mensagens_erro` |
| Erro inesperado | Tive um problema ao tratar sua mensagem | `mensagens_erro` | `mensagens_erro` |
| IA fora do ar ou lenta no texto | Não consegui processar seu pedido agora | `pedido`, `fila_retentativa` | `mensagens_erro` |
| Mensagem sem itens | Não consegui entender os itens | `mensagens_erro` | `mensagens_erro` |
| Item fora do catálogo ou inativo | preço a confirmar | `pedido_itens_ambiguos` | `mensagens_erro` |
| Áudio longo demais | Seu áudio ficou longo demais | `pedido_audio` | `mensagens_erro` |
| Áudio em formato não suportado | Não consegui abrir esse tipo de áudio | `pedido_audio` | `mensagens_erro` |
| Áudio ininteligível | Não consegui entender seu áudio | `pedido_audio` | `mensagens_erro` |
| Falha ao baixar ou ouvir o áudio | Não consegui ouvir seu áudio agora | `pedido_audio` | `mensagens_erro` |
| Endereço incompleto | pede o que falta | `pedido_endereco` | `mensagens_erro` |
| Resposta ambígua à confirmação | Não entendi sua resposta | `pedido_confirmacao` | `mensagens_erro` |
| Confirmação sem pedido pendente | Você não tem nenhum pedido aguardando | `mensagens_erro` | `mensagens_erro` |
| Confirmação depois da expiração | O pedido expirou | `pedido_expiracao` | `mensagens_erro` |

## Envio da resposta

Se o envio falhar antes de a mensagem sair (sem conexão, 429, 502, 503 ou 504), há até 3 tentativas. Tempo
esgotado na leitura e outros erros não são repetidos, para não duplicar mensagens. Esgotadas as tentativas, a falha
vai para o log: não há outro canal para avisar o cliente.

## Fora do alcance destes testes

A compreensão das mensagens por usuários reais (a "sessão com usuários" prevista no RK-09) é validação manual.
