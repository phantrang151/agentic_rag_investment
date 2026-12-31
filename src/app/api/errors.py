import logging

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.context import current_context
from app.core.core_errors import INTERNAL_ERROR, AppError

logger = logging.getLogger(__name__)


def to_response(error: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=error.category.http_status,
        content={
            "error": {
                "code": error.code,
                "message": error.message,
                "request_id": str(current_context().request_id),
            }
        },
    )


async def handle_app_error(request: Request, error: AppError) -> JSONResponse:
    logger.warning("%s: %s", error.code, error.message, exc_info=error.__cause__)
    return to_response(error)


def unexpected_error_response(error: Exception) -> JSONResponse:
    logger.error("Unexpected error", exc_info=error)
    return to_response(AppError(INTERNAL_ERROR, "Something went wrong. Please try again."))
