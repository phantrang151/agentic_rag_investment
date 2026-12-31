from pathlib import Path

import pytest

from app.core.core_errors import AppError
from app.ingestion.ingestion_errors import UNREADABLE_PDF
from app.ingestion.ingestion_models import IngestionResult
from app.ingestion.ingestion_service import IngestionService
from app.persistence.errors import DATABASE_BUSY, DATABASE_TIMEOUT, DATABASE_UNAVAILABLE

OK = None
TIMEOUT = AppError(DATABASE_TIMEOUT, "slow")
UNAVAILABLE = AppError(DATABASE_UNAVAILABLE, "gone")
BUSY = AppError(DATABASE_BUSY, "no free connection")
BAD_PDF = AppError(UNREADABLE_PDF, "damaged")


class FakeService(IngestionService):
    """The real loop, but each file has a prepared outcome."""

    def __init__(self, outcomes: list[AppError | None]) -> None:
        self.outcomes = iter(outcomes)

    async def _ingest_file(self, pdf_file: Path) -> IngestionResult:
        outcome = next(self.outcomes)
        if outcome is not None:
            raise outcome
        return IngestionResult(pdf_file.stem, "loaded")


def make_pdfs(folder: Path, count: int) -> None:
    for number in range(count):
        (folder / f"{number}.pdf").touch()


async def test_only_pdf_files_are_loaded(tmp_path: Path) -> None:
    make_pdfs(tmp_path, 2)
    (tmp_path / "notes.txt").touch()

    results = await FakeService([OK, OK]).ingest(str(tmp_path))

    assert [result.doc_name for result in results] == ["0", "1"]


async def test_empty_folder_gives_no_results(tmp_path: Path) -> None:
    assert await FakeService([]).ingest(str(tmp_path)) == []


async def test_bad_pdf_does_not_stop_the_run(tmp_path: Path) -> None:
    make_pdfs(tmp_path, 3)

    results = await FakeService([OK, BAD_PDF, OK]).ingest(str(tmp_path))

    assert [result.status for result in results] == ["loaded", "failed", "loaded"]
    assert results[1].error_code == "ingestion.unreadable_pdf"


@pytest.mark.parametrize(
    "outcomes",
    [[UNAVAILABLE, OK], [BUSY, OK], [TIMEOUT, TIMEOUT, TIMEOUT, OK]],
    ids=["database unavailable", "database busy", "3 timeouts in a row"],
)
async def test_run_stops(tmp_path: Path, outcomes: list[AppError | None]) -> None:
    make_pdfs(tmp_path, len(outcomes))
    service = FakeService(outcomes)

    with pytest.raises(AppError):
        await service.ingest(str(tmp_path))

    assert len(list(service.outcomes)) == 1  # the last file was never started


async def test_success_resets_the_timeout_counter(tmp_path: Path) -> None:
    make_pdfs(tmp_path, 5)

    results = await FakeService([TIMEOUT, TIMEOUT, OK, TIMEOUT, OK]).ingest(str(tmp_path))

    assert len(results) == 5
