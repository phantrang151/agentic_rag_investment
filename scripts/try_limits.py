import asyncio
import time

from psycopg.errors import QueryCanceled

from app.core.settings import load_settings
from app.persistence.client import DatabaseClient


async def main() -> None:
    db = DatabaseClient(load_settings().database)
    await db.open()
    try:
        async with db.connection() as conn:
            for name in (
                "statement_timeout",
                "lock_timeout",
                "idle_in_transaction_session_timeout",
            ):
                cursor = await conn.execute("select current_setting(%s)", (name,))
                print(name, "=", await cursor.fetchone())

        start = time.perf_counter()
        try:
            async with db.connection() as conn:
                await conn.execute("select pg_sleep(10)")  # a query that takes 10 seconds
        except QueryCanceled as error:
            seconds = time.perf_counter() - start
            print(f"stopped after {seconds:.1f} s: {error} (code {error.sqlstate})")
    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
