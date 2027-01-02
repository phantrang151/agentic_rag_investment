from dataclasses import dataclass

from app.core.ids import DocumentId


@dataclass(frozen=True)
class RetrievedChunk:
    document_id: DocumentId
    page_no: int
    score: float


@dataclass(frozen=True)
class RetrievedPage:
    doc_name: str
    page_no: int
    title: str
    text: str
    score: float
