# Progresso — ML Data Lab

## Fase atual

**Fase 02 — Banco de dados:** implementada e validada, **aguardando a revisão do usuário
antes do commit**. A Fase 03 só começa com autorização explícita.

## Fase 01 — Fundação do projeto (concluída)

Commitada (`1acbd55`..`f62974b`) e enviada para `origin/main`. Monorepo com uv Workspace,
FastAPI com `/health`, Angular 22 com a tela de status, Docker Compose com healthchecks,
pgvector no PostgreSQL do Docker e no local, e documentação inicial. Validações registradas
no histórico do Git deste arquivo.

## Fase 02 — Atividades concluídas

- Modelo relacional aprovado item a item. As decisões estão abaixo e o diagrama ER, com as
  regras, está em [architecture.md](architecture.md#modelo-de-dados).
- SQLAlchemy 2: `Base` com naming convention, mixins (UUID, `created_at`, `updated_at`),
  `JobStatus` e `enum_check` (`VARCHAR` + `CHECK`). Models em `datasets`, `persons`,
  `training`, `analysis`, `recommendations` e `feedback`.
- Sessão por requisição (`get_db`/`DbSession`); o commit é responsabilidade do service.
- Alembic em `apps/backend/migrations`: migração `0001` com as 8 tabelas e as extensões
  `vector` e `pg_trgm`.
- Filtros e paginação com **fastapi-filter** (subclasse `BaseFilter`) e
  **fastapi-pagination** ([ADR 0003](adr/0003-filtros-e-paginacao.md)).
- Módulo `persons`: `PersonFilter` (`q`, `dataset_id`, `order_by` restrito a
  `surname,given_name` ou `given_name,surname`, com `-` para decrescente), repository com
  `paginate(..., subquery_count=False)`, service (`NotFoundError`) e router
  (`GET /api/v1/persons` e `GET /api/v1/persons/{id}`).
- Migração `0002`: índice `ix_persons_given_name_surname_id` para a segunda ordenação.
- Erros: `NotFoundError` vira 404 `{"detail": ...}`; validações viram 422 (padrão FastAPI).
- Docker: serviço `migrate` de execução única, do qual o `backend` depende; variáveis
  compartilhadas por âncora YAML.
- Testes contra PostgreSQL real (`ml_data_lab_test`, recriado e migrado a cada execução,
  com rollback por teste): constraints, API, contagem de queries e performance.
- Regras novas no `AGENTS.md`: performance e segurança obrigatórias, e família OWASP.

## Validações realizadas (2026-11-29)

| Verificação | Comando | Resultado |
|---|---|---|
| Migração (local, PostgreSQL 17.5) | `alembic upgrade head` → `downgrade base` → `upgrade head` | OK nos dois sentidos |
| Models × banco | `alembic check` | "No new upgrade operations detected" |
| Lint e formato | `uv run ruff check .` e `uv run ruff format --check .` | OK (52 arquivos) |
| Tipos | `uv run pyright` | 0 erros |
| Testes Python | `uv run pytest` | 41 passaram (33 backend, 2 ML, 6 segurança) |
| CVEs nas imagens | `test_image_audit.py` (Trivy 0.76.2) | Antes: 4 imagens reprovadas, com dezenas de CVEs altos e 1 crítico. Depois do endurecimento: 4 aprovadas |
| Constraints | `test_database_constraints.py` | 12 testes: FK, `RESTRICT`, `UNIQUE`, `CHECK` e índice único parcial |
| API de pessoas | `test_persons_api.py` | 11 testes: paginação, busca com curingas escapados, filtro, ordenação ascendente e descendente, contagem sem subquery, 404 e 422 (incluindo `order_by=metadata`, coluna sem índice e direções mistas) |
| N+1 | listagem de 30 itens | 2 SELECTs (contagem + página) |
| Performance (100 mil cadastros) | `test_persons_performance.py` + `EXPLAIN (ANALYZE, BUFFERS)` | As três ordenações usam índice, sem `Sort`. Busca: `BitmapOr` nos índices de trigrama. Respostas HTTP abaixo de 0,5 s |
| Contagem com e sem subquery | `EXPLAIN ANALYZE`, 100 mil cadastros | Planos idênticos (o PostgreSQL achata a subquery): cerca de 6 ms na busca e 21 ms sem filtro. Mantida a contagem direta |
| Auditoria Python | `uv run pip-audit --skip-editable` (pip-audit 2.10.1) | Nenhuma vulnerabilidade conhecida (`ml-data-lab` pulado: pacote local editável) |
| Teste de segurança | `uv run pytest tests` (`test_dependency_audit.py`) | 2 testes passaram (Python e frontend sem vulnerabilidades conhecidas) |
| Detecção comprovada | `pip-audit` contra `requests==2.19.0` (fora do projeto) | Detectou CVE-2018-18074, CVE-2023-32681, CVE-2024-35195, CVE-2024-47081 e CVE-2026-25645, com GHSA e versão corrigida |
| Auditoria frontend | `npm audit` | 7 moderadas (`minimatch` < 11.0.1, GHSA-g3hv-75wg-m249, via `typescript-eslint` 8.72.2) → 0 após atualizar para 8.74.0; lint, testes e build ok |
| Docker | `docker compose up -d --build` (backend em `:8001`) | `migrate` (0001 e 0002) Exited (0) â†’ `backend` healthy; 8 tabelas + `vector` 0.8.7 + `pg_trgm` 1.6; `order_by=metadata` â†’ 422 |
| Idempotência do migrate | `docker compose run --rm migrate` | Exit 0 sem reaplicar |
| API no Docker | `curl :8001/api/v1/persons`, `/{id}` inexistente, via Nginx `:8080` | 200, 404, 200 |

## Critérios de aceite da Fase 02

- [x] Banco criado por migrações
- [x] Foreign Keys e constraints funcionando
- [x] Operações de persistência testadas
- [x] API consulta registros (testes com dados; o banco real fica vazio até a importação da Fase 03)
- [x] Modelo relacional documentado

## Problemas encontrados e resolvidos

- **Porta 8000 ocupada pelo backend do PyCharm durante a validação:** o Docker foi validado
  com `BACKEND_PORT=8001`.
- **Linhas longas na migração gerada:** E501 ignorado só em `migrations/versions`.
- **fastapi-filter:** a busca sem escape, o `order_by` aceitando qualquer atributo do model
  (`metadata` dava 500) e a ordenação por colunas sem índice foram corrigidos na `BaseFilter`.
  O extra `[sqlalchemy]` conflitava com o SQLAlchemy 2.1.
- **Ordenação por `given_name` sem índice:** coberta pela migração `0002`.
- **Vulnerabilidade moderada no frontend (ferramenta de lint):** `minimatch` (DoS por
  expansão de glob) via `typescript-eslint`; corrigida atualizando para 8.74.0, sem mudança
  de major. A auditoria (`make audit`) passou a fazer parte das validações.
- **CVEs críticos e altos nas imagens Docker** (Trivy, só os que têm correção disponível):
  - backend: `libzstd1` e `msgpack`/`urllib3`/`setuptools` vendorizados no `pip` do sistema
    (não vinham do nosso `uv.lock`, que já tinha as versões corrigidas). Resolvido com
    `apt-get upgrade` e remoção do `pip` do sistema;
  - frontend: 6 CVEs no `libxml2` do Alpine, resolvidos com `apk upgrade`;
  - postgres (pgvector): krb5, zstd e zlib, resolvidos com a imagem derivada em
    `infra/postgres` (`apt-get upgrade`). Os 30 CVEs do binário `gosu` (Go 1.24.6, incluindo o
    crítico CVE-2025-68121) ficaram como **exceção documentada**: ele só troca de usuário na
    inicialização, sem rede nem TLS;
  - redis: libpam e zstd, resolvidos com a imagem derivada em `infra/redis`.
- **Docker Scout exige login:** trocado pelo Trivy (open source, sem conta).
- **Erro meu ao reconstruir:** `docker compose build backend` não construía nada, porque o
  `build:` fica no serviço `migrate`. Reconstruído pelo serviço correto.
- **Erro meu de codificação:** editar este arquivo com `Get-Content`/`Set-Content` do
  PowerShell 5.1 regravou o UTF-8 com codificação dupla. O arquivo foi reparado, e as edições
  de arquivos passam a usar só as ferramentas de edição (nunca o PowerShell).

## Limitações e riscos conhecidos

- O `count(*)` sem filtro faz seq scan (9 ms com 100 mil registros) e cresce linearmente.
  Se o volume chegar a milhões, avaliar uma contagem estimada.
- Os testes do backend exigem o PostgreSQL configurado em `apps/backend/.env`, com permissão
  para criar bancos e com o pgvector instalado.
- Keras 3.15 emite um `DeprecationWarning` interno com NumPy 2.5, sem impacto.
- As fontes Roboto e Material Symbols vêm do Google Fonts; sem internet, os ícones não aparecem.
- O processo mestre do Nginx roda como root (padrão da imagem oficial).
- O FEBRL 1 tem só 500 pares duplicados. O FEBRL 2 (5000 registros, até 6 por pessoa,
  3572 sem duplicata) está previsto como evolução, e o schema já o comporta.

## Decisões tomadas

**Fase 02**
- Modelo com 8 tabelas. Ground truth em `persons.source_entity_id`, válido apenas junto do
  `dataset_id`, sem tabela de vínculos.
- Um training job treina baseline e MLP sobre os mesmos dados (`UNIQUE(training_job_id, model_type)`).
- Modelo ativo global (`is_active`, índice único parcial) mais escolha do modelo por análise.
- pgvector: a extensão é criada agora; `person_embeddings` entra na Fase 03, com a dimensão
  definida por experimento, para gerar candidatos por kNN e comparar com o blocking.
- Migrações no Docker por um serviço `migrate` de execução única.
- Adotados o fastapi-pagination e o fastapi-filter, este com a `BaseFilter` corrigindo
  escape, ordenação e desempate. O fastapi-filter vai sem o extra `[sqlalchemy]`, que fixa
  `SQLAlchemy<2.1`.

- Segurança da cadeia de suprimentos: `pip-audit` e `npm audit` (dependências) e Trivy
  (imagens) dentro do `pytest`. Nas imagens, o teste falha com CVE crítico ou alto que já
  tenha correção.
- Todos os Dockerfiles em `infra/` (backend, frontend + `nginx.conf`, postgres e redis).
  Postgres e redis viraram imagens derivadas mínimas das oficiais.

**Gerais**
- Python 3.13 (uv), Node 24 LTS (nvm), Angular 22.3, pandas 2.3.3 (recordlinkage).
- Perfis de dependências base, `dev` e `prod`; o Docker usa `prod`.
- Um único arquivo de variáveis (`apps/backend/.env`); Compose sem `.env`.
- Cada configuração em um único lugar; configurações de IDE não são versionadas.
- Instruções para agentes em `AGENTS.md`, sem `CLAUDE.md`.
- Performance e segurança obrigatórias (N+1, `EXPLAIN ANALYZE`, testes de performance, OWASP).
- Conventional Commits; commit só após a revisão do usuário; push só com autorização.

## Próxima ação recomendada

1. O usuário revisa os arquivos da Fase 02 e aprova os commits.
2. Com autorização, iniciar a **Fase 03 — Dataset**: importação reproduzível do FEBRL 1 para
   `datasets`/`persons` (carga em lote), notebook exploratório, normalização, geração de pares
   candidatos (blocking e pgvector/`person_embeddings`) e separação treino/validação/teste
   por identidade.
