from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import psycopg
from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool, PoolTimeout

from app.core.core_errors import AppError
from app.core.settings import DatabaseSettings
from app.persistence.errors import DATABASE_UNAVAILABLE, translate

IDLE_IN_TRANSACTION_MS = 60_000


class DatabaseClient:
    def __init__(self, settings: DatabaseSettings) -> None:
        self._settings = settings
        self._pool = AsyncConnectionPool(
            conninfo=settings.url.get_secret_value(),
            min_size=settings.pool_min,
            max_size=settings.pool_max,
            timeout=settings.acquire_timeout_s,  # wait for a free connection
            kwargs={"connect_timeout": settings.connect_timeout_s},  # reach PostgreSQL
            # there is no () as we hand over the function itself, not the result of calling it
            configure=self._set_limits,
            open=False,  # connect only when open() is called
        )

    async def open(self) -> None:
        try:
            await self._pool.open(wait=True, timeout=10)
        except PoolTimeout as error:
            raise AppError(DATABASE_UNAVAILABLE, "Could not connect at startup") from error

    async def close(self) -> None:
        await self._pool.close()

    @asynccontextmanager
    # @asynccontextmanager is what lets you use your own function with async with
    # borrows one connection from the pool, lets you use it,
    # then ends the transaction and returns the connection.
    # yield conn hands the connection to your block and pauses there until your block ends
    async def connection(self) -> AsyncIterator[AsyncConnection]:
        try:
            async with self._pool.connection() as conn:
                yield conn
        except psycopg.Error as error:
            app_error = translate(error)
            if app_error is None:
                raise
            raise app_error from error

    async def _set_limits(self, conn: AsyncConnection) -> None:
        limits = {
            "statement_timeout": self._settings.statement_timeout_ms,
            "lock_timeout": self._settings.lock_timeout_ms,
            "idle_in_transaction_session_timeout": IDLE_IN_TRANSACTION_MS,
        }
        for name, value in limits.items():
            await conn.execute("select set_config(%s, %s, false)", (name, str(value)))
        await conn.commit()
