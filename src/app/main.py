from fastapi import FastAPI

from app.api.middleware import request_id_middleware
from app.core.context import current_context

app = FastAPI(title="agentic-rag-investment")

# Register the request ID middleware to handle incoming requests and responses
app.middleware("http")(request_id_middleware)


# Define a health check endpoint that returns the current request ID from the context
@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "request_id": str(current_context().request_id)}
