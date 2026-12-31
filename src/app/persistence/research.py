from datetime import timedelta

from psycopg import AsyncConnection

from app.core.core_errors import AppError
from app.core.ids import ExecutionId, UserId
from app.persistence.errors import EXECUTION_ALREADY_FINISHED, EXECUTION_INTERRUPTED_CODE
from app.research.models import ResearchResult


class ResearchRepository:
    def __init__(self, conn: AsyncConnection) -> None:
        self._conn = conn

    async def start(self, execution_id: ExecutionId, user_id: UserId, question: str) -> None:
        # record that a question has arrived, before any work starts.
        await self._conn.execute(
            "insert into rag.research_executions (id, user_id, question) values (%s, %s, %s)",
            (execution_id, user_id, question),
        )

    async def _is_saved(self, execution_id: ExecutionId, result: ResearchResult) -> bool:
        # Is this exact result already in the database?
        cursor = await self._conn.execute(
            "select status, answer, error_code from rag.research_executions where id = %s",
            (execution_id,),
        )
        row = await cursor.fetchone()
        return row == (result.status, result.answer, result.error_code)

    async def finish(self, execution_id: ExecutionId, result: ResearchResult) -> None:
        # save the outcome of a question: the status, the answer and its evidence.
        # It does this only if the question is still running
        cursor = await self._conn.execute(
            "update rag.research_executions "
            "set status = %s, answer = %s, error_code = %s, finished_at = now() "
            "where id = %s and status = 'running'",
            (result.status, result.answer, result.error_code, execution_id),
        )
        if cursor.rowcount == 0:
            if await self._is_saved(execution_id, result):
                return  # an earlier attempt already saved it
            raise AppError(EXECUTION_ALREADY_FINISHED, "This execution is not running")

        for position, citation in enumerate(result.citations, start=1):
            await self._conn.execute(
                "insert into rag.citations "
                "(execution_id, position, document_id, page_no, excerpt) "
                "values (%s, %s, %s, %s, %s)",
                (
                    execution_id,
                    position,
                    citation.document_id,
                    citation.page_no,
                    citation.excerpt,
                ),
            )

        for position, item in enumerate(result.failed_items, start=1):
            await self._conn.execute(
                "insert into rag.failed_items (execution_id, position, step, error_code) "
                "values (%s, %s, %s, %s)",
                (execution_id, position, item.step, item.error_code),
            )

    async def fail_interrupted(self, older_than: timedelta) -> int:
        # find questions that were started but never finished, and mark them as failed
        cursor = await self._conn.execute(
            "update rag.research_executions "
            "set status = 'failed', error_code = %s, finished_at = now() "
            "where status = 'running' and started_at < now() - %s",
            (EXECUTION_INTERRUPTED_CODE, older_than),
        )
        return cursor.rowcount
