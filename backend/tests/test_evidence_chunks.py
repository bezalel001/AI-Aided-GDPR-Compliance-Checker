from fastapi.testclient import TestClient

from app.db.models import EvidenceParagraphModel
from app.services.evidence_chunks import build_paragraph_windows


def create_evidence_document(client: TestClient) -> dict:
    response = client.post(
        "/api/v1/evidence-documents",
        json={
            "title": "Example Notice",
            "text": "One.\n\nTwo.\n\nThree.\n\nFour.",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_build_paragraph_windows_uses_chunk_size_and_overlap() -> None:
    paragraphs = [
        EvidenceParagraphModel(paragraph_id=f"p{index:04d}", index=index, text=str(index))
        for index in range(1, 5)
    ]

    windows = build_paragraph_windows(paragraphs, chunk_size=2, overlap=1)

    assert [[paragraph.paragraph_id for paragraph in window] for window in windows] == [
        ["p0001", "p0002"],
        ["p0002", "p0003"],
        ["p0003", "p0004"],
        ["p0004"],
    ]


def test_create_evidence_chunks_endpoint_creates_paragraph_window_chunks(
    client: TestClient,
) -> None:
    evidence_document = create_evidence_document(client)

    response = client.post(
        f"/api/v1/evidence-documents/{evidence_document['id']}/chunks",
        json={"chunk_size": 2, "overlap": 0},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["count"] == 2
    assert body["items"][0]["chunk_id"] == "c0001"
    assert body["items"][0]["paragraph_ids"] == ["p0001", "p0002"]
    assert body["items"][0]["text"] == "One.\n\nTwo."
    assert body["items"][1]["paragraph_ids"] == ["p0003", "p0004"]


def test_retrieve_evidence_chunks_endpoint_returns_existing_chunks(client: TestClient) -> None:
    evidence_document = create_evidence_document(client)
    client.post(
        f"/api/v1/evidence-documents/{evidence_document['id']}/chunks",
        json={"chunk_size": 3, "overlap": 1},
    )

    response = client.get(f"/api/v1/evidence-documents/{evidence_document['id']}/chunks")

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    assert body["items"][0]["paragraph_ids"] == ["p0001", "p0002", "p0003"]
    assert body["items"][1]["paragraph_ids"] == ["p0003", "p0004"]


def test_create_evidence_chunks_endpoint_replaces_existing_chunks(client: TestClient) -> None:
    evidence_document = create_evidence_document(client)
    client.post(
        f"/api/v1/evidence-documents/{evidence_document['id']}/chunks",
        json={"chunk_size": 1, "overlap": 0},
    )

    response = client.post(
        f"/api/v1/evidence-documents/{evidence_document['id']}/chunks",
        json={"chunk_size": 4, "overlap": 0},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["count"] == 1
    assert body["items"][0]["paragraph_ids"] == ["p0001", "p0002", "p0003", "p0004"]


def test_create_evidence_chunks_endpoint_rejects_invalid_overlap(client: TestClient) -> None:
    evidence_document = create_evidence_document(client)

    response = client.post(
        f"/api/v1/evidence-documents/{evidence_document['id']}/chunks",
        json={"chunk_size": 2, "overlap": 2},
    )

    assert response.status_code == 422


def test_create_evidence_chunks_endpoint_returns_404_for_unknown_document(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/evidence-documents/00000000-0000-0000-0000-000000000000/chunks",
        json={"chunk_size": 2, "overlap": 0},
    )

    assert response.status_code == 404
