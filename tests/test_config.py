import pytest

from app.core.config import Settings


@pytest.mark.parametrize("prefix", ["postgresql://", "postgres://"])
def test_hosted_postgres_url_uses_psycopg(prefix: str) -> None:
    settings = Settings(database_url=f"{prefix}example.invalid/tradeguard", _env_file=None)

    assert settings.database_url == "postgresql+psycopg://example.invalid/tradeguard"


def test_explicit_driver_is_preserved() -> None:
    url = "postgresql+psycopg://example.invalid/tradeguard"

    assert Settings(database_url=url, _env_file=None).database_url == url
