import asyncio
import logging
from datetime import timedelta

from app.persistence.client import DatabaseClient
from app.persistence.unit_of_work import unit_of_work

logger = logging.getLogger(__name__)

INTERVAL_S = 60


async def run_cleanup(db: DatabaseClient, older_than: timedelta) -> None:
    while True:
        try:
            async with unit_of_work(db) as uow:
                count = await uow.research.fail_interrupted(older_than)
            if count > 0:
                logger.warning("Cleanup marked %s executions as interrupted", count)
        except Exception:
            logger.exception("Cleanup failed, it will run again in a minute")
        await asyncio.sleep(INTERVAL_S)
