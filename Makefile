# Atalhos do ML Data Lab. Requer GNU Make (Linux, macOS, WSL ou Git Bash com make).
# No Windows sem make, rode diretamente os comandos de cada alvo (veja o README).

.PHONY: install infra migrate up down logs ps test test-python test-frontend \
	lint format typecheck audit build-frontend check

install: ## Instala dependências Python (base + dev) e do frontend
	uv sync --all-packages
	cd apps/frontend && npm ci

infra: ## Sobe PostgreSQL e Redis em containers (desenvolvimento local)
	docker compose up -d postgres redis

migrate: ## Aplica as migrações no banco do apps/backend/.env
	cd apps/backend && uv run alembic upgrade head

up: ## Sobe o sistema completo com imagens de produção
	docker compose up -d --build

down: ## Para e remove os containers (preserva os volumes)
	docker compose down

logs: ## Acompanha os logs dos containers
	docker compose logs -f

ps: ## Lista os containers e seus healthchecks
	docker compose ps

test: test-python test-frontend ## Executa todos os testes

test-python: ## Pytest do backend e da biblioteca de ML
	uv run pytest

test-frontend:
	cd apps/frontend && npm test -- --watch=false

lint: ## Ruff (Python), ESLint e Prettier (frontend)
	uv run ruff check .
	uv run ruff format --check .
	cd apps/frontend && npm run lint && npm run format:check

format: ## Formata o código Python e o frontend
	uv run ruff check --fix .
	uv run ruff format .
	cd apps/frontend && npm run format

typecheck: ## Pyright nos projetos Python
	uv run pyright

audit: ## CVEs em dependências (pip-audit, npm audit) e imagens Docker (Trivy) — OWASP A03
	uv run pip-audit --skip-editable
	cd apps/frontend && npm audit
	uv run pytest tests/security/test_image_audit.py -ra

build-frontend:
	cd apps/frontend && npm run build

check: lint typecheck test audit build-frontend ## Todas as verificações de qualidade
