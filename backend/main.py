"""FastAPI application entry point."""

import logging

from fastapi import FastAPI, Request, Response, status
from starlette.concurrency import run_in_threadpool

from backend.answering import build_answer
from backend.config import APP_NAME, APP_VERSION
from backend.discovery.client import SearXNGDiscoveryClient
from backend.discovery.contracts import DiscoveryClient
from backend.intelligence.query_processor import process_query
from backend.retrieval import retrieve_and_rank
from backend.schemas.api import AskRequest, AskResponse, RankedEvidence, Source

logger = logging.getLogger(__name__)
app = FastAPI(title=APP_NAME, version=APP_VERSION)
app.state.discovery_client = SearXNGDiscoveryClient()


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
            answer="I couldn't find enough accessible page content to answer this question.",
            status="insufficient_evidence",
            limitations=["no_search_results"],
        )

    try:
        # Return extra candidates because the answer builder discards headings,
        # questions, and other fragments that are not complete claims.
        retrieval_result = await run_in_threadpool(
            retrieve_and_rank,
            query,
            documents,
            top_k=60,
        )
        ranked_evidence = [
            RankedEvidence.model_validate(item)
            for item in retrieval_result.get("ranked_evidence", [])
        ]
    except Exception:
        logger.exception("Retrieval failed while processing an ask request")
        return AskResponse(
            answer="Retrieved pages could not be ranked safely.",
            status="error",
            limitations=["retrieval_failed"],
        )

    source_metadata = {
        document.url: Source(
            title=document.title,
            url=document.url,
            published_date=document.published_date,
        )
        for document in documents
    }
    try:
        return await run_in_threadpool(
            build_answer,
            payload.question,
            ranked_evidence,
            intent=query.intent,
            evidence_query=(query.search_queries[-1] if query.search_queries else query.original_query),
            source_metadata=source_metadata,
        )
    except Exception:
        logger.exception("Answer construction failed while processing an ask request")
        return AskResponse(
            answer="An answer could not be constructed from the retrieved evidence.",
            status="error",
            limitations=["answer_construction_failed"],
        )
