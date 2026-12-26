from app.core.errors import (
    CONFLICT,
    DEPENDENCY_TIMEOUT,
    DEPENDENCY_UNAVAILABLE,
    ErrorDef,
)

DATABASE_UNAVAILABLE = ErrorDef("database.unavailable", DEPENDENCY_UNAVAILABLE, retryable=True)
DATABASE_BUSY = ErrorDef("database.busy", DEPENDENCY_UNAVAILABLE)
DATABASE_TIMEOUT = ErrorDef("database.timeout", DEPENDENCY_TIMEOUT)
DATABASE_DUPLICATE = ErrorDef("database.duplicate", CONFLICT)
