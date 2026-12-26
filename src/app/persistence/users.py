from psycopg import AsyncConnection
from uuid6 import uuid7

from app.core.ids import UserId


class UserRepository:
    def __init__(self, conn: AsyncConnection) -> None:
        self._conn = conn

    async def get_or_create(self, auth_subject: str) -> UserId:
        await self._conn.execute(
            "insert into rag.users (id, auth_subject) values (%s, %s) "
            "on conflict (auth_subject) do nothing",
            (uuid7(), auth_subject),
        )
        cursor = await self._conn.execute(
            "select id from rag.users where auth_subject = %s", (auth_subject,)
        )
        row = await cursor.fetchone()
        assert row is not None  # the insert above guarantees that the user exists
        return UserId(row[0])
