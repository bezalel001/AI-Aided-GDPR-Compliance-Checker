from uuid import UUID

from fastapi.testclient import TestClient

from app.db.session import get_db
from app.services.analysis_runs import create_analysis_run
from app.services.judging import set_judge_client_override


class FakeJudgeClient:
    model = "fake-local-judge"

    def __init__(self, response: str) -> None:
        self.response = response

    def generate_json(self, prompt: str) -> str:
        return self.response


class FailingJudgeClient:
    model = "failing-local-judge"

    def generate_json(self, prompt: str) -> str:
        return """
        {
          "verdict": "supported",
          "evidence_chunk_ids": ["c9999"],
          "explanation": "Invalid citation.",
          "missing_info": [],
          "confidence": 0.5
        }
        """


def create_chunked_evidence_document(client: TestClient) -> dict:
    response = client.post(
        "/api/v1/evidence-documents",
        json={
            "title": "Example Notice",
            "text": (
                "Retention\n\n"
                "We keep account records for 24 months.\n\n"
                "Controller\n\n"
                "ExampleCo GmbH is the controller."
            ),
        },
    )
    assert response.status_code == 201
    evidence_document = response.json()
    chunk_response = client.post(
        f"/api/v1/evidence-documents/{evidence_document['id']}/chunks",
        json={"chunk_size": 2, "overlap": 0},
    )
    assert chunk_response.status_code == 201
    return evidence_document


def test_create_analysis_run_stores_judgment_and_retrieval_results(
    client: TestClient,
) -> None:
    evidence_document = create_chunked_evidence_document(client)
    set_judge_client_override(
        FakeJudgeClient(
            """
            {
              "verdict": "supported",
              "evidence_chunk_ids": ["c0001"],
              "explanation": "The cited chunk states account records are kept for 24 months.",
              "missing_info": [],
              "confidence": 0.91
            }
            """
        )
    )

    try:
        response = client.post(
            "/api/v1/analysis-runs",
            json={
                "evidence_document_id": evidence_document["id"],
                "requirement_codes": ["A13-11"],
                "top_k": 2,
            },
        )
    finally:
        set_judge_client_override(None)

    assert response.status_code == 201
    run = response.json()
    assert run["status"] == "queued"
    assert run["requirement_codes"] == ["A13-11"]
    assert run["top_k"] == 2
    assert run["llm_model"] == "gemma2:2b"

    metadata_response = client.get(f"/api/v1/analysis-runs/{run['id']}")
    assert metadata_response.status_code == 200
    assert metadata_response.json()["status"] == "completed"

    results_response = client.get(f"/api/v1/analysis-runs/{run['id']}/results")
    assert results_response.status_code == 200
    results = results_response.json()
    assert len(results["retrieval_results"]) == 2
    assert len(results["judgments"]) == 1
    judgment = results["judgments"][0]
    assert judgment["requirement_code"] == "A13-11"
    assert judgment["verdict"] == "supported"
    assert judgment["citations"][0]["chunk_id"] == "c0001"


def test_retrieve_analysis_run_returns_metadata(client: TestClient) -> None:
    evidence_document = create_chunked_evidence_document(client)
    set_judge_client_override(
        FakeJudgeClient(
            """
            {
              "verdict": "unclear",
              "evidence_chunk_ids": [],
              "explanation": "The retrieved chunks are not sufficient.",
              "missing_info": ["Add retention criteria."],
              "confidence": 0.4
            }
            """
        )
    )

    try:
        created = client.post(
            "/api/v1/analysis-runs",
            json={
                "evidence_document_id": evidence_document["id"],
                "requirement_codes": ["A13-11"],
                "top_k": 1,
            },
        ).json()
    finally:
        set_judge_client_override(None)

    response = client.get(f"/api/v1/analysis-runs/{created['id']}")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == created["id"]
    assert body["status"] == "completed"
    assert body["completed_at"] is not None


def test_list_analysis_runs_returns_history_items(client: TestClient) -> None:
    evidence_document = create_chunked_evidence_document(client)
    set_judge_client_override(
        FakeJudgeClient(
            """
            {
              "verdict": "unclear",
              "evidence_chunk_ids": [],
              "explanation": "The retrieved chunks are not sufficient.",
              "missing_info": ["Add retention criteria."],
              "confidence": 0.4
            }
            """
        )
    )

    try:
        created = client.post(
            "/api/v1/analysis-runs",
            json={
                "evidence_document_id": evidence_document["id"],
                "requirement_codes": ["A13-11"],
                "top_k": 1,
            },
        ).json()
    finally:
        set_judge_client_override(None)

    response = client.get("/api/v1/analysis-runs")

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["items"][0]["id"] == created["id"]
    assert body["items"][0]["evidence_document_title"] == "Example Notice"


def test_create_analysis_run_returns_404_for_unknown_requirement(client: TestClient) -> None:
    evidence_document = create_chunked_evidence_document(client)

    response = client.post(
        "/api/v1/analysis-runs",
        json={
            "evidence_document_id": evidence_document["id"],
            "requirement_codes": ["UNKNOWN"],
            "top_k": 1,
        },
    )

    assert response.status_code == 404


def test_report_returns_409_until_background_analysis_completes(client: TestClient) -> None:
    evidence_document = create_chunked_evidence_document(client)
    db = next(client.app.dependency_overrides[get_db]())
    try:
        run = create_analysis_run(
            db,
            evidence_document_id=UUID(evidence_document["id"]),
            requirement_codes=["A13-11"],
            top_k=1,
        )
        run_id = str(run.id)
    finally:
        db.close()

    response = client.get(f"/api/v1/analysis-runs/{run_id}/report")

    assert response.status_code == 409
    assert response.json()["detail"] == "Analysis run has not completed"


def test_create_analysis_run_persists_failed_status_when_judge_fails(
    client: TestClient,
) -> None:
    evidence_document = create_chunked_evidence_document(client)
    set_judge_client_override(FailingJudgeClient())

    try:
        response = client.post(
            "/api/v1/analysis-runs",
            json={
                "evidence_document_id": evidence_document["id"],
                "requirement_codes": ["A13-11"],
                "top_k": 1,
            },
        )
    finally:
        set_judge_client_override(None)

    assert response.status_code == 201
    run = response.json()

    status_response = client.get(f"/api/v1/analysis-runs/{run['id']}")
    assert status_response.status_code == 200
    body = status_response.json()
    assert body["status"] == "failed"
    assert "unknown evidence chunks" in body["error_message"]
