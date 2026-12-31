"""Settings -> factory -> real service -> real database. Only the model is a fake."""

from pathlib import Path
from typing import Any

import psycopg
import pytest

from app.core.settings import IngestionSettings
from app.ingestion.ingestion_service import IngestionService
from app.ingestion.ingestion_service_factory import create_ingestion_service
from app.persistence.client import DatabaseClient
from helpers import FakeModel, make_pdf

pytestmark = pytest.mark.integration


@pytest.fixture
def service(db: DatabaseClient, fake_model: FakeModel) -> IngestionService:
    settings = IngestionSettings(splitter="recursive", chunk_size=100, chunk_overlap=0)
    return create_ingestion_service(settings, db)


@pytest.fixture
def folder(tmp_path: Path) -> str:
    long_page = [(72, 72 + 20 * n, f"Line {n} explains the revenue of this year") for n in range(9)]
    make_pdf(tmp_path / "AMD_2022_10K.pdf", [(72, 72, "Annual report")], long_page)
    return str(tmp_path)


def read(db_url: str, sql: str) -> list[tuple[Any, ...]]:
    with psycopg.connect(db_url) as conn:
        return conn.execute(sql.encode()).fetchall()


async def test_filing_is_stored(service: IngestionService, folder: str, db_url: str) -> None:
    [result] = await service.ingest(folder)

    assert result.status == "loaded"
    assert read(db_url, "select doc_name, page_count, chunk_size from rag.documents") == [
        ("AMD_2022_10K", 2, 100)
    ]
    assert read(db_url, "select page_no, title from rag.pages order by page_no")[0] == (
        1,
        "Annual report",
    )
    chunks = read(db_url, "select page_no, vector_dims(embedding) from rag.chunks")
    assert len(chunks) == result.chunk_count
    assert len(chunks) > 2  # the long page gave several chunks
    assert set(chunks) == {(1, 384), (2, 384)}


async def test_second_run_skips_the_filing(
    service: IngestionService, folder: str, db_url: str
) -> None:
    await service.ingest(folder)
    [result] = await service.ingest(folder)

    assert result.status == "skipped"
    assert read(db_url, "select count(*) from rag.documents") == [(1,)]


async def test_nothing_is_half_saved(
    service: IngestionService, folder: str, db_url: str, fake_model: FakeModel
) -> None:
    fake_model.size = 3  # the table needs 384 numbers: inserting the chunks fails

    with pytest.raises(psycopg.DataError):
        await service.ingest(folder)

    assert read(db_url, "select count(*) from rag.documents") == [(0,)]
    assert read(db_url, "select count(*) from rag.pages") == [(0,)]
