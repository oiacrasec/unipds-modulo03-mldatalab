# syntax=docker/dockerfile:1
# Redis: a imagem oficial, apenas com as correções de segurança dos pacotes Debian publicadas
# depois dela (verificado por tests/security/test_image_audit.py).

FROM redis:8.2.11-bookworm
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*
