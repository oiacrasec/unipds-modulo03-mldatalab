# syntax=docker/dockerfile:1
# Imagem de produção do backend. Contexto de build: raiz do repositório
# (o uv.lock do workspace fica lá).

FROM ghcr.io/astral-sh/uv:0.13.10 AS uv

FROM python:3.13.18-slim-trixie AS builder
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /workspace

# Somente os manifestos: a camada de dependências fica em cache enquanto o uv.lock não mudar.
COPY pyproject.toml uv.lock ./
COPY apps/backend/pyproject.toml apps/backend/pyproject.toml
COPY packages/machine-learning/pyproject.toml packages/machine-learning/pyproject.toml
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --package ml-data-lab-backend --no-dev --group prod --no-install-workspace

FROM python:3.13.18-slim-trixie AS runtime
# Correções de segurança dos pacotes do sistema publicadas depois da imagem base, e remoção do
# pip do sistema: a aplicação usa a /opt/venv, e o pip carrega dependências vendorizadas com CVEs
# (msgpack, urllib3). Verificado pelo teste tests/security/test_image_audit.py (Trivy).
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip uninstall -y pip \
    && groupadd --system app && useradd --system --gid app --no-create-home app
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
COPY --from=builder /opt/venv /opt/venv
WORKDIR /app
COPY apps/backend/app ./app
COPY apps/backend/alembic.ini ./alembic.ini
COPY apps/backend/migrations ./migrations
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
