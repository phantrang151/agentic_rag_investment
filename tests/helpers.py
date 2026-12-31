from pathlib import Path
from typing import Any

import numpy as np
import pymupdf


class FakeModel:
    """Replaces the embedding model: fast, free, and always the same vectors."""

    def __init__(self) -> None:
        self.size = 384  # like the real model
        self.options: dict[str, Any] = {}  # how encode() was called

    def encode(self, texts: list[str], **options: Any) -> "np.ndarray[Any, Any]":
        self.options = options
        return np.ones((len(texts), self.size))


def make_pdf(path: Path, *pages: list[tuple[int, int, str]]) -> Path:
    """Writes a small PDF. Each page is a list of (x, y, text)."""
    with pymupdf.open() as pdf:
        for texts in pages:
            page = pdf.new_page()
            for x, y, text in texts:
                page.insert_text((x, y), text)
        pdf.save(path)
    return path
