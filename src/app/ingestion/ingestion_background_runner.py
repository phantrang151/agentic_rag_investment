import asyncio
import logging
from contextlib import suppress
from typing import TYPE_CHECKING, Any

from app.core.core_errors import INTERNAL_ERROR, AppError
from app.core.ids import RunId, new_run_id
from app.core.resilience import retry
from app.core.settings import IngestionSettings
from app.ingestion.ingestion_errors import INGESTION_INTERRUPTED_CODE, INGESTION_RUNNING
from app.ingestion.ingestion_models import IngestionResult
from app.persistence.client import DatabaseClient
from app.persistence.errors import DATABASE_DUPLICATE
from app.persistence.unit_of_work import unit_of_work

if TYPE_CHECKING:  # only for mypy: at run time this import would load PyTorch
    from app.ingestion.ingestion_service import IngestionService

logger = logging.getLogger(__name__)


class IngestionRunner:
    """Runs the ingestion in the background and stores the outcome."""

    def __init__(self, settings: IngestionSettings, db: DatabaseClient) -> None:
        self._settings = settings
        self._db = db
        self._service: IngestionService | None = None
        self._task: asyncio.Task[None] | None = None

    async def open(self) -> None:
        async with unit_of_work(self._db) as uow:  # no active run survives a restart
            stopped = await uow.ingestion_runs.stop_interrupted(INGESTION_INTERRUPTED_CODE)
        if stopped:
            logger.warning("%s interrupted ingestion run closed", stopped)

    async def close(self) -> None:
        if self._task is not None:
            self._task.cancel()
            with suppress(asyncio.CancelledError):
                await self._task

    async def start(self) -> RunId:
        run_id = new_run_id()
        try:
            async with unit_of_work(self._db) as uow:
                await uow.ingestion_runs.start(run_id)
        except AppError as error:
            if error.definition is DATABASE_DUPLICATE:
                raise AppError(INGESTION_RUNNING, "An ingestion is already running") from error
            raise
        self._task = asyncio.create_task(self._run(run_id))  # do not wait for it
        return run_id

    async def latest(self) -> list[dict[str, Any]]:
        return await retry(self._latest)

    async def _latest(self) -> list[dict[str, Any]]:
        async with unit_of_work(self._db) as uow:
            return await uow.ingestion_runs.latest()

    async def _run(self, run_id: RunId) -> None:
        results: list[IngestionResult] = []
        error_code: str | None = None
        try:
            service = await self._get_service()
            results = await service.ingest(self._settings.pdf_folder)
        except AppError as error:
            logger.error("ingestion stopped: %s", error.code, exc_info=error)
            error_code = error.code
        except Exception:  # nobody waits for this task, so this is the last place to report it
            logger.exception("ingestion stopped by an unexpected error")
            error_code = INTERNAL_ERROR.code

        failed = sum(result.status == "failed" for result in results)
        if failed:
            logger.error("%s of %s files failed", failed, len(results))
        elif not results and error_code is None:
            logger.warning("no PDF files found in %s", self._settings.pdf_folder)

        try:
            await retry(lambda: self._finish(run_id, results, error_code))
        except AppError as error:
            logger.error("the outcome of run %s could not be saved: %s", run_id, error.code)

    async def _finish(
        self, run_id: RunId, results: list[IngestionResult], error_code: str | None
    ) -> None:
        async with unit_of_work(self._db) as uow:
            await uow.ingestion_runs.finish(run_id, results, error_code)

    async def _get_service(self) -> "IngestionService":
        if self._service is None:
            # imported here, because the factory loads PyTorch, which is slow
            from app.ingestion.ingestion_service_factory import create_ingestion_service

            self._service = await asyncio.to_thread(
                create_ingestion_service, self._settings, self._db
            )
        return self._service
