from dataclasses import dataclass
from typing import Literal

from app.core.ids import DocumentId

FinalStatus = Literal["succeeded", "partial", "failed"]


@dataclass(frozen=True)
class Citation:
    document_id: DocumentId
    page_no: int  # counts from 1
    excerpt: str


@dataclass(frozen=True)
class FailedItem:
    step: str
    error_code: str


@dataclass(frozen=True)
class ResearchResult:
    status: FinalStatus
    answer: str | None = None
    citations: tuple[Citation, ...] = ()  # 0 or more citations
    failed_items: tuple[FailedItem, ...] = ()
    error_code: str | None = None
