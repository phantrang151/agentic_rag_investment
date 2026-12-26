from psycopg import AsyncConnection

from app.core.ids import ExecutionId, UserId


class ResearchRepository:
    def __init__(self, conn: AsyncConnection) -> None:
        self._conn = conn

    async def start(self, execution_id: ExecutionId, user_id: UserId, question: str) -> None:
        await self._conn.execute(
            "insert into rag.research_executions (id, user_id, question) values (%s, %s, %s)",
            (execution_id, user_id, question),
        )
