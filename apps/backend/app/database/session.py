from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session, sessionmaker

from app.database.engine import engine

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """Uma sessão por requisição. O commit é responsabilidade do service; ao sair do bloco,
    o que não foi confirmado é descartado (rollback) e a conexão volta ao pool."""
    with SessionLocal() as session:
        yield session


DbSession = Annotated[Session, Depends(get_db)]
