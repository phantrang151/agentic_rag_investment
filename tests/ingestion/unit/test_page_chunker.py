from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.ingestion.ingestion_models import Page
from app.ingestion.tools.page_chunker import Chunker


def make_chunker() -> Chunker:
    return Chunker(RecursiveCharacterTextSplitter(chunk_size=20, chunk_overlap=0))


def test_chunk_keeps_its_page_number() -> None:
    # arrange: prepare the input
    pages = [Page(page_no=7, title="", text="short text")]

    # act: call one method
    chunks = make_chunker().split(pages)

    # assert: check the result
    assert len(chunks) == 1
    assert chunks[0].page_no == 7
    assert chunks[0].text == "short text"


def test_long_text_is_split_and_nothing_is_lost() -> None:
    text = "one two three four five six seven eight"

    chunks = make_chunker().split([Page(1, "", text)])

    assert len(chunks) > 1
    assert all(len(chunk.text) <= 20 for chunk in chunks)
    assert " ".join(chunk.text for chunk in chunks) == text


def test_position_starts_at_1_on_each_page() -> None:
    pages = [Page(1, "", "one two three four five six"), Page(2, "", "short")]

    chunks = make_chunker().split(pages)

    assert [(chunk.page_no, chunk.position) for chunk in chunks] == [(1, 1), (1, 2), (2, 1)]


def test_page_without_text_gives_no_chunks() -> None:
    assert make_chunker().split([Page(1, "", "")]) == []
