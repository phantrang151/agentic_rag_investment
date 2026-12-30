from dataclasses import dataclass
from pathlib import Path
from statistics import median

import pymupdf

from app.core.core_errors import AppError
from app.ingestion.ingestion_errors import UNREADABLE_PDF
from app.ingestion.ingestion_models import Page

SAME_ROW = 3  # points: words this close in height belong to one row
NEW_PARAGRAPH = 1.6  # a gap larger than 1.6 times the text height starts a paragraph
TITLE_ROWS = 4  # look for the title in the first rows only
TITLE_MAX_LENGTH = 80


@dataclass(frozen=True)
class Word:
    text: str
    left: float
    top: float
    bottom: float

    @property
    def middle(self) -> float:
        return (self.top + self.bottom) / 2


class PdfParser:
    @classmethod
    def parse(cls, path: Path) -> list[Page]:
        try:
            with pymupdf.open(path) as pdf:
                pages = [cls._read_page(number, page) for number, page in enumerate(pdf, start=1)]
        except (pymupdf.FileDataError, pymupdf.FileNotFoundError) as error:
            raise AppError(UNREADABLE_PDF, f"Cannot open {path.name}") from error

        if not any(page.text for page in pages):  # for example a scanned document
            raise AppError(UNREADABLE_PDF, f"No text found in {path.name}")
        return pages

    @classmethod
    def _read_page(cls, number: int, page: pymupdf.Page) -> Page:
        words = [Word(w[4], left=w[0], top=w[1], bottom=w[3]) for w in page.get_text("words")]
        rows = cls._rebuild_rows(words)
        return Page(page_no=number, title=cls._find_title(rows), text=cls._to_text(rows))

    @classmethod
    def _rebuild_rows(cls, words: list[Word]) -> list[list[Word]]:
        rows: list[list[Word]] = []
        for word in sorted(words, key=lambda w: (w.middle, w.left)):  # top to bottom
            if rows and word.middle - rows[-1][0].middle <= SAME_ROW:
                rows[-1].append(word)  # same height: same row
            else:
                rows.append([word])  # lower: a new row
        return [sorted(row, key=lambda w: w.left) for row in rows]  # left to right

    @classmethod
    def _to_text(cls, rows: list[list[Word]]) -> str:
        text = ""
        previous: list[Word] | None = None
        for row in rows:
            if previous is not None:
                gap = min(w.middle for w in row) - min(w.middle for w in previous)
                height = median(w.bottom - w.top for w in row)
                text += "\n\n" if gap > NEW_PARAGRAPH * height else "\n"
            text += cls._join(row)
            previous = row
        return text

    @classmethod
    def _find_title(cls, rows: list[list[Word]]) -> str:
        for row in rows[:TITLE_ROWS]:
            line = cls._join(row)
            if cls._looks_like_title(line):
                return line
        return ""

    @classmethod
    def _looks_like_title(cls, line: str) -> bool:
        return (
            line != "Table of Contents"  # a link at the top of many pages
            and len(line) <= TITLE_MAX_LENGTH
            and line[:1].isupper()
            and not line.endswith((".", ",", ";", ":"))
        )

    @classmethod
    def _join(cls, row: list[Word]) -> str:
        return " ".join(word.text for word in row)
