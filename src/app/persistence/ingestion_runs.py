from collections import Counter
from dataclasses import asdict
from typing import Any

from psycopg import AsyncConnection
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from app.core.ids import RunId
from app.ingestion.ingestion_models import IngestionResult


class IngestionRunRepository:
    def __init__(self, conn: AsyncConnection) -> None:
        self._conn = conn

    async def start(self, run_id: RunId) -> None:
        # the index one_active_ingestion refuses a second active run
        await self._conn.execute("insert into rag.ingestion_runs (id) values (%s)", (run_id,))

    async def finish(
        self, run_id: RunId, results: list[IngestionResult], error_code: str | None = None
    ) -> None:
        counts = Counter(result.status for result in results)
        await self._conn.execute(
            "update rag.ingestion_runs "
            "set status = %s, loaded = %s, skipped = %s, failed = %s, "
            "results = %s, error_code = %s, finished_at = now() "
            "where id = %s and status = 'running'",
            (
                "stopped" if error_code else "finished",
                counts["loaded"],
                counts["skipped"],
                counts["failed"],
                Jsonb([asdict(result) for result in results]),
                error_code,
                run_id,
            ),
        )

    async def stop_interrupted(self, error_code: str) -> int:
        # after a restart, no run can still be active
        cursor = await self._conn.execute(
            "update rag.ingestion_runs "
            "set status = 'stopped', error_code = %s, finished_at = now() "
            "where status = 'running'",
            (error_code,),
        )
        return cursor.rowcount

    async def latest(self, limit: int = 10) -> list[dict[str, Any]]:
        async with self._conn.cursor(row_factory=dict_row) as cursor:
            await cursor.execute(
                "select * from rag.ingestion_runs order by started_at desc limit %s", (limit,)
            )
            return await cursor.fetchall()
