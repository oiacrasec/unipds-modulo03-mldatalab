import os

# Os testes não dependem do .env local: o único campo obrigatório recebe um valor fictício
# antes de qualquer módulo da aplicação ser importado.
os.environ.setdefault("POSTGRES_PASSWORD", "test-password")
