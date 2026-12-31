from psycopg import AsyncConnection

from app.core.ids import DocumentId
from app.ingestion.ingestion_models import Chunk, Document, Page


class DocumentRepository:
    def __init__(self, conn: AsyncConnection) -> None:
        self._conn = conn

    async def exists(self, doc_name: str) -> bool:
        cursor = await self._conn.execute(
            "select 1 from rag.documents where doc_name = %s", (doc_name,)
        )
        row = await cursor.fetchone()
        return row is not None

    async def insert_doc(self, doc: Document) -> None:
        await self._conn.execute(
            "insert into rag.documents "
            "(id, doc_name, content_hash, page_count, "
            "splitter, chunk_size, chunk_overlap, embedding_model) "
            "values (%s, %s, %s, %s, %s, %s, %s, %s)",
            (
                doc.id,
                doc.doc_name,
                doc.content_hash,
                doc.page_count,
                doc.splitter,
                doc.chunk_size,
                doc.chunk_overlap,
                doc.embedding_model,
            ),
        )

    async def insert_pages(self, document_id: DocumentId, pages: list[Page]) -> None:
        async with self._conn.cursor() as cursor:
            await cursor.executemany(
                "insert into rag.pages (document_id, page_no, title, text) values (%s, %s, %s, %s)",
                [(document_id, page.page_no, page.title, page.text) for page in pages],
            )

    async def insert_chunks(
        self, document_id: DocumentId, chunks: list[Chunk], vectors: list[list[float]]
    ) -> None:
        async with self._conn.cursor() as cursor:
            await cursor.executemany(
                "insert into rag.chunks (document_id, page_no, position, text, embedding) "
                "values (%s, %s, %s, %s, %s)",
                [
                    (document_id, chunk.page_no, chunk.position, chunk.text, vector)
                    for chunk, vector in zip(chunks, vectors, strict=True)
                ],
            )
