from unittest.mock import AsyncMock

import pytest

from app.core.core_errors import AppError, ErrorDef
from app.core.resilience import retry
from app.persistence.errors import DATABASE_TIMEOUT, DATABASE_UNAVAILABLE


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.core.resilience.asyncio.sleep", AsyncMock())


async def test_second_attempt_succeeds() -> None:
    action = AsyncMock(side_effect=[AppError(DATABASE_UNAVAILABLE, "cut"), "saved"])

    result = await retry(action)

    assert result == "saved"
    assert action.await_count == 2


@pytest.mark.parametrize(
    ("definition", "attempts"),
    [(DATABASE_UNAVAILABLE, 3), (DATABASE_TIMEOUT, 1)],
)
async def test_number_of_attempts(definition: ErrorDef, attempts: int) -> None:
    action = AsyncMock(side_effect=AppError(definition, "always fails"))

    with pytest.raises(AppError) as caught:
        await retry(action)

    assert caught.value.definition is definition
    assert action.await_count == attempts


async def test_mistake_in_the_code_is_not_repeated() -> None:
    action = AsyncMock(side_effect=TypeError("a mistake in our code"))

    with pytest.raises(TypeError):
        await retry(action)

    assert action.await_count == 1
