import logging

import torch
from langchain_text_splitters import (
    CharacterTextSplitter,
    RecursiveCharacterTextSplitter,
    TextSplitter,
)
from sentence_transformers import SentenceTransformer

from app.core.settings import IngestionSettings
from app.ingestion.ingestion_models import LoadMethod
from app.ingestion.ingestion_service import IngestionService
from app.ingestion.tools.embedder import Embedder
from app.ingestion.tools.page_chunker import Chunker
from app.persistence.client import DatabaseClient

logger = logging.getLogger(__name__)


def create_splitter(ing_set: IngestionSettings) -> TextSplitter:
    if ing_set.splitter == "line":
        return CharacterTextSplitter(
            separator="\n", chunk_size=ing_set.chunk_size, chunk_overlap=ing_set.chunk_overlap
        )
    else:
        return RecursiveCharacterTextSplitter(
            chunk_size=ing_set.chunk_size, chunk_overlap=ing_set.chunk_overlap
        )


def create_model(ing_set: IngestionSettings) -> SentenceTransformer:
    return SentenceTransformer(ing_set.embedding_model, model_kwargs={"dtype": torch.float32})


def create_ingestion_service(
    ing_set: IngestionSettings,
    db_client: DatabaseClient,
) -> "IngestionService":
    splitter = create_splitter(ing_set)
    model = create_model(ing_set)
    chunker = Chunker(splitter)
    embedder = Embedder(model)
    load_method = LoadMethod(
        ing_set.splitter, ing_set.chunk_size, ing_set.chunk_overlap, ing_set.embedding_model
    )
    return IngestionService(chunker, embedder, db_client, load_method)
