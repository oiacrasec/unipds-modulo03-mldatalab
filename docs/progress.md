# Progresso — ML Data Lab

## Fase atual

**Fase 01 — Fundação do projeto:** implementada e validada, **aguardando a revisão do
usuário antes do commit**. A Fase 02 só começa com autorização explícita.

## Atividades concluídas (Fase 01)

- Diagnóstico do repositório: sem commits, remoto vazio, apenas `.idea/`.
- Matriz de versões definida e validada ([ADR 0002](adr/0002-matriz-de-versoes.md)).
- Ambiente: Node atualizado para 24.22.3 via nvm, uv 0.13.10 instalado via winget,
  CPython 3.13.18 instalado pelo uv.
- uv Workspace (`apps/backend`, `packages/machine-learning`) com lock e `.venv` únicos e
  configuração compartilhada na raiz.
- Backend FastAPI: `Settings` (pydantic-settings), engine SQLAlchemy, cliente Redis e
  `GET /health` (Router → Service), com 200 quando tudo responde e 503 em degradação.
- Biblioteca de ML: pacote `ml_data_lab` com dependências declaradas e teste de
  compatibilidade (FEBRL 1 + ida e volta de um modelo `.keras`).
- Frontend Angular 22: Material, angular-eslint, Prettier, layout `Shell` e tela
  `SystemStatus` consumindo o `/health` via `HealthApi` e Signals.
- Docker: Dockerfiles multi-stage (backend com uv e grupo `prod`, usuário não-root;
  frontend com build Angular e Nginx), `compose.yaml` com healthchecks, volumes, rede
  dedicada e portas em `127.0.0.1`, e um único `.dockerignore` (lista de permissão).
- Configuração única: `.gitignore`, `.dockerignore`, `.editorconfig` e `.gitattributes` na
  raiz; variáveis em `apps/backend/.env` (`.env.example` versionado).
- Run configurations do PyCharm criadas localmente em `.run/` (não versionadas: configurações de IDE ficam fora do Git).
- Documentação: README, AGENTS.md (instruções para agentes de IA, padrão agents.md), arquitetura, roadmap, progresso e ADRs 0001 e 0002.

## Validações realizadas (2026-11-29)

| Verificação | Comando | Resultado |
|---|---|---|
| Lock e instalação | `uv lock` e `uv sync --all-packages` | 81 pacotes resolvidos; Python 3.13.18 |
| Lint Python | `uv run ruff check .` e `uv run ruff format --check .` | OK (21 arquivos) |
| Tipos Python | `uv run pyright` | 0 erros |
| Testes Python | `uv run pytest` | 8 passaram (6 backend, 2 ML) |
| Testes Python a partir de `apps/backend` | `uv run pytest` | 6 passaram |
| Lint frontend | `npm run lint` | OK |
| Formato frontend | `npm run format:check` | OK |
| Testes frontend | `ng test --watch=false` | 7 passaram (3 arquivos) |
| Build frontend | `npm run build` | OK (393 kB inicial, cerca de 94 kB transferidos) |
| Compose | `docker compose up -d --build` | 4 serviços *healthy* |
| Healthcheck no Docker | `curl :8000/health` e `curl :8080/health` (via Nginx) | 200, `environment: production` |
| Swagger | `curl :8000/docs` | 200 |
| SPA fallback | `curl :8080/qualquer-rota` | 200 |
| Degradação | `docker compose stop redis` + `/health` | 503 com `redis: unavailable`; volta a 200 ao religar |
| Imagem do backend | `id`, `ls /app` | usuário `app` (não-root), sem `.env`, uvloop presente |
| Dev local: backend | uvicorn local + PostgreSQL local 17.5 + Redis do Compose | `/health` 200, `environment: development` |
| Dev local: proxy | `curl localhost:4200/health` (ng serve) | 200 |
| `.env.example` | conexão em `127.0.0.1:5433` (`ml_data_lab`) | OK |
| pgvector no Docker | `pg_available_extensions` | `vector` 0.8.7 disponível |
| pgvector local | compilado (MSVC 2017) e instalado; `CREATE EXTENSION` + `<->` em transação com rollback | distância 1.0; nada persistido |

O consumo do `/health` pelo Angular foi verificado pelos testes de componente e pelas
requisições através dos proxies (ng serve e Nginx). O usuário confirmou backend e frontend
rodando no PyCharm, com a `.venv` criada pela IDE (Python 3.13.18; `pytest` com 8 testes
aprovados nesse ambiente).

## Problemas encontrados e resolvidos

- **Node 24.14.1 abaixo do mínimo** do Angular CLI 22.3 (`^24.15.0`): atualizado para 24.22.3.
- **pyenv indisponível:** o Python passou a ser gerenciado pelo uv (decisão do usuário).
- **`recordlinkage` exige `pandas<3`:** pandas fixado em 2.3.3 (ADR 0002).
- **Avisos do npm (`msvs_version`, `python`):** chaves obsoletas do antigo `windows-build-tools` no `.npmrc` global do usuário; removidas com `npm config delete`.
- **Starlette 1.x descontinuou `httpx` no TestClient:** trocado por `httpx2`.
- **Porta 5432 ocupada pelo PostgreSQL local:** o Postgres do Compose foi publicado na 5433.
- **`localhost` no Windows resolve primeiro para IPv6:** conexões com containers levavam
  cerca de 3 s ou travavam; o `.env.example` usa `127.0.0.1`.
- **Prettier sem `.gitignore` local:** passou a usar `--ignore-path ../../.gitignore`.

## Limitações e riscos conhecidos

- Keras 3.15 emite um `DeprecationWarning` interno com NumPy 2.5 (`__array__ copy`), sem
  impacto nos resultados.
- As fontes Roboto e Material Symbols vêm do Google Fonts. Sem internet, a interface
  funciona com fontes de fallback e os ícones não aparecem.
- O container do Nginx roda com o processo mestre como root (padrão da imagem oficial).
- O FEBRL 1 tem apenas 500 pares duplicados (cerca de 75 positivos por conjunto de
  validação e teste após a separação por identidade), o que limita conclusões sobre a MLP.
  O FEBRL 2 está previsto como evolução.
- A `.venv` é criada pela IDE de cada desenvolvedor (ou por `uv sync --all-packages`), na
  raiz do projeto.

## Decisões tomadas

- Python 3.13, a versão mais nova compatível com o TensorFlow 2.21, gerenciado pelo uv.
- Node 24 LTS via nvm; Angular 22.3 com Vitest, angular-eslint e Prettier.
- Perfis de dependências base, `dev` e `prod`; o Docker usa `prod`.
- Desenvolvimento no PyCharm (backend e frontend locais); Docker pronto para quem só quer
  executar o sistema.
- Um único arquivo de variáveis (`apps/backend/.env`), e Compose sem `.env`.
- Banco vetorial com pgvector no mesmo PostgreSQL (`pgvector/pgvector:0.8.7-pg17-trixie`), retirado da lista de fora de escopo. A extensão é criada por migração na Fase 02.
- Cada configuração em um único lugar (pyproject da raiz para o compartilhado; ignores e
  editorconfig só na raiz).
- Instruções para agentes em `AGENTS.md` (padrão aberto, lido por vários agentes), sem `CLAUDE.md`.
- Conventional Commits; commit somente após a revisão do usuário; push somente com
  autorização.

## Próxima ação recomendada

1. O usuário revisa os arquivos da Fase 01 e aprova as mensagens de commit propostas.
2. Após a autorização, iniciar a **Fase 02 — Banco de dados**: propor o modelo relacional
   (`persons`, `datasets`, `training_jobs`, `trained_models`, `training_metrics`,
   `analysis_jobs`, `recommendations`, `feedbacks`) para validação **antes** de implementar
   SQLAlchemy, sessões e transações, Alembic, repositories e os endpoints de pessoas.
