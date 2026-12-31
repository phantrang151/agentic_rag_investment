import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from datetime import timedelta

from fastapi import FastAPI

from app.api import admin
from app.api.errors import handle_app_error
from app.api.middleware import request_id_middleware
from app.core.context import current_context
from app.core.core_errors import AppError
from app.core.logging import configure_logging
from app.core.settings import load_settings
from app.ingestion.ingestion_background_runner import IngestionRunner
from app.persistence.cleanup import run_cleanup
from app.persistence.client import DatabaseClient


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # startup
    settings = load_settings()
    configure_logging(settings.observability.log_level)
    db_settings = settings.database
    db = DatabaseClient(db_settings)
    await db.open()  # first: the runner needs the database
    app.state.db = db

    runner = IngestionRunner(settings.ingestion, db)
    await runner.open()
    app.state.ingestion_runner = runner
    app.state.admin_key = settings.admin.key

    cleanup = asyncio.create_task(run_cleanup(db, timedelta(seconds=db_settings.stale_after_s)))
    try:
        yield  # the app handles requests here
    finally:
        # shutdown
        cleanup.cancel()
        with suppress(asyncio.CancelledError):
            await cleanup
        await runner.close()  # before the database
        await db.close()


app = FastAPI(title="agentic-rag-investment", lifespan=lifespan)

# Register the request ID middleware to handle incoming requests and responses
# input for the middleware is the request object
# and a callable that takes the request and returns a response
# input for the exception handler is the exception object and returns a response
#### FastAPI catches known exception, while middleware catches unknown exception
app.middleware("http")(request_id_middleware)
app.exception_handler(AppError)(handle_app_error)
app.include_router(admin.page)
app.include_router(admin.router)


# Define a health check endpoint that returns the current request ID from the context
@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "request_id": str(current_context().request_id)}
