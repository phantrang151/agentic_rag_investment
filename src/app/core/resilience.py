import asyncio
import logging
import random
import time
from collections.abc import Awaitable, Callable

from app.core.core_errors import AppError

logger = logging.getLogger(__name__)


async def retry[T](
    action: Callable[[], Awaitable[T]],
    max_attempts: int = 3,
    time_limit_s: float = 10,
) -> T:
    start = time.monotonic()
    attempt = 1
    while True:
        try:
            return await action()
        except AppError as error:
            delay = random.uniform(0.1, 0.2) * 2**attempt  # doubles after each attempt
            elapsed = time.monotonic() - start
            if not error.retryable:
                raise  # trying again would not help
            if attempt == max_attempts or elapsed + delay > time_limit_s:
                raise  # we have tried enough
            logger.warning("%s: attempt %s failed, trying again", error.code, attempt)
            await asyncio.sleep(delay)
            attempt += 1
