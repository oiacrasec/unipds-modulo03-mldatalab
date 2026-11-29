# AGENTS.md — ML Data Lab

Contexto permanente para agentes de IA. **Ao iniciar uma sessão, leia este arquivo,
[docs/roadmap.md](docs/roadmap.md) e [docs/progress.md](docs/progress.md) antes de continuar.**

## Projeto

MVP acadêmico: laboratório Full Stack de Machine Learning. Primeiro experimento:
EXP-001 — Entity Resolution (cadastros duplicados) com os datasets sintéticos FEBRL do
Record Linkage Toolkit. Classificação binária supervisionada (MLP Keras vs. regressão
logística como baseline). O sistema **recomenda** duplicidades para revisão humana e nunca
unifica ou exclui cadastros automaticamente. Nada de dados pessoais reais.

## Regras arquiteturais

- Monorepo, monólito modular, organização por feature, Service Layer e Repository Pattern.
- Backend: Router → Service → Repository → SQLAlchemy → PostgreSQL. Routers sem regra de
  negócio; services com regras e orquestração; repositories com persistência.
- Dependency Injection nativa do FastAPI (`Annotated[..., Depends(...)]`).
- Backend síncrono (handlers `def`), reutilizável pelas tarefas Celery.
- `packages/machine-learning` (`ml_data_lab`) não depende de FastAPI, Celery ou Angular.
- PostgreSQL único (`ml_data_lab`) com a extensão **pgvector** para dados vetoriais; Foreign Keys; Alembic para toda mudança estrutural
  (nunca `create_all`).
- Tarefas Celery delegam a services e à biblioteca de ML; publicar só após o commit que
  criou o job; tarefas idempotentes. PostgreSQL é a fonte de verdade do status dos jobs.
- Endpoints de negócio em `/api/v1`; `202` para operações assíncronas aceitas.
- Frontend: Angular standalone, Signals, Reactive Forms, Material, polling HTTP (sem
  WebSockets), interface em pt-BR, apenas dados reais da API.
- Simplicidade (KISS, YAGNI): nada de abstrações prematuras, código morto ou arquivos vazios
  só para cumprir a estrutura.

## Performance e segurança (obrigatório)

O sistema precisa ser **performático e seguro**. Toda mudança que acessa dados segue:

- **Sem N+1:** carregue relacionamentos explicitamente (`selectinload`/`joinedload` ou
  `JOIN`) e nunca consulte dentro de loops. Os testes verificam a quantidade de queries dos
  endpoints de listagem.
- **Queries otimizadas:** selecione só as colunas necessárias, pagine sempre, filtre e
  ordene no banco, e use operações em lote (`insert ... values`, `COPY`) para cargas.
- **Índices validados com `EXPLAIN (ANALYZE, BUFFERS)`:** toda consulta nova ou alterada tem
  o plano analisado com volume realista. Índices são criados para os filtros, ordenações e
  joins usados, e o plano é registrado quando justifica um índice.
- **Teste de performance:** endpoints e tarefas críticas têm teste com volume representativo
  e um limite de tempo ou de quantidade de queries.
- **Segurança:** apenas queries parametrizadas (nunca SQL concatenado), validação de
  entrada com Pydantic (limites de paginação e tamanho de texto), erros sem detalhes
  internos, nenhum segredo no código ou no Git, e dependências sem vulnerabilidades
  conhecidas: `pip-audit` e `npm audit` rodam ao adicionar ou atualizar dependências e em
  toda validação de fase.
- **CVEs ([cve.org](https://www.cve.org/)):** antes de adotar ou atualizar uma dependência,
  verifique os CVEs e advisories dela. Os testes de `tests/security/` rodam junto com o
  `pytest`:
  - `test_dependency_audit.py` (pip-audit e npm audit) **falha com qualquer vulnerabilidade
    conhecida** nas dependências, listando CVE/GHSA e a versão corrigida;
  - `test_image_audit.py` (**Trivy** `aquasec/trivy:0.76.2`, em container) **falha com CVE
    crítico ou alto com correção disponível** em qualquer imagem do Compose.

  Nunca ignore uma falha desses testes sem registrar a justificativa em `docs/progress.md`.

### OWASP

Seguir a família de recursos OWASP (referência:
[prolinx.com.br/pentest](https://prolinx.com.br/pentest/), seção "OWASP — família completa de
recursos"):

| Recurso | Como se aplica aqui |
|---|---|
| **OWASP Top 10:2025** | Porta de entrada dos riscos. Destaques: *Security Misconfiguration* (2ª posição: portas só em `127.0.0.1`, containers não-root, nada de debug em produção), *A03 Software Supply Chain Failures* (versões fixadas, `uv.lock` e `package-lock.json` versionados, auditoria de dependências) e *A10 Mishandling of Exceptional Conditions* (falhar de forma segura, sem vazar detalhes internos). |
| **OWASP API Security Top 10** | Riscos específicos de API REST. *Unrestricted Resource Consumption*: paginação com limite, tamanho máximo de entrada e timeouts. *BOLA* e *BFLA* passam a valer quando houver autenticação (fora do MVP). |
| **OWASP ASVS** | Checklist de verificação (níveis L1 a L3) usado na revisão de segurança da Fase 08. |
| **OWASP WSTG** | Procedimentos para testar cada categoria do Top 10 na aplicação web. |
| **OWASP MASTG** | Testes de apps Android/iOS. Não se aplica enquanto o projeto não tiver app mobile. |

## Convenções

- Código, arquivos e identificadores em inglês; documentação e interface em português.
- **Listagens:** `Page[T]` (fastapi-pagination, `subquery_count=False`) e um `Filter` que
  herda de `BaseFilter` (fastapi-filter), com `ordering_presets` cobertos por índices
  ([ADR 0003](docs/adr/0003-filtros-e-paginacao.md)).
- **Configurações de IDE** (`.idea/`, `.vscode/`, `.run/`) não são versionadas.
- **Cada configuração em um único lugar:** `.gitignore`, `.dockerignore` e `.editorconfig`
  só na raiz. O `pyproject.toml` da raiz contém o workspace e as ferramentas compartilhadas
  (Ruff, Pyright, Pytest); o `pyproject.toml` de cada membro contém só o projeto e suas
  dependências.
- Variáveis de ambiente: um único arquivo, `apps/backend/.env`. O `.env.example`
  (versionado) aponta para o PostgreSQL do Docker; o `.env` local aponta para o ambiente do
  desenvolvedor. O `compose.yaml` não depende de `.env`.
- Perfis de dependências: base (`[project.dependencies]`), `dev` (padrão do `uv sync`) e
  `prod` (backend, usado pela imagem Docker).
- Formatação: `.editorconfig` (LF, 2 espaços; 4 em Python e TOML), Prettier no frontend
  (aspas simples, 100 colunas), Ruff no Python (aspas duplas, 100 colunas).
- Arquivos Angular no estilo de nomes de 2025 (`shell.ts`, `health-api.ts`).
- **Commits:** [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/)
  (`feat(backend): ...`, `docs: ...`, `chore: ...`).
- **Nunca fazer commit sem revisão:** ao fim de cada fase, apresentar os arquivos e as
  mensagens propostas, e só fazer commit após a aprovação do usuário. Nunca fazer push sem
  autorização explícita.

## Fluxo de trabalho

Uma fase por vez (ver [roadmap](docs/roadmap.md)): inspecionar → planejar → implementar
só o escopo autorizado → verificar → corrigir → validar os critérios de aceite →
documentar → registrar em [progress](docs/progress.md) → resumir → **aguardar autorização**
para a próxima fase. Uma fase só está concluída com os critérios verificados; o que não
puder ser validado fica como pendente.

## Comandos

```bash
uv sync --all-packages                         # instala base + dev (Python)
cd apps/frontend && npm ci                     # instala o frontend

uv run pytest                                  # testes Python (raiz; exigem o PostgreSQL do .env)
cd apps/backend && uv run alembic upgrade head # migrações (nunca create_all)
cd apps/backend && uv run alembic check        # models × banco sem divergência
uv run pip-audit --skip-editable && (cd apps/frontend && npm audit)  # vulnerabilidades (OWASP A03)
uv run ruff check . && uv run ruff format --check .
uv run pyright
cd apps/frontend && npm test -- --watch=false && npm run lint && npm run format:check && npm run build

cd apps/backend && uv run uvicorn app.main:app --reload   # backend local (:8000)
cd apps/frontend && npm start                             # frontend local (:4200)
docker compose up -d redis                                # infraestrutura para o dev local
docker compose up -d --build                              # sistema completo (:8080 / :8000)
```

Ambiente do desenvolvedor: Windows 11, PyCharm, Node via nvm, Python gerenciado pelo uv,
PostgreSQL 17 local em `localhost:5432` (`postgres:postgres`, banco `ml_data_lab`) com pgvector 0.8.7 compilado do fonte (MSVC/nmake).

## Fora de escopo (MVP)

Microsserviços, hexagonal/Clean Architecture estrita, DDD tático, CQRS, Event Sourcing,
Outbox, API Gateway, Keycloak/autenticação complexa, multi-tenancy, Kubernetes, Kafka,
RabbitMQ, bancos por módulo, Object Storage, retreinamento automático, integrações
comerciais, APIs externas de IA e LLMs. Registre essas ideias como evolução futura.

## Referências

- [docs/architecture.md](docs/architecture.md) — componentes, fluxos e configuração
- [docs/roadmap.md](docs/roadmap.md) — oito fases e critérios de aceite
- [docs/progress.md](docs/progress.md) — estado atual e próxima ação
- [docs/adr/](docs/adr/) — decisões arquiteturais
