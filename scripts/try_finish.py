import asyncio

import psycopg

from app.core.core_errors import AppError
from app.core.ids import DocumentId, ExecutionId, new_document_id, new_execution_id
from app.core.settings import load_settings
from app.persistence.client import DatabaseClient
from app.persistence.unit_of_work import unit_of_work
from app.research.models import Citation, ResearchResult


async def add_test_document(db: DatabaseClient) -> DocumentId:
    async with db.connection() as conn:
        await conn.execute(
            "insert into rag.companies (id, name) values (%s, 'Test Company') "
            "on conflict (name) do nothing",
            (new_document_id(),),
        )
        await conn.execute(
            "insert into rag.documents "
            "(id, company_id, doc_name, doc_type, doc_period, content_hash, page_count) "
            "select %s, id, 'TEST_2018_10K', '10k', 2018, 'test', 100 "
            "from rag.companies where name = 'Test Company' "
            "on conflict (doc_name) do nothing",
            (new_document_id(),),
        )
        cursor = await conn.execute("select id from rag.documents where doc_name = 'TEST_2018_10K'")
        row = await cursor.fetchone()
        assert row is not None
        return DocumentId(row[0])


async def start(db: DatabaseClient) -> ExecutionId:
    execution_id = new_execution_id()
    async with unit_of_work(db) as uow:
        user_id = await uow.users.get_or_create("trang")
        await uow.research.start(execution_id, user_id, "Test question")
    return execution_id


async def finish(db: DatabaseClient, execution_id: ExecutionId, result: ResearchResult) -> None:
    async with unit_of_work(db) as uow:
        await uow.research.finish(execution_id, result)


async def show(db: DatabaseClient, execution_id: ExecutionId) -> None:
    async with db.connection() as conn:
        cursor = await conn.execute(
            "select status, answer, "
            "(select count(*) from rag.citations where execution_id = e.id) "
            "from rag.research_executions e where id = %s",
            (execution_id,),
        )
        print("   status, answer, citations:", await cursor.fetchone())


async def main() -> None:
    db = DatabaseClient(load_settings().database)
    await db.open()
    try:
        document_id = await add_test_document(db)
        good = Citation(document_id, page_no=60, excerpt="Purchases of property...")
        bad = Citation(document_id, page_no=0, excerpt="Pages start at 1")

        print("1. normal save")
        first = await start(db)
        result = ResearchResult("succeeded", "$1,577 million", (good,))
        await finish(db, first, result)
        await show(db, first)

        print("2. finish the same execution again")
        try:
            await finish(db, first, result)
        except AppError as error:
            print("  ", error.code)

        print("3. the second citation is invalid")
        second = await start(db)
        try:
            await finish(db, second, ResearchResult("succeeded", "An answer", (good, bad)))
        except psycopg.Error as error:
            print("  ", type(error).__name__)
        await show(db, second)
    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
