from enum import StrEnum

from attr import dataclass


class ErrorCategory(StrEnum):
    VALIDATION = "validation"
    UNAUTHENTICATED = "unauthenticated"
    FORBIDDEN = "forbidden"
    NOT_FOUND = "not_found"
    CONFLICT = "conflict"
    RATE_LIMITED = "rate_limited"
    DEPENDENCY_UNAVAILABLE = "dependency_unavailable"
    DEPENDENCY_TIMEOUT = "dependency_timeout"
    INTERNAL = "internal"


@dataclass(frozen=True)
class ErrorDef:
    category: ErrorCategory
    code: str
    retryable: bool = False


class AppError(Exception):
    def __init__(self, definition: ErrorDef, message: str, details: dict[str, str] | None = None):
        self.definition = definition
        self.message = message
        self.details = details
        super().__init__(f"{message}")

    @property
    def code(self) -> str:
        return self.definition.code

    @property
    def category(self) -> ErrorCategory:
        return self.definition.category

    @property
    def retryable(self) -> bool:
        return self.definition.retryable
