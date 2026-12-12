"""FastAPI application entry point."""

from fastapi import FastAPI, Response, status

from backend.config import APP_NAME, APP_VERSION
from backend.intelligence.query_processor import process_query
from backend.schemas.api import AskRequest, AskResponse

app = FastAPI(title=APP_NAME, version=APP_VERSION)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "message": "OpenMind API is running",
        "health": "/health",
        "ask": "/api/ask",
    }


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> Response:
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.post("/api/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    """Validate and process a question; full retrieval integration is pending."""
    process_query(request.question)
    return AskResponse(
        answer="The search, retrieval, and answer modules are not connected yet.",
        status="insufficient_evidence",
        limitations=["pipeline_not_connected"],
    )
