import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.schemas.api import Document, ProcessedQuery


@pytest.fixture
def client():
    previous_client = app.state.discovery_client
    app.state.discovery_client = None
    with TestClient(app) as test_client:
        yield test_client
    app.state.discovery_client = previous_client


class FakeDiscovery:
    def __init__(self, documents=None, error=None):
        self.documents = documents or []
        self.error = error
        self.received_query = None

    async def search(self, query: ProcessedQuery) -> list[Document]:
        self.received_query = query
        if self.error:
            raise self.error
        return self.documents


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


@pytest.mark.parametrize("body", [{}, {"question": ""}, {"question": "   "}])
def test_ask_rejects_missing_or_blank_question(client, body):
    response = client.post("/api/ask", json=body)

    assert response.status_code == 422


def test_ask_rejects_question_over_maximum_length(client):
    response = client.post("/api/ask", json={"question": "x" * 2001})

    assert response.status_code == 422


def test_ask_reports_missing_discovery_in_a_structured_response(client):
    response = client.post("/api/ask", json={"question": "What is Docker?"})

    assert response.status_code == 200
    assert response.json()["status"] == "insufficient_evidence"
    assert response.json()["limitations"] == ["discovery_not_connected"]
    assert response.json()["sources"] == []


def test_ask_passes_processed_query_to_discovery_and_handles_no_results(client):
    fake = FakeDiscovery()
    app.state.discovery_client = fake

    response = client.post(
        "/api/ask", json={"question": "What are the advantages of Docker?"}
    )

    assert response.status_code == 200
    assert fake.received_query is not None
    assert fake.received_query.intent == "explanation"
    assert response.json()["status"] == "insufficient_evidence"
    assert response.json()["limitations"] == ["no_search_results"]
    assert "No accessible pages" not in response.json()["answer"]


def test_ask_reports_search_module_failure_without_exposing_exception(client):
    app.state.discovery_client = FakeDiscovery(error=RuntimeError("private details"))

    response = client.post("/api/ask", json={"question": "What is Docker?"})

    assert response.status_code == 200
    assert response.json()["status"] == "error"
    assert response.json()["limitations"] == ["discovery_failed"]
    assert "private details" not in response.text


def test_ask_retrieves_ranks_and_answers_with_actual_source_metadata(client):
    document = Document(
        title="Docker overview",
        url="https://example.org/docker",
        content="Docker is a container platform.",
    )
    app.state.discovery_client = FakeDiscovery(documents=[document])

    response = client.post("/api/ask", json={"question": "What is Docker?"})
    result = response.json()

    assert response.status_code == 200
    assert result["status"] == "answered"
    assert "Docker is a container platform." in result["answer"]
    assert result["sources"] == [
        {
            "title": "Docker overview",
            "url": "https://example.org/docker",
            "published_date": None,
        }
    ]
    assert result["limitations"] == []
