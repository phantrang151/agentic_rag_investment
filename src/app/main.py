from fastapi import FastAPI

from app.api.errors import handle_app_error
from app.api.middleware import request_id_middleware
from app.core.context import current_context
from app.core.errors import AppError

app = FastAPI(title="agentic-rag-investment")

# Register the request ID middleware to handle incoming requests and responses
# input for the middleware is the request object
# and a callable that takes the request and returns a response
# input for the exception handler is the exception object and returns a response
#### FastAPI catches known exception, while middleware catches unknown exception
app.middleware("http")(request_id_middleware)
app.exception_handler(AppError)(handle_app_error)


# Define a health check endpoint that returns the current request ID from the context
@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "request_id": str(current_context().request_id)}
