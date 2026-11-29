# ADR 0002 — Matriz de versões e perfis de dependências

- **Status:** aceito
- **Data:** 2026-11-28

## Contexto

TensorFlow, NumPy, pandas e o Record Linkage Toolkit têm restrições cruzadas de versão,
e o Angular exige versões específicas de Node.js e TypeScript. As versões foram
consultadas no PyPI, no registry do npm e no Docker Hub em 2026-11-28.

## Decisão

| Componente | Versão | Motivo |
|---|---|---|
| Python | 3.13 (3.13.18) | TensorFlow 2.21 publica wheels de cp310 a cp313; 3.14 só no 2.22.0rc |
| TensorFlow / Keras | 2.21.0 / 3.15.x | Última estável; CPU, sem exigência de GPU |
| pandas | 2.3.3 | `recordlinkage` 0.16 (última versão, 2023) declara `pandas<3` |
| NumPy | 2.5.x | Resolvido pelo uv; compatibilidade validada por teste |
| FastAPI / SQLAlchemy / Pydantic | 0.165 / 2.1 / 2.14 | Linhas estáveis atuais |
| Alembic | 1.20.1 | Migrações (inclusive no serviço `migrate`) |
| fastapi-pagination / fastapi-filter | 0.16.3 / 3.0.0 | Paginação e filtros ([ADR 0003](0003-filtros-e-paginacao.md)); o fastapi-filter vai sem o extra `[sqlalchemy]`, que fixa `SQLAlchemy<2.1` |
| Celery / Redis (servidor) | 5.7 / 8.2.11 | Celery 5.7 exige Python ≥ 3.10 |
| PostgreSQL + pgvector | 17 + 0.8.7 (`pgvector/pgvector:0.8.7-pg17-trixie`, derivada em `infra/postgres`) | Banco vetorial na mesma instância relacional (decisão do usuário, 2026-11-29) |
| Node.js | 24.22.3 LTS (via nvm) | Angular CLI 22.3 exige `^22.22.3 \|\| ^24.15.0 \|\| >=26` |
| Angular / Material | 22.3.0 | Última estável |
| TypeScript | 6.0.x | `@angular/build` 22 exige `>=6.0 <6.1` |
| uv | 0.13.10 | Python gerenciado pelo uv (`uv python install 3.13`) |
| pip-audit / Trivy | 2.10.1 / 0.76.2 (`aquasec/trivy`) | CVEs em dependências Python e nas imagens Docker; o Trivy substituiu o Docker Scout, que exige conta |

Todas as imagens Docker usam tags com patch fixado (nunca `latest`).

**Perfis de dependências Python** (PEP 735, `[dependency-groups]`):

- **base** (`[project.dependencies]`): o necessário em qualquer ambiente.
- **dev**: na raiz, as ferramentas compartilhadas (Ruff, Pyright, Pytest); no backend,
  `httpx2` (exigido pelo TestClient da Starlette 1.x) e `watchfiles` (reload). Instalado
  por padrão no `uv sync`.
- **prod** (backend): `uvicorn[standard]` (uvloop + httptools). A imagem Docker usa
  `uv sync --no-dev --group prod`.

No frontend, `dependencies` (runtime) e `devDependencies` (build/teste) do npm cumprem o
mesmo papel; a imagem Docker publica apenas o build de produção servido pelo Nginx.

## Consequências

- O pandas fica preso à linha 2.x enquanto o `recordlinkage` for usado. Se isso virar
  bloqueio, a alternativa é exportar o FEBRL para CSV e implementar o blocking sem a
  biblioteca.
- O teste `packages/machine-learning/tests/test_dependency_compatibility.py` falha se uma
  atualização quebrar a matriz (carga do FEBRL 1 e ida e volta de um modelo `.keras`).
- Keras 3.15 emite `DeprecationWarning` interno sobre `__array__(copy=...)` com NumPy 2.5;
  não afeta o resultado e não é código do projeto.
