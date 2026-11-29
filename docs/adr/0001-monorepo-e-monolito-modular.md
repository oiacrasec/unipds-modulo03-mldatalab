# ADR 0001 — Monorepo com monólito modular

- **Status:** aceito
- **Data:** 2026-11-28

## Contexto

O ML Data Lab é um MVP acadêmico com frontend Angular, API FastAPI, processamento
assíncrono (Celery) e uma biblioteca de Machine Learning. Um único desenvolvedor evolui
tudo ao mesmo tempo, e o objetivo é aprender o ciclo completo sem custo operacional
de sistemas distribuídos.

## Decisão

- **Monorepo** com `apps/frontend`, `apps/backend` e `packages/machine-learning`.
- **uv Workspace** para os projetos Python: um único `uv.lock` e uma única `.venv` na raiz.
  Cada configuração existe em um único lugar: o `pyproject.toml` da raiz declara os membros
  e concentra o que é compartilhado (grupo `dev` com Ruff, Pyright e Pytest, e suas
  configurações); o `pyproject.toml` de cada membro contém apenas o projeto e suas
  dependências próprias. O mesmo princípio vale para `.gitignore`, `.dockerignore` e
  `.editorconfig`, que existem apenas na raiz.
- **Monólito modular em camadas** no backend: módulos por funcionalidade
  (`app/modules/<feature>`) com o fluxo Router → Service → Repository → SQLAlchemy.
- **Biblioteca de ML independente**: `ml_data_lab` não importa FastAPI, Celery nem Angular;
  backend e worker a consomem por chamada direta de funções Python.
- **Backend síncrono** (endpoints `def`, SQLAlchemy/psycopg síncronos): o FastAPI executa
  os handlers em threadpool, e os mesmos services poderão ser reutilizados pelas tarefas
  Celery, que também são síncronas.

## Consequências

- Mudanças que atravessam camadas ficam em um único commit e um único lockfile.
- Não há isolamento de deploy entre módulos (aceitável para o MVP).
- Fora de escopo: microsserviços, arquitetura hexagonal, CQRS e bancos por módulo.
