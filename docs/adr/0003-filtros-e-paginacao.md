# ADR 0003 — Filtros e paginação com fastapi-filter e fastapi-pagination

- **Status:** aceito
- **Data:** 2026-11-29

## Contexto

As listagens da API (pessoas agora; treinamentos, análises e recomendações nas próximas
fases) precisam de filtros, busca, ordenação e paginação declarativos, sem repetir código
nos repositories. A decisão também precisa respeitar as regras de performance e segurança
do `AGENTS.md`.

Dados de adoção (PyPI e GitHub, 2026-11-29):

| Lib | Downloads/mês | Stars |
|---|---|---|
| django-filter (referência) | 16,8 milhões | 4.690 |
| fastapi-pagination 0.16.3 | 4,5 milhões | 1.692 |
| fastapi-filter 3.0.0 | 381 mil | 333 |

## Decisão

- **fastapi-pagination** (`LimitOffsetPage` customizado em `app/core/pagination.py`:
  20 itens por padrão, no máximo 100) com `paginate(session, select, subquery_count=False)`.
- **fastapi-filter** com a subclasse **`BaseFilter`** (`app/core/filtering.py`), que corrige
  o que a lib não garante:
  - **a busca escapa curingas:** a lib monta `ilike(f"%{valor}%")` sem escape, e `q=%`
    traria a tabela inteira;
  - **a ordenação fica restrita a `ordering_presets`:** a lib valida o `order_by` só com
    `hasattr(model, campo)`, aceitando qualquer atributo da classe (`order_by=metadata` dava
    erro 500) e colunas sem índice;
  - **a direção é única e o `id` entra como desempate** na mesma direção: paginação estável
    e o índice continua utilizável, inclusive em ordem decrescente (index scan backward).
- O fastapi-filter é instalado **sem o extra `[sqlalchemy]`**, que fixa `SQLAlchemy<2.1`. A
  compatibilidade com a 2.1 é coberta pelos testes de `persons`.

## Consequências

- O contrato da listagem segue `{items, total, limit, offset}`. A ordenação passa a ser
  `order_by=surname,given_name` (prefixo `-` para decrescente).
- **Contagem sem subquery:** o padrão da lib é `SELECT count(*) FROM (SELECT ...)`. Com 100
  mil registros, o PostgreSQL achatou a subquery e os planos foram idênticos (cerca de
  6 ms na busca), mas `subquery_count=False` gera a contagem direta e não depende do
  otimizador. Atenção: para consultas com `DISTINCT` ou `GROUP BY`, a contagem direta fica
  incorreta. Nesses casos, use `count_query` explícito.
- A paginação por cursor (`CursorPage`, keyset) fica disponível para listagens grandes, como
  as recomendações (Fase 06). Ela exige o extra correspondente e um índice na ordem do cursor.
- O fastapi-filter é menos adotado que o django-filter: a `BaseFilter` concentra os ajustes, e
  uma eventual troca de lib fica restrita a ela.
