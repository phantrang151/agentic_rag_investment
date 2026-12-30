from app.core.core_errors import CONFLICT, VALIDATION, ErrorDef

UNREADABLE_PDF = ErrorDef("ingestion.unreadable_pdf", VALIDATION)
INGESTION_RUNNING = ErrorDef("ingestion.already_running", CONFLICT)
INGESTION_INTERRUPTED_CODE = "ingestion.interrupted"
