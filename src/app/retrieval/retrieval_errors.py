from app.core.core_errors import NOT_FOUND, VALIDATION, ErrorDef

EMPTY_QUESTION = ErrorDef("retrieval.empty_question", VALIDATION)
UNKNOWN_FILING = ErrorDef("retrieval.unknown_filing", NOT_FOUND)
