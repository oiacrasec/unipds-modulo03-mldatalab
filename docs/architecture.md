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
- **Repositories** encapsulam as consultas SQLAlchemy. Só consultam, adicionam e fazem
  `flush`; nunca confirmam a transação.
- **Transações:** `get_db` abre uma sessão por requisição (`DbSession`). **O service é o
  único que chama `commit()`**. Ao fim da requisição, o que não foi confirmado é descartado
  (rollback) e a conexão volta ao pool. O router nunca toca na transação.

### Estrutura atual

```text
apps/backend/
├── alembic.ini, migrations/     # Alembic (env.py lê a URL das Settings)
└── app/
    ├── main.py                  # aplicação FastAPI, handlers de erro e routers (/api/v1)
    ├── core/
    │   ├── config.py            # Settings (pydantic-settings) + get_settings()
    │   ├── exceptions.py        # NotFoundError → 404 {"detail": ...}
    │   ├── filtering.py         # BaseFilter (fastapi-filter): escape, ordenação restrita
    │   ├── pagination.py        # Page[T] (fastapi-pagination), limit 1..100
    │   └── redis.py             # cliente Redis compartilhado
    ├── database/
    │   ├── base.py              # Base, naming convention, mixins, JobStatus, enum_check
    │   ├── engine.py            # engine SQLAlchemy (pool de conexões)
    │   ├── models.py            # registra todos os models (Alembic e testes)
    │   └── session.py           # SessionLocal, get_db, DbSession
    └── modules/
        ├── health/              # GET /health
        ├── persons/             # models, schemas, repository, service, router
        ├── datasets/ training/ analysis/ recommendations/ feedback/   # models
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
Todas as imagens são construídas a partir de `infra/`, sempre com a raiz como contexto (um
único `.dockerignore`, em lista de permissão):

| Dockerfile | Imagem | Conteúdo |
|---|---|---|
| `infra/backend/Dockerfile` | `ml-data-lab-backend:local` | Multi-stage com uv, dependências `base + prod`, usuário não-root, sem `.env`. Pacotes do sistema atualizados e `pip` do sistema removido (a aplicação usa `/opt/venv`) |
| `infra/frontend/Dockerfile` + `nginx.conf` | `ml-data-lab-frontend:local` | Build Angular em `node:24.22.3` servido por `nginx:1.30.8-alpine3.24`, com `apk upgrade` |
| `infra/postgres/Dockerfile` | `ml-data-lab-postgres:local` | `pgvector/pgvector:0.8.7-pg17-trixie` + `apt-get upgrade` |
| `infra/redis/Dockerfile` | `ml-data-lab-redis:local` | `redis:8.2.11-bookworm` + `apt-get upgrade` |

As imagens de terceiros só recebem as correções de segurança publicadas depois delas. O teste
`tests/security/test_image_audit.py` (Trivy) garante que nenhuma imagem tenha CVE crítico ou
alto com correção disponível. Exceção documentada: o `gosu` da imagem do PostgreSQL. Como as
atualizações de pacotes entram no build, rebuilds em datas diferentes podem gerar imagens
diferentes; use `docker compose build --pull` para pegar as correções mais recentes.

- Serviço `migrate` (mesma imagem do backend): executa `alembic upgrade head` uma vez e
  termina. O `backend` depende dele com `service_completed_successfully`.

## Modelo de dados

Banco único `ml_data_lab` (PostgreSQL 17) com as extensões `vector` (pgvector, usada a partir
da Fase 03) e `pg_trgm` (busca por trecho do nome). Todo o schema é criado pelo Alembic.

```mermaid
erDiagram
  datasets ||--o{ persons : contém
  datasets ||--o{ training_jobs : treina
  datasets ||--o{ analysis_jobs : analisa
  training_jobs ||--o{ trained_models : produz
  trained_models ||--o{ training_metrics : avalia
  trained_models ||--o{ analysis_jobs : usado_em
  analysis_jobs ||--o{ recommendations : gera
  persons ||--o{ recommendations : person_a
  persons ||--o{ recommendations : person_b
  recommendations ||--o{ feedbacks : revisada_por

  datasets { uuid id PK; varchar name; varchar source; varchar version; int record_count; int known_link_count }
  persons { uuid id PK; uuid dataset_id FK; varchar source_record_id; varchar source_entity_id; varchar given_name; varchar surname; varchar date_of_birth; varchar postcode; varchar soc_sec_id }
  training_jobs { uuid id PK; uuid dataset_id FK; varchar status; smallint progress; jsonb parameters; varchar celery_task_id; text error_message }
  trained_models { uuid id PK; uuid training_job_id FK; varchar model_type; varchar artifact_path; jsonb feature_names; float threshold; bool is_active }
  training_metrics { uuid id PK; uuid trained_model_id FK; varchar split; float precision; float recall; float f1; float pr_auc; int tp; int fp; int tn; int fn }
  analysis_jobs { uuid id PK; uuid trained_model_id FK; uuid dataset_id FK; varchar status; smallint progress; int candidate_pairs_count; int recommendations_count }
  recommendations { uuid id PK; uuid analysis_job_id FK; uuid person_a_id FK; uuid person_b_id FK; float score; jsonb features; varchar review_status }
  feedbacks { uuid id PK; uuid recommendation_id FK; varchar decision; text comment; varchar reviewer }
```

`persons` também guarda `street_number`, `address_1`, `address_2`, `suburb` e `state`. Todas
as tabelas têm `created_at`; jobs, modelos e recomendações têm também `updated_at`.

### Regras garantidas pelo banco

| Regra | Constraint |
|---|---|
| Reimportar não duplica cadastros; o mesmo `rec_id` pode existir em outro dataset | `UNIQUE(dataset_id, source_record_id)` |
| Ground truth: mesmo `source_entity_id` **no mesmo dataset** é a mesma pessoa | índice `(dataset_id, source_entity_id)` |
| Nada é excluído em cascata; nenhum cadastro é alterado pelas análises | todas as FKs `ON DELETE RESTRICT` |
| Status dos jobs: `pending`, `running`, `completed`, `failed`; progresso de 0 a 100 | `CHECK` |
| Um treinamento gera um modelo por tipo (baseline e MLP) | `UNIQUE(training_job_id, model_type)` |
| No máximo um modelo ativo | índice único parcial `WHERE is_active` |
| Métricas uma vez por split (`validation` ou `test`), valores de 0 a 1 | `UNIQUE` + `CHECK` |
| Par canônico e único por análise: retries não duplicam recomendações | `CHECK(person_a_id < person_b_id)` + `UNIQUE(analysis_job_id, person_a_id, person_b_id)` |
| Score de 0 a 1; revisão `pending`, `confirmed` ou `dismissed` | `CHECK` |
| Histórico de revisão: vários feedbacks por recomendação | índice `(recommendation_id, created_at)` |

Os status são `VARCHAR` + `CHECK` (com `StrEnum` no Python) em vez de `ENUM` nativo, o que
facilita evoluir valores por migração. Os nomes de constraints seguem uma naming convention
fixa (`uq_`, `ck_`, `fk_`, `ix_`). As colunas de FK são indexadas.

### Índices e planos (`EXPLAIN ANALYZE`)

Medidos com 100 mil cadastros (20 vezes o FEBRL 2) em `tests/test_persons_performance.py`,
que também verifica os planos automaticamente:

| Consulta (`GET /api/v1/persons`) | Plano | Tempo |
|---|---|---|
| Página padrão (`order_by=surname,given_name`) | `Index Scan using ix_persons_surname_given_name_id` | 0,06 ms |
| `order_by=-surname,-given_name` | `Index Scan Backward` no mesmo índice, sem `Sort` | verificado por teste |
| `order_by=given_name,surname` | `Index Scan using ix_persons_given_name_surname_id`, sem `Sort` | verificado por teste |
| Busca `q` (contagem e página) | `BitmapOr` de `ix_persons_given_name_trgm` e `ix_persons_surname_trgm` | de 3 a 6 ms |
| Contagem sem filtro (`count(*)`) | `Seq Scan` (esperado para contar a tabela inteira) | de 9 a 21 ms |

A listagem executa sempre **duas** consultas (contagem e página), sem N+1, o que é verificado
por teste.

### Filtros e paginação

Detalhes e justificativas no [ADR 0003](adr/0003-filtros-e-paginacao.md):

- **fastapi-pagination:** `Page[T]` (`app/core/pagination.py`) = `{items, total, limit,
  offset}`, com `limit` de 1 a 100 (padrão 20). Usa `paginate(..., subquery_count=False)`, que
  conta com `SELECT count(*) FROM persons WHERE ...`, sem subquery.
- **fastapi-filter** com `BaseFilter` (`app/core/filtering.py`): a busca escapa `%`, `_` e
  `\`; o `order_by` só aceita as combinações de `ordering_presets`, cada uma com índice e com
  todos os campos na mesma direção; e o `id` entra sempre como desempate. Fora disso, a
  resposta é 422.
- Cada listagem declara um `Filter` (ex.: `PersonFilter` em `persons/schemas.py`) e o
  repository faz `paginate(session, filters.sort(filters.filter(select(Model))))`.
