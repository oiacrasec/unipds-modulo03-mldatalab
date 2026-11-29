# Atalhos do ML Data Lab. Requer GNU Make (Linux, macOS, WSL ou Git Bash com make).
# No Windows sem make, rode diretamente os comandos de cada alvo (veja o README).

.PHONY: install infra up down logs ps test test-python test-frontend \
	lint format typecheck build-frontend check

install: ## Instala dependências Python (base + dev) e do frontend
	uv sync --all-packages
	cd apps/frontend && npm ci

infra: ## Sobe PostgreSQL e Redis em containers (desenvolvimento local)
	docker compose up -d postgres redis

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

build-frontend:
	cd apps/frontend && npm run build

check: lint typecheck test build-frontend ## Todas as verificações de qualidade
