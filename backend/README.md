# SGV-WA – Sistema de Gestão de Vendas via WhatsApp

Automação de pedidos de hortifrúti: o cliente manda áudio/texto no WhatsApp, uma LLM (Gemini) extrai os itens, o cliente responde 1 (confirmar), 2 (corrigir) ou 3 (cancelar) e o feirante recebe a lista consolidada de separação.

## 1. Como as peças se conectam

```
 Cliente (WhatsApp)
        │  mensagem / áudio
        ▼
 Evolution API  (container, porta 8080)   ← conversa com o WhatsApp (QR Code)
        │  webhook POST /webhook/whatsapp
        ▼
 FastAPI  (container "api", porta 8000)   ← seu código Python
        │            │
        │            └──► Gemini API (internet): áudio/texto → JSON
        ▼
 PostgreSQL (container, porta 5432)       ← bancos "sgv" (seu) e "evolution" (dela)
        ▲
 Redis (container)  ← cache da Evolution API
```

Tudo roda com **um comando** (`docker compose up`, na raiz do repositório). Você não instala Postgres, Redis nem a Evolution na máquina. Os comandos `docker compose` deste guia rodam na raiz; os de Python (`pip`, `pytest`, `uvicorn`), em `backend/`.

## 2. Estrutura de pastas

```
HortiReg/
├── docker-compose.yml      # sobe Postgres, Redis, Evolution API, a API e o painel (:8081)
├── .env.example            # modelo das variáveis (copie para .env)
├── frontend/               # painel React
└── backend/
    ├── Dockerfile              # imagem da sua API (Python 3.12)
    ├── requirements.txt        # dependências Python
    ├── docker/
    │   └── init-db.sh          # cria o banco "evolution" na 1ª execução
    ├── app/
    │   ├── main.py             # cria o FastAPI, registra as rotas
    │   ├── config.py           # lê variáveis de ambiente
    │   ├── database.py         # conexão async com o Postgres
    │   ├── models/             # tabelas (Cliente, Produto, Pedido, ItemPedido)
    │   ├── schemas/pedido.py   # formato JSON que a LLM deve devolver
    │   ├── routers/
    │   │   ├── webhook.py      # recebe mensagens do WhatsApp (fluxo de confirmação)
    │   │   └── pedidos.py      # lista pedidos e relatório de separação
    │   └── services/
    │       ├── audio.py        # valida duração e formato do áudio do cliente
    │       ├── llm.py          # chamada ao Gemini (texto/áudio → itens)
    │       └── whatsapp.py     # envia mensagens / baixa áudio na Evolution API
    └── tests/                  # pytest + pytest-bdd (features/*.feature, test_*.py, conftest.py)
```

Regra de ouro: **routers** só recebem/respondem requisições; a lógica "de verdade" (LLM, WhatsApp, rotas) fica em **services**.

## 3. Pré-requisitos

| Item | Como obter |
|---|---|
| Docker Desktop | https://www.docker.com/products/docker-desktop (no Windows, habilite o **WSL 2** quando pedir) |
| Git | https://git-scm.com |
| VS Code | já tem |
| Chave do Gemini | https://aistudio.google.com/apikey (gratuita para testes) |
| Um chip/número **secundário** de WhatsApp | ⚠️ não use seu número principal (veja "Avisos") |

Confira no terminal:
```bash
docker --version
docker compose version
```

## 4. Passo a passo

### 4.1 Configurar variáveis
Na raiz do repositório:
```bash
cp .env.example .env        # Windows PowerShell: copy .env.example .env
```
Abra o `.env` e preencha:
- `POSTGRES_PASSWORD`: qualquer senha.
- `EVOLUTION_API_KEY`: string longa aleatória (é a "senha" da Evolution).
- `GEMINI_API_KEY`: a chave do AI Studio.
- `ADMIN_NUMBERS`: seu número com DDI e DDD, ex.: `5583999999999`.

### 4.2 Subir tudo
```bash
docker compose up -d --build
docker compose ps            # todos devem estar "running"/"healthy"
docker compose logs -f api   # logs da sua API (Ctrl+C para sair)
```
Teste: abra http://localhost:8000/docs (documentação interativa) e http://localhost:8000/health. O painel fica em http://localhost:8081 (crie o admin com `docker compose exec api python -m app.seed`).

> Na primeira vez o download das imagens demora alguns minutos.

### 4.3 Conectar o WhatsApp (Evolution API)

1. Abra o painel: http://localhost:8080/manager e informe a `EVOLUTION_API_KEY` quando pedir.
2. Crie uma instância chamada **sgv** (mesmo nome de `EVOLUTION_INSTANCE`), integração **WHATSAPP-BAILEYS**.
3. Clique em conectar e escaneie o QR Code com o WhatsApp do número secundário (Aparelhos conectados → Conectar aparelho).

Alternativa por linha de comando:
```bash
curl -X POST http://localhost:8080/instance/create \
  -H "apikey: SUA_EVOLUTION_API_KEY" -H "Content-Type: application/json" \
  -d '{"instanceName":"sgv","qrcode":true,"integration":"WHATSAPP-BAILEYS"}'
```

O webhook já está configurado globalmente no `docker-compose.yml` (`WEBHOOK_GLOBAL_URL=http://api:8000/webhook/whatsapp`). Dentro do Docker os containers se enxergam pelo **nome do serviço** (`api`, `postgres`, `evolution-api`), por isso não é `localhost`.

**Token do webhook:** defina `WEBHOOK_TOKEN` no `.env` (ex.: `openssl rand -hex 24`). O compose já o repassa à Evolution na URL do webhook (`?token=...`), e a API responde `401` a quem não o enviar (na URL ou no cabeçalho `X-Webhook-Token`). Vazio = sem verificação, só para desenvolvimento local. Atenção: o token na URL aparece nos logs de acesso do uvicorn; troque-o se os logs forem compartilhados. Depois de definir ou mudar o token, recrie a Evolution: `docker compose up -d evolution-api api`.

### 4.4 Testar o fluxo completo

1. De **outro** número, mande para o número conectado: *"quero 2 quilos de tomate e 3 maços de coentro"* (ou um áudio).
2. O bot responde com o resumo. Na primeira compra, ele pede o endereço (rua e número); com o endereço completo, pede **1** (confirmar), **2** (corrigir) ou **3** (cancelar).
3. Responda **1** (SIM também vale).
4. Veja os dados: http://localhost:8000/pedidos e http://localhost:8000/pedidos/separacao (relatório de separação: total por produto e unidade dos pedidos confirmados de hoje, sem conversão de unidades).

Se algo falhar: `docker compose logs -f api evolution-api`.

#### Pedido por áudio (US-06)

O cliente pode mandar o pedido em nota de voz; o áudio passa pela mesma extração e pelo mesmo resumo do texto. Nenhum pedido é criado, e o cliente recebe orientação para reenviar em áudio mais curto ou em texto, quando:

| Situação | Regra |
|---|---|
| Áudio longo demais | Mais de `AUDIO_MAX_SEGUNDOS` (padrão 60 s) ou arquivo acima de `AUDIO_MAX_BYTES` (padrão 5 MB). O áudio nem é baixado quando a duração já vem acima do limite. |
| Formato não suportado | Aceitos: `audio/ogg` (nota de voz do WhatsApp, inclusive `codecs=opus`), `audio/mpeg` (mp3), `audio/aac` e `audio/wav`. |
| Ininteligível | A IA não extraiu nenhum item. |
| Falha técnica | Erro ao baixar o áudio, erro da IA ou espera maior que `AUDIO_TIMEOUT_SEGUNDOS` (padrão 45 s). O erro vai para o log, sem o conteúdo do áudio. |

#### Endereço de entrega (US-11)

- O pedido só é confirmado com **rua e número** (`s/n` vale). Bairro e cidade são opcionais.
- O endereço pode vir sozinho, junto do pedido ou em partes, por texto ou áudio. O que falta fica em `rascunhos_endereco`; completo, vai para `clientes.endereco` e vale para os próximos pedidos.
- Quando só falta o número, uma resposta como `2` é o número da casa, sem passar pela IA. Para cancelar nesse momento, o cliente escreve `cancelar`.
- Para trocar o endereço, o cliente manda o novo. Enquanto a troca estiver incompleta, o pedido não é confirmado. Cancelar o pedido, ou fazer um novo, descarta a troca incompleta. A troca vale também para pedidos já confirmados, porque o endereço fica no cliente.
- LGPD: o endereço não vai para os logs, os erros do banco não listam valores (`hide_parameters`) e o conteúdo de `mensagens_recebidas` é apagado quando a mensagem sai da fila (`PROCESSADA` ou `FALHOU`). Registros gravados antes da US-11 não são limpos automaticamente. O texto do cliente é enviado ao Gemini para interpretação.

#### Geocodificação do endereço (US-17)

- Ao confirmar o pedido, o endereço é convertido em coordenadas no [Nominatim](https://nominatim.org/) (OpenStreetMap). Sem cidade no texto, usa `GEOCODER_CIDADE_PADRAO`.
- Resultado por endereço normalizado em `enderecos_geo` (também é o cache: o mesmo endereço não é consultado de novo).
- `GET /pedidos/dia` devolve `endereco_status`: `PRONTO_PARA_ROTA`, `A_CORRIGIR` (não encontrado, ambíguo, ou candidatos a mais de `GEOCODER_AMBIGUO_KM` entre si) ou `PENDENTE` (serviço fora do ar ou `GEOCODER_ATIVO=false`; nada vai para o cache). O painel destaca "Endereço a corrigir".
- `A_CORRIGIR`: o cliente recebe pedido de esclarecimento. Quando manda o endereço novo completo, ele substitui o dos pedidos confirmados marcados e é validado de novo.
- LGPD: endereço e coordenadas não vão para o log. O endereço é enviado ao Nominatim (terceiro), como o texto vai ao Gemini.

#### Aviso de saída para entrega (US-15)
- `PATCH /pedidos/{id}/status` com `{"status": "SAIU_PARA_ENTREGA"}` (botão "Saiu para entrega" em "Pedidos ativos"). Só vale para pedido `CONFIRMADO`; nos demais responde 409 e ninguém é avisado.
- O cliente é avisado no canal do pedido (WhatsApp ou Telegram). O aviso fica em `notificacoes`, gravado na mesma transação da mudança.
- Se o envio falhar, há até `NOTIFICACAO_REENVIOS` reenvios (padrão 3), com espera de 1, 2 e 4 min (`NOTIFICACAO_ESPERA_SEGUNDOS`, dobra a cada falha). Esgotados, o painel mostra "Notificação pendente".
- Pedido que saiu para entrega não pode mais ser editado nem cancelado pelo Telegram, e sai de "Pedidos do dia" e da lista de separação (só `CONFIRMADO`).

## 5. Comandos do dia a dia

```bash
docker compose up -d              # sobe tudo
docker compose down               # para tudo (mantém os dados)
docker compose down -v            # para e APAGA os dados (banco, sessão do WhatsApp)
docker compose restart api        # reinicia só a API
docker compose logs -f api        # logs
docker compose exec postgres psql -U sgv -d sgv   # abre o banco (\dt lista tabelas, \q sai)
docker compose up -d --build api  # depois de mudar requirements.txt
```
Editou código em `backend/app/`? O `--reload` já recarrega sozinho (volume montado).

## 6. Rodar sem Docker (opcional, para debugar no VS Code)

Em `backend/` (copie o `.env` da raiz para `backend/.env`):
```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
docker compose up -d postgres redis evolution-api
```
Defina `DATABASE_URL=postgresql+asyncpg://sgv:SUASENHA@localhost:5433/sgv` e `EVOLUTION_URL=http://localhost:8080` no `.env`, e como o webhook global aponta para `http://api:8000`, troque para `http://host.docker.internal:8000/webhook/whatsapp` no compose. Depois:
```bash
uvicorn app.main:app --reload
```

#### Rodar os testes (`pytest`)

⚠️ **Os testes apagam e recriam todas as tabelas do banco de `DATABASE_URL`.** Nunca aponte para o banco de desenvolvimento (`sgv`). Crie um banco só para os testes e informe-o ao rodar:

```bash
docker compose exec postgres psql -U sgv -d postgres -c "CREATE DATABASE hortireg_test"
# bash:
DATABASE_URL=postgresql+asyncpg://sgv:SUASENHA@localhost:5433/hortireg_test \
JWT_SECRET=$(openssl rand -hex 32) \
ADMIN_LOGIN=admin ADMIN_PASSWORD=senha-de-teste-123 pytest
```
No PowerShell, defina as mesmas variáveis com `$env:NOME = "valor"` antes de `pytest`. As variáveis do ambiente têm prioridade sobre o `backend/.env`.

## 7. Avisos importantes

- **Evolution API/Baileys não é oficial**: o WhatsApp pode banir o número. Use chip secundário nos testes; para produção avalie a **WhatsApp Cloud API** oficial da Meta.
- Nunca suba o `.env` para o Git (já está no `.gitignore`).
- Verifique na documentação da Evolution (https://doc.evolution-api.com) se os nomes de variáveis/endpoints mudaram. O `docker-compose.yml` usa a imagem `evoapicloud/evolution-api` (sem versão fixada: confira a que está rodando com `docker compose images`); o fluxo de download de áudio (`/chat/getBase64FromMediaMessage`) e o formato do webhook podem variar entre versões.
- As tabelas são criadas automaticamente na inicialização (`create_all`). Para evoluir o banco com segurança, adote **Alembic** (migrações).
- O código ainda **não** usa `ADMIN_NUMBERS` (modo admin) nem calcula rotas: são os próximos módulos.

## 8. Próximos passos (roadmap)

1. **Catálogo e admin**: endpoints CRUD de `Produto` + comandos de admin pelo WhatsApp (`ADMIN_NUMBERS`), casando `ItemPedido.nome` com `Produto` e calculando valor estimado.
2. **Seleção de pedidos para entrega** (status `CONFIRMADO` → carregado no veículo).
3. **Rotas**: resolver o TSP com `ortools` sobre as coordenadas de `enderecos_geo` (US-17, Nominatim); gerar o link `https://www.google.com/maps/dir/...`.
4. **Painel React** consumindo esta API (CORS + autenticação).
5. **Alembic**, testes dos serviços e deploy (VPS com Docker Compose).

## 9. Para estudar

- FastAPI: https://fastapi.tiangolo.com/pt/
- SQLAlchemy 2.0 async: https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html
- Docker Compose: https://docs.docker.com/compose/
- Evolution API v2: https://doc.evolution-api.com
- Gemini (saída estruturada e áudio): https://ai.google.dev/gemini-api/docs

## Catálogo por mensagem (US-18)

O relatório de separação do dia vai para os `ADMIN_NUMBERS` (WhatsApp) e os `TELEGRAM_ADMIN_IDS` (Telegram) pelo botão do painel. Com `RELATORIO_DIARIO_HORA=18:00` (HH:MM, fuso do painel) ele também é enviado sozinho, uma vez por dia; vazio desliga.

Os números de `ADMIN_NUMBERS` (WhatsApp) e os chats de `TELEGRAM_ADMIN_IDS` gerenciam o catálogo por texto ou áudio:
mudar preço, cadastrar, inativar e reativar. O bot repete o que entendeu e só aplica depois do "sim" (vale 10 minutos
e é descartado se o admin mandar outra coisa). As demais mensagens desses números seguem como pedido normal.

## Atualização de banco existente

Sem Alembic, `create_all` não adiciona colunas. Em um banco criado antes do endereço por pedido e do reinício do prazo na edição, rode uma vez:

```sql
ALTER TABLE pedidos ADD COLUMN IF NOT EXISTS endereco VARCHAR(255);
ALTER TABLE pedidos ADD COLUMN IF NOT EXISTS pendente_desde TIMESTAMPTZ;
UPDATE pedidos p SET endereco = c.endereco FROM clientes c
 WHERE c.id = p.cliente_id AND p.endereco IS NULL AND p.status IN ('CONFIRMADO', 'ENTREGUE');
```
