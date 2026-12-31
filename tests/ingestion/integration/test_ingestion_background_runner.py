import asyncio
from pathlib import Path
from typing import Any

import pytest

from app.core.core_errors import AppError
from app.core.ids import new_run_id
from app.core.settings import IngestionSettings
from app.ingestion.ingestion_background_runner import IngestionRunner
from app.ingestion.ingestion_errors import INGESTION_INTERRUPTED_CODE, INGESTION_RUNNING
from app.persistence.client import DatabaseClient
from app.persistence.unit_of_work import unit_of_work
from helpers import FakeModel, make_pdf

pytestmark = pytest.mark.integration


@pytest.fixture
def runner(db: DatabaseClient, fake_model: FakeModel, tmp_path: Path) -> IngestionRunner:
    make_pdf(tmp_path / "AMD_2022_10K.pdf", [(72, 72, "Annual report")])
    return IngestionRunner(IngestionSettings(pdf_folder=str(tmp_path)), db)


async def wait_for_result(runner: IngestionRunner) -> dict[str, Any]:
    for _ in range(100):
        run = (await runner.latest())[0]
        if run["status"] != "running":
            return run
        await asyncio.sleep(0.05)
    pytest.fail("the run did not finish within 5 seconds")


async def leave_a_run_active(db: DatabaseClient) -> None:
    async with unit_of_work(db) as uow:
        await uow.ingestion_runs.start(new_run_id())


async def test_outcome_is_stored(runner: IngestionRunner) -> None:
    run_id = await runner.start()

    run = await wait_for_result(runner)

    assert run["id"] == run_id
    assert (run["status"], run["loaded"]) == ("finished", 1)


async def test_only_one_run_at_a_time(runner: IngestionRunner, db: DatabaseClient) -> None:
    await leave_a_run_active(db)

    with pytest.raises(AppError) as caught:
        await runner.start()

    assert caught.value.definition is INGESTION_RUNNING


async def test_interrupted_run_is_closed_at_the_start(
    runner: IngestionRunner, db: DatabaseClient
) -> None:
    await leave_a_run_active(db)  # as if the server had been switched off

    await runner.open()

    [run] = await runner.latest()
    assert (run["status"], run["error_code"]) == ("stopped", INGESTION_INTERRUPTED_CODE)


async def test_mistake_in_the_code_is_reported(
    runner: IngestionRunner, fake_model: FakeModel
) -> None:
    fake_model.size = 3  # the table needs 384 numbers

    await runner.start()

    run = await wait_for_result(runner)
    assert (run["status"], run["error_code"]) == ("stopped", "internal.unexpected")
