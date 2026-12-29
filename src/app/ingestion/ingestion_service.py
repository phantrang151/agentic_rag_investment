import logging
from pathlib import Path

from app.ingestion.embedder import Embedder
from app.ingestion.models import IngestionResult
from app.ingestion.page_chunker import Chunker
from app.ingestion.parser import PdfParser

logger = logging.getLogger(__name__)


class IngestionService:
    def __init__(self, chunker: Chunker, embedder: Embedder):
        self.chunker = chunker
        self.embedder = embedder

    def ingest(self, folder_path_str: str) -> list[IngestionResult]:
        folder_path = Path(folder_path_str)
        results: list[IngestionResult] = []
        try:
            for pdf_file in folder_path.glob("*.pdf"):
                # check if the file has been processed before
                # need to read the database - to implement later
                page_list = PdfParser.parse(pdf_file)
                chunk_list = self.chunker.split(page_list)
                _embeddings_list = self.embedder.embed([chunk.text for chunk in chunk_list])

                # store the embeddings in the database - to implement later

                results.append(
                    IngestionResult(
                        doc_name=pdf_file.stem,
                        status="loaded",
                        page_count=len(page_list),
                        chunk_count=len(chunk_list),
                        error_code="",
                    )
                )

        except Exception as e:
            results.append(
                IngestionResult(
                    doc_name=pdf_file.stem,
                    status="failed",
                    page_count=0,
                    chunk_count=0,
                    error_code=str(e),
                )
            )

        return results
