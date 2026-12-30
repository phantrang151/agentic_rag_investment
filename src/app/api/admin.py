import secrets
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, Request
from fastapi.responses import FileResponse
from pydantic import SecretStr

from app.core.core_errors import FORBIDDEN, UNAUTHENTICATED, AppError, ErrorDef
from app.ingestion.ingestion_background_runner import IngestionRunner

ADMIN_PAGE = Path(__file__).parent.parent / "static" / "admin.html"

ADMIN_DISABLED = ErrorDef("admin.disabled", FORBIDDEN)
ADMIN_KEY_WRONG = ErrorDef("admin.key_wrong", UNAUTHENTICATED)


async def require_admin(
    request: Request, x_admin_key: Annotated[str | None, Header()] = None
) -> None:
    expected: SecretStr | None = request.app.state.admin_key
    if expected is None:
        raise AppError(ADMIN_DISABLED, "ADMIN_KEY is not set on the server")
    given = (x_admin_key or "").encode()
    if not secrets.compare_digest(given, expected.get_secret_value().encode()):
        raise AppError(ADMIN_KEY_WRONG, "The admin key is missing or wrong")


page = APIRouter()
router = APIRouter(prefix="/admin/ingestions", dependencies=[Depends(require_admin)])


@page.get("/admin")
async def admin_page() -> FileResponse:
    return FileResponse(ADMIN_PAGE)


@router.post("", status_code=202)
async def start_ingestion(request: Request) -> dict[str, str]:
    runner: IngestionRunner = request.app.state.ingestion_runner
    return {"run_id": str(await runner.start())}


@router.get("")
async def list_ingestions(request: Request) -> list[dict[str, Any]]:
    runner: IngestionRunner = request.app.state.ingestion_runner
    return await runner.latest()
