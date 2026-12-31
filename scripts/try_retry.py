import asyncio
import logging

from app.core.core_errors import AppError, ErrorDef
from app.core.resilience import retry
from app.persistence.errors import DATABASE_TIMEOUT, DATABASE_UNAVAILABLE


async def run(title: str, failures: int, definition: ErrorDef) -> None:
    calls = 0

    async def action() -> str:
        nonlocal calls
        calls += 1
        if calls <= failures:
            raise AppError(definition, "Simulated failure")
        return "saved"

    print(title)
    try:
        print("  result:", await retry(action), "| calls:", calls)
    except AppError as error:
        print("  gave up:", error.code, "| calls:", calls)


async def main() -> None:
    await run("1. fails twice, then works", 2, DATABASE_UNAVAILABLE)
    await run("2. always fails", 99, DATABASE_UNAVAILABLE)
    await run("3. not retryable", 99, DATABASE_TIMEOUT)


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING, format="  log: %(message)s")
    asyncio.run(main())
