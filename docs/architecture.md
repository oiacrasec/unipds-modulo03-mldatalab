# Arquitetura — ML Data Lab

> Documento vivo: cada fase atualiza as seções que implementa. O que ainda não existe
> está marcado como **planejado**.

## Visão geral

Monorepo com um **monólito modular** em Python, uma **biblioteca de Machine Learning**
independente e um **frontend Angular**, todos executáveis localmente ou via Docker Compose.

```mermaid
flowchart TB
  B["Navegador"] --> A["Angular<br/>ng serve :4200 · Nginx :8080"]
  A -- "/api, /health (proxy, mesma origem)" --> API["FastAPI :8000<br/>Router → Service → Repository"]
  API --> PG[("PostgreSQL + pgvector<br/>fonte de verdade, inclusive status dos jobs")]
  API --> R[("Redis<br/>broker do Celery")]
  R -.-> W["Celery worker (Fase 05)"]
  W -. "via services: lê cadastros e vetores,<br/>grava vetores e recomendações" .-> PG
  W -.-> ML["ml_data_lab<br/>TensorFlow/Keras · scikit-learn · recordlinkage"]
  ML -.-> ART[["artifacts/<br/>modelos .keras · métricas"]]
```

Linhas tracejadas: planejado. A biblioteca `ml_data_lab` não acessa o banco: o worker lê e
grava no PostgreSQL (relacional e vetorial) pelos services do backend e entrega os dados à
biblioteca.

## Componentes

| Componente | Local | Responsabilidade |
|---|---|---|
| Frontend | `apps/frontend` | Interface administrativa em Angular 22 + Material (standalone, Signals, zoneless) |
| Backend | `apps/backend` | API REST FastAPI, regras de negócio, persistência e orquestração dos jobs |
| Biblioteca de ML | `packages/machine-learning` | Pipeline de Entity Resolution; não depende de FastAPI, Celery ou Angular |
| PostgreSQL 17 + pgvector | container `postgres` ou instalação local | Banco único `ml_data_lab`, relacional e vetorial |
| Redis 8 | container `redis` | Broker de mensagens do Celery |
| Worker / Flower | planejado (Fase 05) | Execução assíncrona e monitoramento das tarefas |
| Jupyter | planejado (Fase 03, perfil opcional) | Análise exploratória |

## Backend

### Camadas

```text
Router (HTTP, contratos Pydantic) → Service (regras e orquestração)
  → Repository (consultas) → SQLAlchemy → PostgreSQL
```

- **Routers** não contêm regras de negócio: recebem a requisição, resolvem dependências
  (`Depends`) e delegam ao service.
- **Services** concentram regras e orquestração; são reutilizáveis pelas tarefas Celery.
- **Repositories** (a partir da Fase 02) encapsulam as consultas SQLAlchemy.
- **Transações** (a partir da Fase 02): a sessão é aberta por requisição e o commit é
  responsabilidade do service. Detalhes serão documentados na Fase 02.

### Estrutura atual

```text
apps/backend/app/
├── main.py                 # cria a aplicação FastAPI e registra os routers
├── core/
│   ├── config.py           # Settings (pydantic-settings) + get_settings()
│   └── redis.py            # cliente Redis compartilhado
├── database/
│   └── engine.py           # engine SQLAlchemy (pool de conexões)
└── modules/
    └── health/             # GET /health
        ├── router.py
        ├── schemas.py
        └── service.py
```

Cada módulo de negócio segue `router.py`, `schemas.py`, `models.py`, `repository.py` e
`service.py`, criando apenas os arquivos que tiverem conteúdo real. Os endpoints de negócio
usarão o prefixo `/api/v1`. O `/health` fica fora do prefixo por ser operacional.

### Healthcheck

`GET /health` executa `SELECT 1` no PostgreSQL e `PING` no Redis, com timeout de 3 s:

- **200** e `status: "ok"` quando todas as dependências respondem;
- **503** e `status: "degraded"` quando alguma falha. O corpo informa qual dependência
  falhou e o tipo do erro. A mensagem completa vai apenas para o log.

O mesmo endpoint é o healthcheck do container `backend` no Compose.

## Frontend

```text
apps/frontend/src/app/
├── app.ts, app.config.ts, app.routes.ts
├── core/health/            # HealthApi (HttpClient) e contrato HealthResponse
├── layout/shell/           # barra superior + <router-outlet>
└── features/system-status/ # tela inicial: status do backend e dependências
```

- O frontend chama sempre caminhos relativos (`/health`, `/api/...`). Em desenvolvimento,
  o `proxy.conf.json` do `ng serve` encaminha para `localhost:8000`. No Docker, o Nginx
  encaminha para `backend:8000`.
- Estado de tela com **Signals**. A resposta 503 do `/health` é tratada como relatório
  válido (degradado), não como erro de rede.

## Configuração e ambientes

Há **um único arquivo de variáveis**, o do backend:

| Arquivo | Versionado | Conteúdo |
|---|---|---|
| `apps/backend/.env.example` | sim | Aponta para o PostgreSQL e o Redis do Docker (`127.0.0.1:5433` e `127.0.0.1:6379`) |
| `apps/backend/.env` | não | Cópia local ajustada pelo desenvolvedor (ex.: PostgreSQL local em `localhost:5432`) |

- `Settings` lê variáveis de ambiente e o `apps/backend/.env`. As variáveis de ambiente têm
  precedência.
- O `compose.yaml` não depende de `.env`: usa credenciais de laboratório fixas e injeta as
  variáveis do backend no container (`APP_ENV=production`, hosts `postgres` e `redis`).
  As portas publicadas podem ser trocadas por variáveis do shell (`POSTGRES_PORT`,
  `REDIS_PORT`, `BACKEND_PORT`, `FRONTEND_PORT`).

```mermaid
flowchart LR
  subgraph DEV["Desenvolvimento · PyCharm"]
    NG["ng serve :4200"] -- proxy --> UV["uvicorn --reload :8000"]
    UV --> PGL[("PostgreSQL local :5432<br/>ou Docker :5433")]
    UV --> RD[("Redis Docker :6379")]
  end
  subgraph DOCKER["Docker Compose · imagens de produção"]
    NX["Nginx :8080"] -- proxy --> BE["backend :8000"]
    BE --> PGD[("postgres")]
    BE --> RDD[("redis")]
  end
```

## Infraestrutura (Docker Compose)

- Rede dedicada `ml-data-lab`, volumes nomeados `postgres-data` e `redis-data`.
- Healthchecks em todos os serviços; `depends_on: service_healthy` ordena a inicialização.
- Portas publicadas apenas em `127.0.0.1`: o MVP não tem autenticação.
- Imagem do backend: multi-stage com uv, dependências `base + prod`, usuário não-root e
  sem `.env` (o `.dockerignore` da raiz usa lista de permissão).
- Imagem do frontend: build Angular em `node:24.22.3` servido por `nginx:1.30.8`.

## Modelo de dados

**Planejado (Fase 02).** As entidades previstas são `persons`, `datasets`, `training_jobs`,
`trained_models`, `training_metrics`, `analysis_jobs`, `recommendations` e `feedbacks`.
O modelo relacional será apresentado para validação antes da implementação, e todas as
alterações estruturais serão feitas via Alembic.
