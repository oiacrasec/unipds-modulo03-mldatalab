from sqlalchemy import create_engine

from app.core.config import get_settings

# O engine mantém o pool de conexões; nenhuma conexão é aberta até o primeiro uso.
engine = create_engine(
    get_settings().database_url,
    pool_pre_ping=True,
    connect_args={"connect_timeout": 3},
)
