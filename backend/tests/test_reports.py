from fastapi.testclient import TestClient

from app.services.judging import set_judge_client_override


class SequentialJudgeClient:
    model = "fake-local-judge"

    def __init__(self, responses: list[str]) -> None:
        self.responses = responses
        self.index = 0

    def generate_json(self, prompt: str) -> str:
        response = self.responses[self.index]
        self.index += 1
        return response


def create_chunked_evidence_document(client: TestClient) -> dict:
    response = client.post(
        "/api/v1/evidence-documents",
        json={
            "title": "ExampleCo Privacy Notice",
            "text": (
                "Controller\n\n"
                "ExampleCo GmbH is the controller. Contact privacy@example.com.\n\n"
                "Retention\n\n"
                "We keep account records for 24 months."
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


def test_analysis_report_summarizes_verdicts_gaps_and_evidence_counts(
    client: TestClient,
) -> None:
    evidence_document = create_chunked_evidence_document(client)
    set_judge_client_override(
        SequentialJudgeClient(
            [
                """
                {
                  "verdict": "supported",
                  "evidence_chunk_ids": ["c0001"],
                  "explanation": "The controller name and contact email are provided.",
                  "missing_info": [],
                  "confidence": 0.89
                }
                """,
                """
                {
                  "verdict": "partially_supported",
                  "evidence_chunk_ids": ["c0002"],
                  "explanation": "The notice gives one retention period but not criteria.",
                  "missing_info": ["Add retention criteria for other data categories."],
                  "confidence": 0.68
                }
                """,
            ]
        )
    )

    try:
        created = client.post(
            "/api/v1/analysis-runs",
            json={
                "evidence_document_id": evidence_document["id"],
                "requirement_codes": ["A13-01", "A13-11"],
                "top_k": 2,
            },
        ).json()
    finally:
        set_judge_client_override(None)

    response = client.get(f"/api/v1/analysis-runs/{created['id']}/report")

    assert response.status_code == 200
    report = response.json()
    assert report["analysis_run_id"] == created["id"]
    assert report["requirement_count"] == 2
    assert report["verdict_summary"] == {
        "supported": 1,
        "partially_supported": 1,
        "not_supported": 0,
        "unclear": 0,
    }
    assert report["coverage_percent"] == 75.0
    assert report["gap_count"] == 1
    assert report["gaps"][0]["requirement_code"] == "A13-11"
    assert report["gaps"][0]["missing_info"] == [
        "Add retention criteria for other data categories."
    ]
    assert len(report["evidence_coverage"]) == 2
    assert report["evidence_coverage"][0]["retrieved_chunk_count"] == 2
    assert report["evidence_coverage"][0]["cited_chunk_count"] == 1
    assert len(report["judgments"]) == 2


def test_analysis_report_returns_404_for_unknown_run(client: TestClient) -> None:
    response = client.get(
        "/api/v1/analysis-runs/3fa85f64-5717-4562-b3fc-2c963f66afa6/report"
    )

    assert response.status_code == 404
