import pytest
from sqlalchemy import create_engine, text

from app.core.config import Settings, settings as runtime_settings


@pytest.mark.parametrize("prefix", ["postgresql://", "postgres://"])
def test_hosted_postgres_url_uses_psycopg(prefix: str) -> None:
    settings = Settings(database_url=f"{prefix}example.invalid/tradeguard", _env_file=None)

    assert settings.database_url == "postgresql+psycopg://example.invalid/tradeguard"


def test_explicit_driver_is_preserved() -> None:
    url = "postgresql+psycopg://example.invalid/tradeguard"

    assert Settings(database_url=url, _env_file=None).database_url == url


def test_hosted_url_connects_to_test_postgres() -> None:
    # Reformat the isolated test database URL as Render supplies it.
    hosted_url = runtime_settings.database_url.replace(
        "postgresql+psycopg://", "postgresql://", 1
    )
    configured_url = Settings(database_url=hosted_url, _env_file=None).database_url
    test_engine = create_engine(configured_url)
    try:
        with test_engine.connect() as connection:
            assert connection.execute(text("SELECT 1")).scalar_one() == 1
    finally:
        test_engine.dispose()
