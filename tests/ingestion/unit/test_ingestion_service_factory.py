from typing import Any

import pytest
from langchain_text_splitters import CharacterTextSplitter, RecursiveCharacterTextSplitter

from app.core.settings import IngestionSettings
from app.ingestion.ingestion_models import LoadMethod, Page
from app.ingestion.ingestion_service_factory import create_ingestion_service, create_splitter
from helpers import FakeModel


@pytest.mark.parametrize(
    ("name", "expected"),
    [("recursive", RecursiveCharacterTextSplitter), ("line", CharacterTextSplitter)],
)
def test_setting_decides_the_splitter(name: Any, expected: type) -> None:
    assert type(create_splitter(IngestionSettings(splitter=name))) is expected


def test_settings_arrive_in_the_service(fake_model: FakeModel) -> None:
    settings = IngestionSettings(
        splitter="recursive", chunk_size=100, chunk_overlap=20, embedding_model="some-model"
    )
    no_database: Any = None  # nothing is saved in this test

    service = create_ingestion_service(settings, no_database)

    chunks = service.chunker.split([Page(1, "", "word " * 100)])
    assert max(len(chunk.text) for chunk in chunks) <= 100
    model: Any = service.embedder.embedding_model  # Any: mypy expects the real model here
    assert model is fake_model
    assert service.load_method == LoadMethod("recursive", 100, 20, "some-model")
