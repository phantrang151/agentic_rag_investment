from typing import NewType
from uuid import UUID

import uuid6

RequestId = NewType("RequestId", UUID)
UserId = NewType("UserId", UUID)
ExecutionId = NewType("ExecutionId", UUID)
ThreadId = NewType("ThreadId", UUID)
RunId = NewType("RunId", UUID)
DocumentId = NewType("DocumentId", UUID)


def new_request_id() -> RequestId:
    return RequestId(uuid6.uuid7())


def new_execution_id() -> ExecutionId:
    return ExecutionId(uuid6.uuid7())


def new_thread_id() -> ThreadId:
    return ThreadId(uuid6.uuid7())


def new_run_id() -> RunId:
    return RunId(uuid6.uuid7())


def new_document_id() -> DocumentId:
    return DocumentId(uuid6.uuid7())


def parse_request_id(value: str | None) -> RequestId | None:
    if not value:
        return None
    else:
        try:
            return RequestId(UUID(value))

        except ValueError:
            return None
