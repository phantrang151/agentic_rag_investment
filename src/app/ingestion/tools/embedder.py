import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # only for mypy: the library is not installed on GitHub
    from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class Embedder:
    def __init__(self, model: "SentenceTransformer"):
        self.embedding_model = model

    def embed(self, texts: list[str]) -> list[list[float]]:
        sentence_embeddings = self.embedding_model.encode(
            texts, batch_size=32, normalize_embeddings=True
        )
        vectors: list[list[float]] = sentence_embeddings.tolist()
        return vectors

    @classmethod
    def load_model(cls, model_name: str) -> "SentenceTransformer":
        # imported here: large, slow, and not installed on GitHub
        import torch
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer(model_name, model_kwargs={"dtype": torch.float32})
