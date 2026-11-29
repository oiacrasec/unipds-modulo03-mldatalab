# ML Data Lab

Laboratório acadêmico e extensível para experimentar o ciclo completo de Machine Learning:
preparação de dataset, treinamento, avaliação, inferência e apresentação de recomendações
em uma interface web.

O primeiro experimento (**EXP-001 — Entity Resolution**) identifica cadastros de pessoas
potencialmente duplicados a partir dos datasets sintéticos FEBRL. O sistema apenas
**recomenda** possíveis duplicidades para revisão humana: nunca unifica nem exclui cadastros.

> **Laboratório local.** O MVP não tem autenticação. As portas são publicadas apenas em
> `127.0.0.1` e o ambiente não deve ser exposto publicamente.

## Objetivos

- Desenvolvimento Full Stack em monorepo (Angular + FastAPI + biblioteca de ML).
- APIs REST, persistência relacional e processamento assíncrono (Celery).
- Engenharia de features, aprendizado supervisionado e avaliação de modelos.
- Fundamentos de MLOps: reprodutibilidade, versionamento de modelos e métricas.

## Stack

| Camada | Tecnologias |
|---|---|
| Frontend | Angular 22.3, Angular Material, TypeScript 6.0, Signals, Vitest, ESLint, Prettier |
| Backend | Python 3.13, FastAPI, SQLAlchemy 2.1, Pydantic 2, pydantic-settings, Psycopg 3 |
| Machine Learning | TensorFlow 2.21 / Keras 3, scikit-learn, pandas 2.3, NumPy 2, RapidFuzz, recordlinkage |
| Infraestrutura | PostgreSQL 17, Redis 8, Docker Compose, Nginx |
| Qualidade | Ruff, Pyright, Pytest |
| Ferramentas | uv (workspace + Python), npm, nvm |

As versões e suas justificativas estão no [ADR 0002](docs/adr/0002-matriz-de-versoes.md).

## Arquitetura

Monorepo com monólito modular em camadas (Router → Service → Repository → SQLAlchemy →
PostgreSQL) e uma biblioteca de ML independente do backend. Detalhes em
[docs/architecture.md](docs/architecture.md).

```text
apps/
├── backend/               # API FastAPI (uv workspace member)
└── frontend/              # Angular
packages/
└── machine-learning/      # biblioteca ml_data_lab (uv workspace member)
docs/                      # arquitetura, roadmap, progresso e ADRs
infra/                     # Dockerfiles (backend, frontend + nginx.conf, postgres, redis)
tests/security/            # auditoria de CVEs em dependências e imagens
compose.yaml               # ambiente completo em containers
pyproject.toml, uv.lock    # raiz do uv workspace + configuração compartilhada
```

## Pré-requisitos

| Ferramenta | Versão | Observação |
|---|---|---|
| [uv](https://docs.astral.sh/uv/) | 0.13.x | Também instala o Python 3.13 (`uv python install 3.13`) |
| Node.js | 24.22.3 LTS | Recomendado via nvm (`nvm install 24.22.3 && nvm use 24.22.3`) |
| Docker + Docker Compose | Docker 29 / Compose v5 | Necessário para Redis e para o modo containers |
| PostgreSQL 17 + pgvector | opcional | Só para usar um PostgreSQL local em vez do container; no Windows, o pgvector é compilado com `nmake /F Makefile.win` (ver [pgvector](https://github.com/pgvector/pgvector#windows)) |
| GNU Make | opcional | Atalhos do `Makefile`; os comandos equivalentes estão abaixo |

## Opção 1 — Apenas executar o sistema (Docker)

```bash
docker compose up -d --build
```

| Serviço | URL |
|---|---|
| Frontend | http://localhost:8080 |
| API / Swagger | http://localhost:8000/docs |
| Healthcheck | http://localhost:8000/health |

O Compose não precisa de `.env`: usa credenciais de laboratório fixas e imagens de produção.
Para trocar as portas publicadas, defina variáveis no shell (`BACKEND_PORT`,
`FRONTEND_PORT`, `POSTGRES_PORT`, `REDIS_PORT`) antes do `docker compose up`.

```bash
docker compose ps        # status e healthchecks
docker compose logs -f   # logs
docker compose down      # para os containers (mantém os volumes)
docker compose down -v   # remove também os dados (PostgreSQL e Redis)
```

## Opção 2 — Desenvolvimento local (PyCharm)

### 1. Instalar dependências

```bash
uv sync --all-packages          # .venv na raiz: base + dev de todos os membros
cd apps/frontend && npm ci
```

### 2. Configurar o backend

```bash
cp apps/backend/.env.example apps/backend/.env
```

O `.env.example` aponta para o PostgreSQL e o Redis do Docker. Para usar um PostgreSQL
local, ajuste o `.env` (por exemplo, `POSTGRES_HOST=localhost`, `POSTGRES_PORT=5432`,
`POSTGRES_USER=postgres`, `POSTGRES_PASSWORD=postgres`) e crie o banco `ml_data_lab`.

### 3. Subir a infraestrutura

```bash
docker compose up -d redis              # com PostgreSQL local
docker compose up -d postgres redis     # usando o PostgreSQL do container (porta 5433)
```

### 4. Executar

Configurações de IDE não são versionadas. Em qualquer IDE, use o interpretador `.venv` da
raiz e crie as execuções a partir destes comandos:

```bash
cd apps/backend && uv run uvicorn app.main:app --reload --port 8000
cd apps/frontend && npm start
```

Acesse http://localhost:4200. O `ng serve` encaminha `/api` e `/health` para
`localhost:8000`, então não é necessário configurar CORS.

## Testes e qualidade

| Verificação | Comando (na raiz) | Make |
|---|---|---|
| Testes Python (exigem o PostgreSQL do `apps/backend/.env`; criam e migram `<POSTGRES_DB>_test`) | `uv run pytest` | `make test-python` |
| Lint e formato Python | `uv run ruff check .` e `uv run ruff format --check .` | `make lint` |
| Tipos Python | `uv run pyright` | `make typecheck` |
| Testes frontend | `cd apps/frontend && npm test -- --watch=false` | `make test-frontend` |
| Lint e formato frontend | `cd apps/frontend && npm run lint && npm run format:check` | `make lint` |
| Build frontend | `cd apps/frontend && npm run build` | `make build-frontend` |
| Auditoria de dependências (vulnerabilidades conhecidas, CVE/GHSA) | `uv run pip-audit --skip-editable` e `cd apps/frontend && npm audit` | `make audit` |

O `uv run pytest` também executa os testes de segurança de `tests/security/`, que precisam de
acesso à internet:

- `test_dependency_audit.py` falha se houver vulnerabilidade conhecida em qualquer dependência
  Python ou do frontend;
- `test_image_audit.py` varre as imagens do Compose com o **Trivy** (em container, sem conta)
  e falha com CVE crítico ou alto que já tenha correção. Requer Docker em execução e as
  imagens construídas (`docker compose build`); a primeira execução baixa a base de
  vulnerabilidades.
| Tudo | — | `make check` |

## Gerenciamento de dependências

| Perfil | Python (uv) | Frontend (npm) |
|---|---|---|
| Base | `[project.dependencies]` de cada membro | `dependencies` |
| Desenvolvimento | grupo `dev` (raiz e membros), instalado por padrão | `devDependencies` |
| Produção | `uv sync --no-dev --group prod` (usado no Docker) | build de produção servido pelo Nginx |

```bash
uv add --package ml-data-lab-backend <pacote>                 # dependência base do backend
uv add --package ml-data-lab-backend --group dev <pacote>     # só desenvolvimento
uv add --package ml-data-lab <pacote>                         # biblioteca de ML
cd apps/frontend && npm install <pacote>                      # frontend
```

## Migrações

Todo o schema é versionado pelo Alembic, em `apps/backend/migrations`. Nunca use
`create_all`.

```bash
cd apps/backend
uv run alembic upgrade head                                  # aplica no banco do .env
uv run alembic revision --autogenerate -m "descrição curta"  # nova migração a partir dos models
uv run alembic check                                         # falha se os models divergirem do banco
uv run alembic downgrade -1                                  # desfaz a última migração
```

Revise toda migração gerada antes de aplicar: o autogenerate não detecta tudo, como
extensões e dados. No Docker, o serviço `migrate` roda `alembic upgrade head` antes de o
backend subir:

```bash
docker compose up -d --build            # migrate → backend
docker compose run --rm migrate         # reaplica manualmente (idempotente)
```

O banco precisa ter a extensão **pgvector** disponível. A imagem do Compose já tem; para um
PostgreSQL local, veja os pré-requisitos.

## Solução de problemas

- **Porta 5432 ocupada:** o PostgreSQL do Compose usa a porta 5433 justamente para
  conviver com um PostgreSQL local.
- **Conexão lenta com `localhost` no Windows:** o Windows tenta o IPv6 (`::1`) primeiro, e
  o Docker publica as portas só em IPv4. Para serviços em container, use `127.0.0.1`.
- **Aviso do uv sobre hardlinks:** acontece quando o cache do uv e o projeto estão em
  discos diferentes. Defina `UV_LINK_MODE=copy` para silenciar.

## Documentação

- [AGENTS.md](AGENTS.md) — contexto e regras para agentes de IA (padrão [agents.md](https://agents.md))
- [Arquitetura](docs/architecture.md)
- [Roadmap](docs/roadmap.md)
- [Progresso](docs/progress.md)
- [Decisões arquiteturais (ADRs)](docs/adr/)
