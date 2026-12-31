"""From the API endpoint to the database, like the admin page. Only the model is a fake."""

import asyncio
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.core.ids import DocumentId
from app.ingestion.ingestion_models import Page
from app.main import app
from app.persistence.documents import DocumentRepository
from helpers import FakeModel, make_pdf

pytestmark = pytest.mark.integration
KEY = {"X-Admin-Key": "only-for-tests-1234"}


@pytest.fixture
def client(
    db_url: str, tmp_path: Path, fake_model: FakeModel, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    """The running application, with two filings in the folder."""
    make_pdf(tmp_path / "AMD_2022_10K.pdf", [(72, 72, "Annual report of AMD")])
    make_pdf(tmp_path / "BOEING_2022_10K.pdf", [(72, 72, "Annual report of Boeing")])
    monkeypatch.setenv("DB_URL", db_url)
    monkeypatch.setenv("ADMIN_KEY", KEY["X-Admin-Key"])
    monkeypatch.setenv("INGEST_PDF_FOLDER", str(tmp_path))
    options = {"loop_factory": asyncio.SelectorEventLoop}  # needed on Windows
    with TestClient(app, backend_options=options) as test_client:
        yield test_client


def run_ingestion(client: TestClient) -> dict[str, Any]:
    response = client.post("/admin/ingestions", headers=KEY)
    assert response.status_code == 202
    for _ in range(100):  # the work runs in the background: ask until it is finished
        run: dict[str, Any] = client.get("/admin/ingestions", headers=KEY).json()[0]
        if run["status"] != "running":
            return run
        time.sleep(0.1)
    pytest.fail("the run did not finish within 10 seconds")


def stored_filings(db_url: str) -> list[str]:
    with psycopg.connect(db_url) as conn:
        rows = conn.execute("select doc_name from rag.documents order by doc_name")
        return [row[0] for row in rows]


def test_everything_is_ok(client: TestClient, db_url: str) -> None:
    run = run_ingestion(client)

    assert (run["status"], run["loaded"], run["failed"]) == ("finished", 2, 0)
    assert stored_filings(db_url) == ["AMD_2022_10K", "BOEING_2022_10K"]


def test_database_fails_halfway(
    client: TestClient, db_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    insert_pages = DocumentRepository.insert_pages

    async def fail_for_boeing(
        self: DocumentRepository, document_id: DocumentId, pages: list[Page]
    ) -> None:
        if "Boeing" in pages[0].text:
            raise psycopg.OperationalError("the connection is lost")
        await insert_pages(self, document_id, pages)

    monkeypatch.setattr(DocumentRepository, "insert_pages", fail_for_boeing)

    run = run_ingestion(client)

    assert (run["status"], run["error_code"]) == ("stopped", "database.unavailable")
    assert stored_filings(db_url) == ["AMD_2022_10K"]  # the first one is kept

    monkeypatch.setattr(DocumentRepository, "insert_pages", insert_pages)  # it works again
    run = run_ingestion(client)

    assert (run["status"], run["loaded"], run["skipped"]) == ("finished", 1, 1)


def test_damaged_pdf_does_not_stop_the_others(
    client: TestClient, db_url: str, tmp_path: Path
) -> None:
    (tmp_path / "AMD_2022_10K.pdf").write_text("this is not a PDF")

    run = run_ingestion(client)

    assert (run["status"], run["loaded"], run["failed"]) == ("finished", 1, 1)
    assert stored_filings(db_url) == ["BOEING_2022_10K"]


@pytest.mark.parametrize("headers", [{}, {"X-Admin-Key": "wrong"}], ids=["no key", "wrong key"])
def test_nothing_starts_without_the_right_key(client: TestClient, headers: dict[str, str]) -> None:
    assert client.post("/admin/ingestions", headers=headers).status_code == 401
    assert client.get("/admin/ingestions", headers=KEY).json() == []


def test_health(client: TestClient) -> None:
    assert client.get("/health").json()["status"] == "ok"
