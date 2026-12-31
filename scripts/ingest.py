import asyncio
import logging
import sys
from collections import Counter

from app.core.core_errors import AppError
from app.core.logging import configure_logging
from app.core.settings import load_settings
from app.ingestion.ingestion_service_factory import create_ingestion_service
from app.persistence.client import DatabaseClient

logger = logging.getLogger("ingest")


async def main() -> int:
    settings = load_settings()
    configure_logging(settings.observability.log_level)
    folder = sys.argv[1] if len(sys.argv) > 1 else settings.ingestion.pdf_folder

    db = DatabaseClient(settings.database)
    try:
        await db.open()
        service = create_ingestion_service(settings.ingestion, db)
        results = await service.ingest(folder)
    except AppError as error:
        logger.error("ingestion stopped: %s", error.code)
        return 1
    finally:
        await db.close()

    counts = Counter(result.status for result in results)
    logger.info(
        "loaded %s, skipped %s, failed %s", counts["loaded"], counts["skipped"], counts["failed"]
    )
    return 1 if counts["failed"] else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop))
