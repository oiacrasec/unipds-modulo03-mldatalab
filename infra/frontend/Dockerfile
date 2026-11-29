# syntax=docker/dockerfile:1
# Imagem de produção do frontend: build do Angular servido pelo Nginx,
# que também encaminha /api e /health para o backend.
# Contexto de build: raiz do repositório (único .dockerignore).

FROM node:24.22.3-trixie-slim AS build
WORKDIR /app
COPY apps/frontend/package.json apps/frontend/package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY apps/frontend/ ./
RUN npx ng build --configuration production

FROM nginx:1.30.8-alpine3.24 AS runtime
# Correções de segurança dos pacotes do Alpine publicadas depois da imagem base (ex.: libxml2).
RUN apk upgrade --no-cache
COPY infra/frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist/frontend/browser /usr/share/nginx/html
EXPOSE 80
