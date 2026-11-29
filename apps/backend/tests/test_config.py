from pydantic import SecretStr
from pydantic_settings import SettingsConfigDict

from app.core.config import Settings


class IsolatedSettings(Settings):
    """Ignora o .env local para que os testes não dependam da máquina do desenvolvedor."""

    model_config = SettingsConfigDict(env_file=None, extra="ignore")


def test_database_url_uses_psycopg_and_escapes_password() -> None:
    settings = IsolatedSettings(
        postgres_host="db",
        postgres_port=5432,
        postgres_user="lab",
        postgres_password=SecretStr("p@ss:word"),
        postgres_db="ml_data_lab",
    )

    url = settings.database_url

    assert url.drivername == "postgresql+psycopg"
    assert url.password == "p@ss:word"
    assert url.render_as_string(hide_password=False) == (
        "postgresql+psycopg://lab:p%40ss%3Aword@db:5432/ml_data_lab"
    )


def test_redis_url_is_built_from_host_port_and_db() -> None:
    settings = IsolatedSettings(
        postgres_password=SecretStr("unused"),
        redis_host="cache",
        redis_port=6380,
        redis_db=2,
    )

    assert settings.redis_url == "redis://cache:6380/2"
