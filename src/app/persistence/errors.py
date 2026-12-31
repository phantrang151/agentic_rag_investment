import psycopg
from psycopg.errors import LockNotAvailable, QueryCanceled, UniqueViolation
from psycopg_pool import PoolTimeout

from app.core.core_errors import (
    CONFLICT,
    DEPENDENCY_TIMEOUT,
    DEPENDENCY_UNAVAILABLE,
    AppError,
    ErrorDef,
)

DATABASE_UNAVAILABLE = ErrorDef("database.unavailable", DEPENDENCY_UNAVAILABLE, retryable=True)
DATABASE_BUSY = ErrorDef("database.busy", DEPENDENCY_UNAVAILABLE)
DATABASE_TIMEOUT = ErrorDef("database.timeout", DEPENDENCY_TIMEOUT)
DATABASE_DUPLICATE = ErrorDef("database.duplicate", CONFLICT)
EXECUTION_ALREADY_FINISHED = ErrorDef("execution.already_finished", CONFLICT)
EXECUTION_INTERRUPTED_CODE = "execution.interrupted"


def translate(error: psycopg.Error) -> AppError | None:
    # OperationalError must come last: PoolTimeout, QueryCanceled and
    # LockNotAvailable are also kinds of OperationalError
    if isinstance(error, PoolTimeout):
        return AppError(DATABASE_BUSY, "No database connection is free")
    if isinstance(error, QueryCanceled | LockNotAvailable):
        return AppError(DATABASE_TIMEOUT, "The database took too long")
    if isinstance(error, UniqueViolation):
        return AppError(DATABASE_DUPLICATE, "This record already exists")
    if isinstance(error, psycopg.OperationalError):
        return AppError(DATABASE_UNAVAILABLE, "The database is not available")
    return None  # not a problem we planned for
