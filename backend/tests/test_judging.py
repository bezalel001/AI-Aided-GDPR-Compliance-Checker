from uuid import UUID

from fastapi.testclient import TestClient

from app.schemas.judgment import Verdict
from app.services.judging import (
    JudgeError,
    build_judge_prompt,
    judge_requirement,
    parse_judge_output,
    set_judge_client_override,
    validate_citations,
)
from app.services.ollama import OllamaError
from app.services.requirements import get_requirement_by_code
from app.services.retrieval import retrieve_chunks_for_requirement


class FakeJudgeClient:
    model = "fake-local-judge"

    def __init__(self, response: str) -> None:
        self.response = response
        self.prompts: list[str] = []

    def generate_json(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.response


class FailingJudgeClient:
    model = "failing-local-judge"

    def generate_json(self, prompt: str) -> str:
        raise OllamaError("Ollama request failed: timed out")


def create_chunked_evidence_document(client: TestClient) -> dict:
    response = client.post(
        "/api/v1/evidence-documents",
        json={
            "title": "Example Notice",
            "text": (
                "Retention\n\n"
                "We keep account records for 24 months.\n\n"
                "Rights\n\n"
                "You can request access to your personal data."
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


def test_parse_judge_output_validates_json_shape() -> None:
    output = parse_judge_output(
        """
        {
          "verdict": "supported",
          "evidence_chunk_ids": ["c0001"],
          "explanation": "The chunk states a retention period.",
          "missing_info": [],
          "confidence": 0.81
        }
        """
    )

    assert output.verdict == Verdict.supported
    assert output.evidence_chunk_ids == ["c0001"]


def test_parse_judge_output_normalizes_string_lists() -> None:
    output = parse_judge_output(
        """
        {
          "verdict": "unclear",
          "evidence_chunk_ids": "c0001",
          "explanation": "The evidence is not specific enough.",
          "missing_info": "Add the missing transparency information.",
          "confidence": 0.45
        }
        """
    )

    assert output.evidence_chunk_ids == ["c0001"]
    assert output.missing_info == ["Add the missing transparency information."]


def test_parse_judge_output_normalizes_null_lists() -> None:
    output = parse_judge_output(
        """
        {
          "verdict": "not_supported",
          "evidence_chunk_ids": null,
          "explanation": "No matching evidence was provided.",
          "missing_info": null,
          "confidence": 0.74
        }
        """
    )

    assert output.evidence_chunk_ids == []
    assert output.missing_info == []


def test_parse_judge_output_rejects_invalid_json() -> None:
    try:
        parse_judge_output("not json")
    except JudgeError as exc:
        assert "Judge returned invalid JSON" in str(exc)
    else:
        raise AssertionError("Expected JudgeError")


def test_judge_requirement_builds_prompt_and_returns_cited_evidence(client: TestClient) -> None:
    evidence_document = create_chunked_evidence_document(client)
    requirement = get_requirement_by_code("A13-11")
    assert requirement is not None

    from app.db.session import get_db

    db = next(client.app.dependency_overrides[get_db]())
    try:
        retrieval_result = retrieve_chunks_for_requirement(
            db,
            evidence_document_id=UUID(evidence_document["id"]),
            requirement=requirement,
            top_k=2,
        )
    finally:
        db.close()

    fake_client = FakeJudgeClient(
        """
        {
          "verdict": "supported",
          "evidence_chunk_ids": ["c0001"],
          "explanation": "The cited chunk states account records are kept for 24 months.",
          "missing_info": [],
          "confidence": 0.9
        }
        """
    )

    response = judge_requirement(
        evidence_document_id=evidence_document["id"],
        requirement=requirement,
        retrieval_result=retrieval_result,
        client=fake_client,
    )

    assert response.verdict == Verdict.supported
    assert response.evidence[0].chunk_id == "c0001"
    assert response.model_name == "fake-local-judge"
    assert "A13-11" in fake_client.prompts[0]


def test_validate_citations_rejects_unknown_chunk_id(client: TestClient) -> None:
    evidence_document = create_chunked_evidence_document(client)
    requirement = get_requirement_by_code("A13-11")
    assert requirement is not None

    from app.db.session import get_db

    db = next(client.app.dependency_overrides[get_db]())
    try:
        retrieval_result = retrieve_chunks_for_requirement(
            db,
            evidence_document_id=UUID(evidence_document["id"]),
            requirement=requirement,
            top_k=1,
        )
    finally:
        db.close()

    output = parse_judge_output(
        """
        {
          "verdict": "supported",
          "evidence_chunk_ids": ["c9999"],
          "explanation": "Invalid citation.",
          "missing_info": [],
          "confidence": 0.7
        }
        """
    )

    try:
        validate_citations(output=output, retrieved_chunks=retrieval_result.chunks)
    except JudgeError as exc:
        assert "unknown evidence chunks" in str(exc)
    else:
        raise AssertionError("Expected JudgeError")


def test_judge_endpoint_uses_retrieval_and_fake_judge(client: TestClient) -> None:
    evidence_document = create_chunked_evidence_document(client)
    fake_client = FakeJudgeClient(
        """
        {
          "verdict": "supported",
          "evidence_chunk_ids": ["c0001"],
          "explanation": "The cited chunk states a retention period.",
          "missing_info": [],
          "confidence": 0.88
        }
        """
    )
    set_judge_client_override(fake_client)

    try:
        response = client.post(
            f"/api/v1/evidence-documents/{evidence_document['id']}/judgments/A13-11",
            json={"top_k": 2},
        )
    finally:
        set_judge_client_override(None)

    assert response.status_code == 200
    body = response.json()
    assert body["requirement_code"] == "A13-11"
    assert body["verdict"] == "supported"
    assert body["evidence"][0]["chunk_id"] == "c0001"
    assert body["model_name"] == "fake-local-judge"


def test_judge_endpoint_returns_503_when_ollama_fails(client: TestClient) -> None:
    evidence_document = create_chunked_evidence_document(client)
    set_judge_client_override(FailingJudgeClient())

    try:
        response = client.post(
            f"/api/v1/evidence-documents/{evidence_document['id']}/judgments/A13-11",
            json={"top_k": 2},
        )
    finally:
        set_judge_client_override(None)

    assert response.status_code == 503
    assert response.json()["detail"] == "Ollama request failed: timed out"


def test_build_judge_prompt_includes_evidence_chunk_ids(client: TestClient) -> None:
    evidence_document = create_chunked_evidence_document(client)
    requirement = get_requirement_by_code("A13-11")
    assert requirement is not None

    from app.db.session import get_db

    db = next(client.app.dependency_overrides[get_db]())
    try:
        retrieval_result = retrieve_chunks_for_requirement(
            db,
            evidence_document_id=UUID(evidence_document["id"]),
            requirement=requirement,
            top_k=1,
        )
    finally:
        db.close()

    prompt = build_judge_prompt(requirement=requirement, retrieval_result=retrieval_result)

    assert f"chunk_id: {retrieval_result.chunks[0].chunk_id}" in prompt
    assert "Return strict JSON only" in prompt
