from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from psycopg import AsyncConnection

from app.persistence.client import DatabaseClient
from app.persistence.documents import DocumentRepository
from app.persistence.ingestion_runs import IngestionRunRepository
from app.persistence.research import ResearchRepository
from app.persistence.users import UserRepository


class UnitOfWork:
    def __init__(self, conn: AsyncConnection) -> None:
        self.users = UserRepository(conn)
        self.research = ResearchRepository(conn)
        self.documents = DocumentRepository(conn)
        self.ingestion_runs = IngestionRunRepository(conn)


@asynccontextmanager
async def unit_of_work(db: DatabaseClient) -> AsyncIterator[UnitOfWork]:
    async with db.connection() as conn:
        yield UnitOfWork(conn)
