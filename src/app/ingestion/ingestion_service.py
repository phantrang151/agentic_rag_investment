import asyncio
import hashlib
import logging
from pathlib import Path

from app.core.core_errors import DEPENDENCY_UNAVAILABLE, AppError
from app.core.ids import new_document_id
from app.core.resilience import retry
from app.ingestion.ingestion_models import Chunk, Document, IngestionResult, LoadMethod, Page
from app.ingestion.tools.embedder import Embedder
from app.ingestion.tools.page_chunker import Chunker
from app.ingestion.tools.parser import PdfParser
from app.persistence.client import DatabaseClient
from app.persistence.errors import DATABASE_TIMEOUT
from app.persistence.unit_of_work import unit_of_work

logger = logging.getLogger(__name__)
MAX_TIMEOUTS_IN_A_ROW = 3


class IngestionService:
    def __init__(
        self,
        chunker: Chunker,
        embedder: Embedder,
        db_client: DatabaseClient,
        load_method: LoadMethod,
    ):
        self.chunker = chunker
        self.embedder = embedder
        self.db_client = db_client
        self.load_method = load_method

    async def ingest(self, folder_path_str: str) -> list[IngestionResult]:
        pdf_files = self._find_pdfs(folder_path_str)
        logger.info("%s PDF files found in %s", len(pdf_files), folder_path_str)
        results: list[IngestionResult] = []
        timeouts_in_a_row = 0
        for pdf_file in pdf_files:
            try:
                result = await self._ingest_file(pdf_file)
                timeouts_in_a_row = 0  # the database works again, reset
            except AppError as error:
                logger.warning("%s failed: %s", pdf_file.name, error)
                if error.definition is DATABASE_TIMEOUT:
                    timeouts_in_a_row += 1

                # circuit breaker to stop the process when db not available
                if (
                    error.category is DEPENDENCY_UNAVAILABLE
                    or timeouts_in_a_row == MAX_TIMEOUTS_IN_A_ROW
                ):
                    raise  # the database has a problem: stop the run

                result = IngestionResult(pdf_file.stem, "failed", error_code=error.code)

            # still log the results regardless of failure or success
            logger.info("%s: %s", result.doc_name, result.status)
            results.append(result)
        return results

    def _create_doc(self, pdf_file: Path, page_count: int) -> Document:
        return Document(
            id=new_document_id(),
            doc_name=pdf_file.stem,
            content_hash=hashlib.sha256(pdf_file.read_bytes()).hexdigest(),
            page_count=page_count,
            splitter=self.load_method.splitter,
            chunk_size=self.load_method.chunk_size,
            chunk_overlap=self.load_method.chunk_overlap,
            embedding_model=self.load_method.embedding_model,
        )

    async def _save(
        self,
        doc: Document,
        page_list: list[Page],
        chunk_list: list[Chunk],
        embeddings_list: list[list[float]],
    ) -> None:
        async with unit_of_work(self.db_client) as uow:
            await uow.documents.insert_doc(doc)
            await uow.documents.insert_pages(doc.id, page_list)
            await uow.documents.insert_chunks(doc.id, chunk_list, embeddings_list)

    async def _ingest_file(self, pdf_file: Path) -> IngestionResult:
        doc_name = pdf_file.stem
        if await retry(lambda: self._exists(doc_name)):
            return IngestionResult(doc_name, "skipped")

        # slow work, no database, so pass the work to threads
        page_list = await asyncio.to_thread(PdfParser.parse, pdf_file)
        doc = self._create_doc(pdf_file, len(page_list))
        chunk_list = self.chunker.split(page_list)
        texts = [chunk.text for chunk in chunk_list]
        embeddings_list = await asyncio.to_thread(self.embedder.embed, texts)

        # retry got no argument so we use lambda to pass the values
        await retry(lambda: self._save(doc, page_list, chunk_list, embeddings_list))
        return IngestionResult(doc_name, "loaded", len(page_list), len(chunk_list))

    async def _exists(self, doc_name: str) -> bool:
        async with unit_of_work(self.db_client) as uow:
            return await uow.documents.exists(doc_name)

    def _find_pdfs(self, folder_path_str: str) -> list[Path]:
        return sorted(Path(folder_path_str).glob("*.pdf"))
