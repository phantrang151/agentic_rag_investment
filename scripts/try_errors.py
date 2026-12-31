import asyncio

from app.core.core_errors import AppError
from app.core.settings import load_settings
from app.persistence.client import DatabaseClient


async def main() -> None:
    db = DatabaseClient(load_settings().database)
    await db.open()
    try:
        async with db.connection() as conn:
            await conn.execute("select pg_sleep(10)")
    except AppError as error:
        print("our code: ", error.code)
        print("http:     ", error.category.http_status)
        print("retryable:", error.retryable)
        print("cause:    ", type(error.__cause__).__name__)
    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
