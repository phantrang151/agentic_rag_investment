import asyncio
from datetime import timedelta

from app.core.core_errors import AppError
from app.core.ids import ExecutionId, new_execution_id
from app.core.settings import load_settings
from app.persistence.client import DatabaseClient
from app.persistence.unit_of_work import unit_of_work
from app.research.models import ResearchResult


async def start(db: DatabaseClient, minutes_ago: int) -> ExecutionId:
    execution_id = new_execution_id()
    async with unit_of_work(db) as uow:
        user_id = await uow.users.get_or_create("trang")
        await uow.research.start(execution_id, user_id, "Test question")
    async with db.connection() as conn:  # pretend that it started earlier
        await conn.execute(
            "update rag.research_executions set started_at = now() - %s where id = %s",
            (timedelta(minutes=minutes_ago), execution_id),
        )
    return execution_id


async def finish(db: DatabaseClient, execution_id: ExecutionId, answer: str) -> str:
    try:
        async with unit_of_work(db) as uow:
            await uow.research.finish(execution_id, ResearchResult("succeeded", answer))
        return "ok"
    except AppError as error:
        return error.code


async def show(db: DatabaseClient, title: str, execution_id: ExecutionId) -> None:
    async with db.connection() as conn:
        cursor = await conn.execute(
            "select status, error_code from rag.research_executions where id = %s",
            (execution_id,),
        )
        print("  ", title, await cursor.fetchone())


async def main() -> None:
    db = DatabaseClient(load_settings().database)
    await db.open()
    try:
        old = await start(db, minutes_ago=6)
        new = await start(db, minutes_ago=1)

        print("1. cleanup")
        async with unit_of_work(db) as uow:
            count = await uow.research.fail_interrupted(timedelta(minutes=5))
        print("   marked as failed:", count)
        await show(db, "started 6 minutes ago:", old)
        await show(db, "started 1 minute ago: ", new)

        print("2. the old one finishes too late:", await finish(db, old, "Late answer"))
        print("3. the new one finishes:         ", await finish(db, new, "Answer"))
        print("4. the same save again (retry):  ", await finish(db, new, "Answer"))
        print("5. a different answer:           ", await finish(db, new, "Other answer"))
    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
