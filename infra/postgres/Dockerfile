# syntax=docker/dockerfile:1
# PostgreSQL 17 com pgvector: a imagem oficial, apenas com as correções de segurança dos pacotes
# Debian publicadas depois dela (verificado por tests/security/test_image_audit.py).

FROM pgvector/pgvector:0.8.7-pg17-trixie
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*
