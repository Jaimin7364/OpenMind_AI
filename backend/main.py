"""FastAPI application entry point."""

import logging

from fastapi import FastAPI, Request, Response, status

from backend.config import APP_NAME, APP_VERSION
from backend.discovery.contracts import DiscoveryClient
from backend.intelligence.query_processor import process_query
from backend.schemas.api import AskRequest, AskResponse

logger = logging.getLogger(__name__)
app = FastAPI(title=APP_NAME, version=APP_VERSION)
app.state.discovery_client = None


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
async def ask(payload: AskRequest, request: Request) -> AskResponse:
    """Process a question and call discovery when Member 2's client is attached."""
    query = process_query(payload.question)
    discovery_client: DiscoveryClient | None = request.app.state.discovery_client

    if discovery_client is None:
        return AskResponse(
            answer="The question was processed, but web discovery is not connected yet.",
            status="insufficient_evidence",
            limitations=["discovery_not_connected"],
        )

    try:
        documents = await discovery_client.search(query)
    except Exception:
        logger.exception("Discovery failed while processing an ask request")
        return AskResponse(
            answer="Web discovery failed while processing this question.",
            status="error",
            limitations=["discovery_failed"],
        )

    if not documents:
        return AskResponse(
            answer="No accessible pages were found for this question.",
            status="insufficient_evidence",
            limitations=["no_search_results"],
        )

    return AskResponse(
        answer="Pages were found, but retrieval and answer construction are not connected yet.",
        status="insufficient_evidence",
        limitations=["retrieval_not_connected", "answering_not_connected"],
    )
