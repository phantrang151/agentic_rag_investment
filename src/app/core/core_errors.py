from dataclasses import dataclass


# these classes are not changed after creation
# so we can make them frozen dataclasses to prevent accidental mutation
@dataclass(frozen=True)
class ErrorCategory:
    name: str
    http_status: int


VALIDATION = ErrorCategory("validation", 400)
UNAUTHENTICATED = ErrorCategory("unauthenticated", 401)
FORBIDDEN = ErrorCategory("forbidden", 403)
NOT_FOUND = ErrorCategory("not_found", 404)
CONFLICT = ErrorCategory("conflict", 409)
RATE_LIMITED = ErrorCategory("rate_limited", 429)
INTERNAL = ErrorCategory("internal", 500)
DEPENDENCY_UNAVAILABLE = ErrorCategory("dependency_unavailable", 503)
DEPENDENCY_TIMEOUT = ErrorCategory("dependency_timeout", 504)


@dataclass(frozen=True)
class ErrorDef:
    code: str
    category: ErrorCategory
    retryable: bool = False


INTERNAL_ERROR = ErrorDef("internal.unexpected", INTERNAL)


class AppError(Exception):
    def __init__(self, definition: ErrorDef, message: str, details: dict[str, str] | None = None):
        super().__init__(message)  # for exception test
        self.definition = definition
        self.message = message  # store the message as separate attribute
        self.details = details

    @property
    def code(self) -> str:
        return self.definition.code

    @property
    def category(self) -> ErrorCategory:
        return self.definition.category

    @property
    def retryable(self) -> bool:
        return self.definition.retryable
