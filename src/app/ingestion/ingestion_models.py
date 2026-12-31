from dataclasses import dataclass
from typing import Literal

from app.core.ids import DocumentId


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
class Document:
    id: DocumentId
    doc_name: str
    content_hash: str
    page_count: int
    splitter: str
    chunk_size: int
    chunk_overlap: int
    embedding_model: str


@dataclass(frozen=True)
class LoadMethod:  # how the filings are loaded
    splitter: str
    chunk_size: int
    chunk_overlap: int
    embedding_model: str


@dataclass(frozen=True)
class IngestionResult:
    doc_name: str
    status: Literal["loaded", "skipped", "failed"]
    page_count: int = 0
    chunk_count: int = 0
    error_code: str | None = None  # only for "failed"
