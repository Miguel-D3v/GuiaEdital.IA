# GuiaEdital.ai — API Técnica

API REST construída com **FastAPI**, **SQLAlchemy 2.0** e **PostgreSQL** para consultar rankings de candidatos do vestibular CEDERJ, autenticar usuários com Google Identity e servir como base para o assistente RAG.

## Sumário

- [Visão geral](#visão-geral)
- [Arquitetura](#arquitetura)
- [Tecnologias](#tecnologias)
- [Pré-requisitos](#pré-requisitos)
- [Instalação](#instalação)
- [Configuração](#configuração)
- [Execução](#execução)
- [Endpoints](#endpoints)
- [Autenticação](#autenticação)
- [Workers offline](#workers-offline)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Documentação interativa](#documentação-interativa)
- [Tratamento de erros](#tratamento-de-erros)

## Visão geral

A API oferece:

- consulta de candidatos por número de inscrição;
- consulta paginada de rankings por edição, instituição, curso e polo;
- autenticação pública usando Google Identity;
- emissão de JWT próprio para chamadas protegidas;
- verificação do usuário autenticado;
- processamento offline dos PDFs de resultados e do edital;
- estrutura preparada para um assistente RAG em `src/modules/chat/assistant/`.

Todas as rotas REST públicas são versionadas sob `/api/v1`.

## Arquitetura

```text
Cliente
  │
  ├── Google Identity ── id_token ─┐
  │                                ▼
  │                         POST /api/v1/auth/google
  │                                │
  │                         Validação + upsert
  │                                │
  └── Bearer JWT ◄──────────────── JWT próprio
              │
              ▼
       FastAPI + SQLAlchemy
              │
              ▼
         PostgreSQL
```

A aplicação segue separação por módulo:

- **router**: definição das rotas REST;
- **schemas**: contratos Pydantic de entrada e saída;
- **service**: regras de aplicação e orquestração;
- **repository**: consultas e operações SQLAlchemy;
- **models**: entidades SQLAlchemy;
- **security**: validação de tokens e dependências de autenticação.

## Tecnologias

- Python
- FastAPI
- Uvicorn
- SQLAlchemy 2.0
- PostgreSQL
- Pydantic
- Google OAuth/Identity — `google-auth`
- PyJWT
- python-dotenv
- pdfplumber
- Azure Blob Storage
- Google Gemini
- pgvector

## Pré-requisitos

- Python 3.11 ou superior recomendado;
- PostgreSQL disponível;
- tabelas `edicoes`, `candidatos_ranking` e `usuarios` já existentes;
- conexão com Azure quando os workers forem utilizados;
- acesso à API Gemini quando embeddings forem necessários;
- projeto Google Cloud com OAuth/Google Identity configurado;
- extensão `pgvector` e tabela `edital_chunks` para indexação do edital.

## Instalação

No Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Configuração

Crie ou mantenha um arquivo `.env` na raiz do projeto:

```env
DATABASE_URL=postgresql://usuario:senha@localhost:5432/guiaedital

GOOGLE_CLIENT_ID=seu-client-id.apps.googleusercontent.com
JWT_SECRET_KEY=uma-chave-secreta-longa-e-aleatoria
JWT_ALGORITHM=HS256
JWT_EXPIRE_HOURS=24

AZURE_STORAGE_CONNECTION_STRING=
AZURE_STORAGE_ACCOUNT_URL=
AZURE_STORAGE_CONTAINER=pdfs-brutos

GEMINI_API_KEY=
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
```

### Variáveis

| Variável | Obrigatória | Padrão | Finalidade |
|---|---:|---|---|
| `DATABASE_URL` | Sim | — | Conexão SQLAlchemy com PostgreSQL |
| `GOOGLE_CLIENT_ID` | Para autenticação | — | Audience usado na validação do ID token Google |
| `JWT_SECRET_KEY` | Para autenticação | — | Chave de assinatura dos JWT próprios |
| `JWT_ALGORITHM` | Não | `HS256` | Algoritmo de assinatura dos JWT |
| `JWT_EXPIRE_HOURS` | Não | `24` | Tempo de validade do JWT |
| `AZURE_STORAGE_CONNECTION_STRING` | Uma forma de Azure | — | Conexão direta com Blob Storage |
| `AZURE_STORAGE_ACCOUNT_URL` | Alternativa | — | URL da conta Azure com credencial padrão |
| `AZURE_STORAGE_CONTAINER` | Workers | — | Contêiner dos PDFs |
| `GEMINI_API_KEY` | Workers do edital | — | Autenticação da API Gemini |
| `GEMINI_EMBEDDING_MODEL` | Não | `gemini-embedding-001` | Modelo usado para embeddings |

A connection string do Azure pode ser substituída por `AZURE_STORAGE_ACCOUNT_URL` quando `DefaultAzureCredential` estiver configurado.

Não disponibilize credenciais reais em repositórios públicos.

## Execução

Execute a API a partir da raiz do projeto:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

A API ficará disponível em:

```text
http://localhost:8000
```

## Endpoints

### Health check

```http
GET /api/v1/health
```

Verifica se o processo da API consegue acessar o banco PostgreSQL.

**Resposta `200`**

```json
{
  "status": "ok",
  "database": "connected"
}
```

**Resposta `503`**

```json
{
  "detail": "Database unavailable"
}
```

### Login Google

```http
POST /api/v1/auth/google
Content-Type: application/json
```

O frontend deve enviar o ID token obtido pelo Google Identity:

```json
{
  "id_token": "eyJhbGciOiJSUzI1NiIs..."
}
```

Fluxo do servidor:

1. valida o ID token Google;
2. verifica o audience configurado em `GOOGLE_CLIENT_ID`;
3. extrai `sub`, `email`, `name` e `picture`;
4. cria ou atualiza o usuário em `usuarios` usando `google_sub`;
5. gera um JWT próprio;
6. retorna o usuário e o token.

**Resposta `200`**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "google_sub": "123456789",
    "email": "usuario@example.com",
    "nome": "Nome do Usuário",
    "foto_url": "https://example.com/foto.jpg",
    "criado_em": "2026-12-29T12:00:00Z",
    "atualizado_em": "2026-12-29T12:00:00Z"
  }
}
```

**Resposta `401`**

```json
{
  "detail": "Token Google inválido ou expirado."
}
```

Exemplo:

```bash
curl -X POST "http://localhost:8000/api/v1/auth/google" \
  -H "Content-Type: application/json" \
  -d '{"id_token":"ID_TOKEN_DO_GOOGLE"}'
```

### Usuário autenticado

```http
GET /api/v1/auth/me
Authorization: Bearer <jwt>
```

Endpoint protegido pela dependency `get_current_user`. O JWT precisa:

- estar assinado pela chave configurada;
- não estar expirado;
- conter `sub` com o ID local do usuário;
- referenciar um usuário existente em `usuarios`.

**Resposta `200`**

```json
{
  "id": 1,
  "google_sub": "123456789",
  "email": "usuario@example.com",
  "nome": "Nome do Usuário",
  "foto_url": "https://example.com/foto.jpg",
  "criado_em": "2026-12-29T12:00:00Z",
  "atualizado_em": "2026-12-29T12:00:00Z"
}
```

**Resposta `401`**

```json
{
  "detail": "Não autorizado.",
  "headers": {
    "WWW-Authenticate": "Bearer"
  }
}
```

Exemplo:

```bash
curl "http://localhost:8000/api/v1/auth/me" \
  -H "Authorization: Bearer SEU_JWT"
```

### Consultar candidato

```http
GET /api/v1/candidatos/{inscricao}?edicao=2026-2
```

Retorna o registro completo de um candidato em uma edição.

**Parâmetros**

| Nome | Local | Tipo | Obrigatório | Descrição |
|---|---|---|---:|---|
| `inscricao` | Path | string | Sim | Número de inscrição; os zeros à esquerda devem ser preservados |
| `edicao` | Query | string | Não | Código da edição; padrão `2026-2` |

**Resposta `200`**

```json
{
  "id": 10,
  "edicao_id": 1,
  "inscricao": "123456789",
  "nome": "Nome do Candidato",
  "instituicao": "Instituição",
  "curso": "Curso",
  "polo": "Polo",
  "situacao": "APROVADO",
  "nota_objetiva": "700.00",
  "nota_redacao": "8.50",
  "nota_final": "703.15",
  "posicao": 12,
  "total_concorrentes": 250
}
```

**Erros**

- `404`: edição não encontrada;
- `404`: inscrição não encontrada na edição.

Exemplo:

```bash
curl "http://localhost:8000/api/v1/candidatos/123456789?edicao=2026-2"
```

### Consultar rankings paginados

```http
GET /api/v1/rankings
```

Lista candidatos de uma turma ordenados pela posição.

**Parâmetros**

| Nome | Local | Tipo | Obrigatório | Padrão | Descrição |
|---|---|---|---:|---|---|
| `instituicao` | Query | string | Sim | — | Instituição |
| `curso` | Query | string | Sim | — | Curso |
| `polo` | Query | string | Sim | — | Polo |
| `edicao` | Query | string | Não | `2026-2` | Código da edição |
| `limit` | Query | integer | Não | `20` | Itens por página, entre `1` e `20` |
| `offset` | Query | integer | Não | `0` | Quantidade de itens a ignorar |

Exemplo:

```bash
curl "http://localhost:8000/api/v1/rankings?instituicao=Instituição&curso=Curso&polo=Polo&edicao=2026-2&limit=20&offset=0"
```

**Resposta `200`**

```json
{
  "edicao": "2026-2",
  "instituicao": "Instituição",
  "curso": "Curso",
  "polo": "Polo",
  "total": 250,
  "limit": 20,
  "offset": 0,
  "has_next": true,
  "items": []
}
```

## Autenticação

O fluxo possui duas categorias de token:

- **ID token Google**: enviado pelo cliente uma única vez para `/api/v1/auth/google`;
- **JWT próprio**: emitido pela API e enviado nas chamadas privadas pelo header `Authorization: Bearer <jwt>`.

O JWT é assinado com `JWT_SECRET_KEY` e contém, no mínimo:

```json
{
  "sub": "1",
  "iat": 1798524800,
  "exp": 1798611200
}
```

`sub` representa o ID local da tabela `usuarios`, não o `google_sub` do Google.

## Cálculo do ranking

A nota final utilizada pelo worker de ranking é:

```text
Nota Final = Nota Objetiva + (Nota da Redação × 0.37)
```

Após o cálculo, candidatos são agrupados por edição, instituição, curso e polo. Dentro de cada grupo, a ordenação usa:

1. maior nota final;
2. maior nota de redação;
3. maior nota objetiva;
4. número de inscrição como critério adicional.

O resultado final é arredondado para duas casas decimais.

## Workers offline

### Ranking

```powershell
python src/modules/work/ranking_worker/worker.py --edicao 2026-2
```

O worker baixa os PDFs objetiva e redação do Azure, extrai tabelas, combina registros por inscrição, calcula posições e realiza upsert no PostgreSQL.

### Edital

```powershell
python src/modules/work/edital/worker.py --edicao 2026-2
```

O worker baixa o edital, extrai texto por página, divide em chunks, gera embeddings Gemini de 1536 dimensões e substitui os chunks cuja `origem` seja `edital`.

### Orientações do sistema

```powershell
python src/modules/work/sistema/worker.py --edicao 2026-2
```

Esse worker indexa `docs/sobre_guiaedital.md` no PostgreSQL com `origem = 'sistema'`, sem apagar os chunks do edital.

## Estrutura do projeto

```text
src/
├── core/
│   ├── config.py
│   └── database.py
├── main.py
└── modules/
    ├── ranking/
    │   ├── models.py
    │   ├── schemas.py
    │   ├── repository.py
    │   ├── service.py
    │   └── router.py
    ├── chat/
    │   ├── auth/
    │   │   ├── models.py
    │   │   ├── schemas.py
    │   │   ├── security.py
    │   │   ├── repository.py
    │   │   ├── service.py
    │   │   └── router.py
    │   └── assistant/
    │       └── __init__.py
    └── work/
        ├── blob_storage.py
        ├── ranking_worker/
        ├── edital/
        └── sistema/
```

## Banco de dados

Principais entidades:

### `usuarios`

| Coluna | Tipo | Regra |
|---|---|---|
| `id` | Integer | Primary key |
| `google_sub` | String | Único e indexado |
| `email` | String | Único e indexado |
| `nome` | String | Obrigatório |
| `foto_url` | String | Opcional |
| `criado_em` | DateTime com timezone | Preenchido pelo banco |
| `atualizado_em` | DateTime com timezone | Atualizado pelo banco |

### `edicoes`

Representa uma edição do vestibular e é usada pelas tabelas de ranking e edital.

### `candidatos_ranking`

Armazena os dados processados e a posição estimada dos candidatos.

### `edital_chunks`

Armazena texto e vetores para busca semântica. Os chunks devem distinguir a origem:

- `edital`: conteúdo extraído do edital oficial;
- `sistema`: conteúdo de orientações da plataforma.

O modelo SQLAlchemy apenas registra entidades conhecidas pela aplicação. A criação inicial das tabelas fora do modelo, incluindo índices e extensões PostgreSQL, deve ser feita por migrações ou scripts de banco.

## Documentação interativa

Com o servidor ativo:

- Swagger UI: `http://localhost:8000/docs`
- OpenAPI JSON: `http://localhost:8000/openapi.json`
- ReDoc: `http://localhost:8000/redoc`

## Tratamento de erros

| Status | Significado |
|---|---|
| `200` | Operação concluída |
| `401` | Token Google/JWT inválido, expirado ou usuário inexistente |
| `404` | Edição ou recurso não encontrado |
| `422` | Payload ou parâmetros inválidos |
| `503` | Banco PostgreSQL indisponível |
