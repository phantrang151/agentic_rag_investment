from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from psycopg import AsyncConnection

from app.persistence.client import DatabaseClient
from app.persistence.research import ResearchRepository
from app.persistence.users import UserRepository


class UnitOfWork:
    def __init__(self, conn: AsyncConnection) -> None:
        self.users = UserRepository(conn)
        self.research = ResearchRepository(conn)


@asynccontextmanager
async def unit_of_work(db: DatabaseClient) -> AsyncIterator[UnitOfWork]:
    async with db.connection() as conn:
        yield UnitOfWork(conn)
