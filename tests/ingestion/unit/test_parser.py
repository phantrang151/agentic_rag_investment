from pathlib import Path

import pytest

from app.core.core_errors import AppError
from app.ingestion.ingestion_errors import UNREADABLE_PDF
from app.ingestion.tools.parser import PdfParser
from helpers import make_pdf


def test_pages_are_numbered_from_1(tmp_path: Path) -> None:
    path = make_pdf(tmp_path / "a.pdf", [(72, 72, "first page")], [(72, 72, "second page")])

    pages = PdfParser.parse(path)

    assert [(page.page_no, page.text) for page in pages] == [
        (1, "first page"),
        (2, "second page"),
    ]


def test_table_row_stays_on_one_line(tmp_path: Path) -> None:
    # the numbers are written first and slightly lower, as in many real tables
    table = [(300, 101, "23,601"), (400, 101, "16,434"), (72, 100, "Net revenue")]
    table += [(300, 121, "1,320"), (72, 120, "Net income")]
    path = make_pdf(tmp_path / "a.pdf", table)

    text = PdfParser.parse(path)[0].text

    assert text.split() == ["Net", "revenue", "23,601", "16,434", "Net", "income", "1,320"]
    assert "Net revenue 23,601 16,434" in text.splitlines()
    assert "Net income 1,320" in text.splitlines()


def test_title_is_found(tmp_path: Path) -> None:
    lines = [
        (72, 60, "Table of Contents"),
        (72, 90, "Consolidated Balance Sheets"),
        (72, 120, "The values are in millions."),
    ]
    path = make_pdf(tmp_path / "a.pdf", lines)

    assert PdfParser.parse(path)[0].title == "Consolidated Balance Sheets"


def test_title_is_empty_when_there_is_none(tmp_path: Path) -> None:
    path = make_pdf(tmp_path / "a.pdf", [(72, 72, "this is only a sentence.")])

    assert PdfParser.parse(path)[0].title == ""


def test_damaged_file_is_unreadable(tmp_path: Path) -> None:
    path = tmp_path / "damaged.pdf"
    path.write_text("this is not a PDF")

    with pytest.raises(AppError) as caught:
        PdfParser.parse(path)

    assert caught.value.definition is UNREADABLE_PDF


def test_pdf_without_text_is_unreadable(tmp_path: Path) -> None:
    path = make_pdf(tmp_path / "scan.pdf", [])  # one empty page, like a scanned document

    with pytest.raises(AppError) as caught:
        PdfParser.parse(path)

    assert caught.value.definition is UNREADABLE_PDF
