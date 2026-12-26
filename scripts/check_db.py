import asyncio

from app.core.settings import load_settings
from app.persistence.client import DatabaseClient


async def main() -> None:
    db = DatabaseClient(load_settings().database)
    await db.open()
    try:
        async with db.connection() as conn:
            cursor = await conn.execute(
                "select table_name from information_schema.tables "
                "where table_schema = 'rag' order by table_name"
            )
            for row in await cursor.fetchall():
                print(row[0])
    finally:
        await db.close()


if __name__ == "__main__":
    # psycopg can't use the default event loop on Windows, so choose the other one
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
