"""Testes contra PostgreSQL real: o banco <POSTGRES_DB>_test é recriado e migrado pelo Alembic
a cada execução, e cada teste roda dentro de uma transação desfeita ao final."""

import uuid
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.main import app
from app.modules.analysis.models import AnalysisJob
from app.modules.datasets.models import Dataset
from app.modules.persons.models import Person
from app.modules.training.models import ModelType, TrainedModel, TrainingJob

BACKEND_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def test_engine() -> Iterator[Engine]:
    settings = get_settings()
    test_database = f"{settings.postgres_db}_test"

    admin = create_engine(
        settings.database_url.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    with admin.connect() as connection:
        connection.execute(text(f'DROP DATABASE IF EXISTS "{test_database}" WITH (FORCE)'))
        connection.execute(text(f'CREATE DATABASE "{test_database}"'))
    admin.dispose()

    engine = create_engine(settings.database_url.set(database=test_database))
    alembic_config = Config(str(BACKEND_ROOT / "alembic.ini"))
    with engine.begin() as connection:
        alembic_config.attributes["connection"] = connection
        command.upgrade(alembic_config, "head")
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(test_engine: Engine) -> Iterator[Session]:
    with test_engine.connect() as connection:
        transaction = connection.begin()
        # Commits feitos pelos services viram savepoints dentro da transação do teste.
        session = Session(
            bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        try:
            yield session
        finally:
            session.close()
            transaction.rollback()


@pytest.fixture
def client(db_session: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db_session
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def executed_selects(test_engine: Engine) -> Iterator[list[str]]:
    """Registra os SELECTs enviados ao banco, para detectar N+1."""
    statements: list[str] = []

    def record(_conn: Any, _cursor: Any, statement: str, *_args: Any) -> None:
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    event.listen(test_engine, "before_cursor_execute", record)
    try:
        yield statements
    finally:
        event.remove(test_engine, "before_cursor_execute", record)


@pytest.fixture
def make_dataset(db_session: Session) -> Callable[..., Dataset]:
    def factory(**overrides: Any) -> Dataset:
        values: dict[str, Any] = {
            "name": f"dataset-{uuid.uuid4().hex[:8]}",
            "source": "tests",
            "version": "1",
            "record_count": 0,
            "known_link_count": 0,
        }
        dataset = Dataset(**(values | overrides))
        db_session.add(dataset)
        db_session.flush()
        return dataset

    return factory


@pytest.fixture
def make_person(db_session: Session, make_dataset: Callable[..., Dataset]) -> Callable[..., Person]:
    default_dataset: list[Dataset] = []

    def factory(**overrides: Any) -> Person:
        if "dataset_id" not in overrides:
            if not default_dataset:
                default_dataset.append(make_dataset())
            overrides["dataset_id"] = default_dataset[0].id
        record = uuid.uuid4().hex[:8]
        values: dict[str, Any] = {
            "source_record_id": f"rec-{record}-org",
            "source_entity_id": f"rec-{record}",
        }
        person = Person(**(values | overrides))
        db_session.add(person)
        db_session.flush()
        return person

    return factory


@pytest.fixture
def make_analysis_job(
    db_session: Session, make_dataset: Callable[..., Dataset]
) -> Callable[..., AnalysisJob]:
    def factory() -> AnalysisJob:
        dataset = make_dataset()
        training_job = TrainingJob(dataset_id=dataset.id)
        db_session.add(training_job)
        db_session.flush()
        model = TrainedModel(
            training_job_id=training_job.id,
            model_type=ModelType.MLP,
            artifact_path="artifacts/models/test.keras",
            feature_version="test",
            feature_names=["name_similarity"],
            threshold=0.5,
        )
        db_session.add(model)
        db_session.flush()
        analysis_job = AnalysisJob(trained_model_id=model.id, dataset_id=dataset.id)
        db_session.add(analysis_job)
        db_session.flush()
        return analysis_job

    return factory
