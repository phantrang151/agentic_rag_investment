import pytest
from pydantic import ValidationError

from app.core.settings import load_settings


def test_values_are_read_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_URL", "postgresql://only-a-test")
    monkeypatch.setenv("INGEST_CHUNK_SIZE", "500")
    monkeypatch.setenv("INGEST_SPLITTER", "line")

    settings = load_settings()

    assert settings.ingestion.chunk_size == 500
    assert settings.ingestion.splitter == "line"


def test_wrong_value_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_URL", "postgresql://only-a-test")
    monkeypatch.setenv("INGEST_CHUNK_SIZE", "10")  # at least 100

    with pytest.raises(ValidationError):
        load_settings()


def test_password_is_not_printed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_URL", "postgresql://user:my-password@host/db")

    assert "my-password" not in repr(load_settings())
