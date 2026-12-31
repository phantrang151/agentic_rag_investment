"""Shared preparation. pytest finds this file by itself."""

import asyncio
import os
from collections.abc import AsyncIterator, Callable
from pathlib import Path

import psycopg
import pytest
from pydantic import SecretStr

from app.core.settings import DatabaseSettings
from app.ingestion import ingestion_service_factory
from app.persistence.client import DatabaseClient
from helpers import FakeModel

MIGRATIONS = Path(__file__).parent.parent / "db" / "migrations"


def pytest_asyncio_loop_factories(
    config: pytest.Config, item: pytest.Item
) -> dict[str, Callable[[], asyncio.AbstractEventLoop]]:
    return {"selector": asyncio.SelectorEventLoop}  # psycopg needs this one on Windows


@pytest.fixture
def fake_model(monkeypatch: pytest.MonkeyPatch) -> FakeModel:
    """The factory uses this model instead of the real one."""
    model = FakeModel()
    monkeypatch.setattr(ingestion_service_factory, "create_model", lambda settings: model)
    return model


@pytest.fixture
def db_url() -> str:
    """An empty database with all migrations, new for each test."""
    url = os.environ.get("TEST_DB_URL")
    if url is None:
        pytest.skip("TEST_DB_URL is not set")
    if "@localhost" not in url:
        pytest.fail("Tests delete all data: only a database on localhost is allowed")
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("drop schema if exists rag cascade")
        for file in sorted(MIGRATIONS.glob("*.sql")):
            conn.execute(file.read_bytes())
    return url


@pytest.fixture
async def db(db_url: str) -> AsyncIterator[DatabaseClient]:
    client = DatabaseClient(DatabaseSettings(url=SecretStr(db_url)))
    await client.open()
    yield client  # the test runs here
    await client.close()
