import logging

from langchain_text_splitters import TextSplitter

from app.ingestion.ingestion_models import Chunk, Page

logger = logging.getLogger(__name__)


class Chunker:
    def __init__(self, splitter: TextSplitter):
        self._split_tool = splitter

    def split(self, pages: list[Page]) -> list[Chunk]:
        chunk_list: list[Chunk] = []
        for page in pages:
            text = page.text
            if not text:
                logger.warning(f"Page {page.page_no} has no text, skipping")
                continue
            else:
                chunk_texts = self._split_tool.split_text(text)
                new_chunks = [
                    Chunk(page_no=page.page_no, position=i, text=chunk_text)
                    for i, chunk_text in enumerate(chunk_texts, start=1)
                ]
                chunk_list.extend(new_chunks)
        return chunk_list
