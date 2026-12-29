from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Page:
    page_no: int
    title: str
    text: str


@dataclass(frozen=True)
class Chunk:
    page_no: int
    position: int
    text: str


@dataclass(frozen=True)
class IngestionResult:
    doc_name: str
    status: Literal["loaded", "skipped", "failed"]
    page_count: int = 0
    chunk_count: int = 0
    error_code: str | None = None  # only for "failed"
