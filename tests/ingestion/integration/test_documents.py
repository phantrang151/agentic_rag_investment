import pytest

from app.core.core_errors import AppError
from app.core.ids import new_document_id
from app.ingestion.ingestion_models import Document, Page
from app.persistence.client import DatabaseClient
from app.persistence.errors import DATABASE_DUPLICATE
from app.persistence.unit_of_work import unit_of_work

pytestmark = pytest.mark.integration


def make_document(name: str = "AMD_2022_10K") -> Document:
    return Document(new_document_id(), name, "hash", 1, "recursive", 1000, 150, "fake-model")


async def test_error_rolls_everything_back(db: DatabaseClient) -> None:
    doc = make_document()

    with pytest.raises(RuntimeError):
        async with unit_of_work(db) as uow:
            await uow.documents.insert_doc(doc)
            await uow.documents.insert_pages(doc.id, [Page(1, "", "text")])
            raise RuntimeError("the program fails before the commit")

    async with unit_of_work(db) as uow:
        assert not await uow.documents.exists(doc.doc_name)


async def test_same_name_twice_is_a_duplicate(db: DatabaseClient) -> None:
    async with unit_of_work(db) as uow:
        await uow.documents.insert_doc(make_document())

    with pytest.raises(AppError) as caught:
        async with unit_of_work(db) as uow:
            await uow.documents.insert_doc(make_document())

    assert caught.value.definition is DATABASE_DUPLICATE
