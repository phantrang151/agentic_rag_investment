from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from app.core.ids import ExecutionId, RequestId, RunId, ThreadId, UserId


@dataclass(frozen=True)
class RequestContext:
    request_id: RequestId | None = None
    user_id: UserId | None = None
    execution_id: ExecutionId | None = None
    thread_id: ThreadId | None = None
    run_id: RunId | None = None


_EMPTY = RequestContext()
_context: ContextVar[RequestContext] = ContextVar("request_context", default=_EMPTY)


def current_context() -> RequestContext:
    return _context.get()


@contextmanager
def bind_context(context: RequestContext) -> Iterator[None]:
    token = _context.set(context)
    try:
        yield
    finally:
        _context.reset(token)
