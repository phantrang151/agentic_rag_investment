import time
from pathlib import Path

from app.core.settings import load_settings
from app.ingestion.ingestion_service_factory import create_model, create_splitter
from app.ingestion.tools.embedder import Embedder
from app.ingestion.tools.page_chunker import Chunker
from app.ingestion.tools.parser import PdfParser

settings = load_settings().ingestion

pages = PdfParser().parse(Path("data/pdfs/AMD_2022_10K.pdf"))
chunks = Chunker(create_splitter(settings)).split(pages)

embedder = Embedder(create_model(settings))
vectors = embedder.embed([chunk.text for chunk in chunks[:32]])  # only 32 for the first test

print(len(chunks), len(vectors), len(vectors[0]))

texts = [chunk.text for chunk in chunks]

start = time.perf_counter()
embedder.embed(texts)
print(f"{len(texts)} chunks: {time.perf_counter() - start:.0f} s")
