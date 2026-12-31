from typing import Any

from app.ingestion.tools.embedder import Embedder
from helpers import FakeModel


def make_embedder(model: Any) -> Embedder:  # Any: the fake is not a SentenceTransformer
    return Embedder(model)


def test_one_vector_for_each_text() -> None:
    vectors = make_embedder(FakeModel()).embed(["first", "second"])

    assert len(vectors) == 2
    assert len(vectors[0]) == 384
    assert isinstance(vectors[0], list)  # not a numpy array


def test_vectors_are_normalised() -> None:
    model = FakeModel()

    make_embedder(model).embed(["text"])

    assert model.options["normalize_embeddings"] is True
