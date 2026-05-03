import sys
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.services.embeddings import (
    HashingEmbeddingModel,
    SentenceTransformerEmbeddingModel,
    cosine_similarity,
    get_embedding_model,
    set_embedding_model_override,
)


def create_chunked_evidence_document(client: TestClient) -> dict:
    response = client.post(
        "/api/v1/evidence-documents",
        json={
            "title": "Example Notice",
            "text": (
                "Controller\n\n"
                "ExampleCo GmbH is the controller.\n\n"
                "Purposes\n\n"
                "We use your email to provide the service.\n\n"
                "Retention\n\n"
                "Our retention period is 24 months for account records."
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


def test_hashing_embedding_model_gives_related_text_higher_similarity() -> None:
    model = HashingEmbeddingModel()
    retention, related, unrelated = model.embed_texts(
        [
            "retention period criteria",
            "retention period is 24 months",
            "controller contact address",
        ]
    )

    assert cosine_similarity(retention, related) > cosine_similarity(retention, unrelated)


def test_sentence_transformer_embedding_model_uses_local_encoder(monkeypatch) -> None:
    class FakeSentenceTransformer:
        def __init__(self, model_name, *, local_files_only) -> None:
            self.model_name = model_name
            self.local_files_only = local_files_only

        def encode(self, texts, **kwargs):
            assert kwargs["normalize_embeddings"] is True
            return FakeEmbeddings([[1.0, 0.0], [0.0, 1.0]][: len(texts)])

    class FakeEmbeddings:
        def __init__(self, rows) -> None:
            self.rows = rows

        def __iter__(self):
            return iter([FakeEmbedding(row) for row in self.rows])

    class FakeEmbedding:
        def __init__(self, row) -> None:
            self.row = row

        def astype(self, _type):
            return self

        def tolist(self):
            return self.row

    monkeypatch.setitem(
        sys.modules,
        "sentence_transformers",
        SimpleNamespace(SentenceTransformer=FakeSentenceTransformer),
    )

    model = SentenceTransformerEmbeddingModel("example-local-model", local_files_only=True)

    assert model.name == "sentence-transformers:example-local-model"
    assert model.embed_texts(["one", "two"]) == [[1.0, 0.0], [0.0, 1.0]]


def test_embedding_model_override_is_used() -> None:
    model = HashingEmbeddingModel(dimensions=8)
    set_embedding_model_override(model)

    try:
        assert get_embedding_model() is model
    finally:
        set_embedding_model_override(None)


def test_retrieve_for_requirement_endpoint_returns_top_ranked_chunks(
    client: TestClient,
) -> None:
    evidence_document = create_chunked_evidence_document(client)

    response = client.get(
        f"/api/v1/evidence-documents/{evidence_document['id']}/retrieval/A13-11?top_k=2"
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    result = body["results"][0]
    assert result["requirement_code"] == "A13-11"
    assert result["requirement_title"] == "Retention period or criteria"
    assert len(result["chunks"]) == 2
    assert result["chunks"][0]["rank"] == 1
    assert "retention period is 24 months" in result["chunks"][0]["text"].lower()


def test_retrieve_for_requirements_endpoint_accepts_multiple_codes(
    client: TestClient,
) -> None:
    evidence_document = create_chunked_evidence_document(client)

    response = client.post(
        f"/api/v1/evidence-documents/{evidence_document['id']}/retrieval",
        json={"requirement_codes": ["A13-01", "A13-11"], "top_k": 1},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    assert [result["requirement_code"] for result in body["results"]] == ["A13-01", "A13-11"]
    assert all(len(result["chunks"]) == 1 for result in body["results"])


def test_retrieval_endpoint_requires_existing_chunks(client: TestClient) -> None:
    response = client.post(
        "/api/v1/evidence-documents",
        json={"title": "No chunks yet", "text": "Retention period is 24 months."},
    )
    evidence_document = response.json()

    retrieval_response = client.get(
        f"/api/v1/evidence-documents/{evidence_document['id']}/retrieval/A13-11"
    )

    assert retrieval_response.status_code == 422
    assert retrieval_response.json()["detail"] == (
        "Evidence document has no chunks. Create chunks before retrieval."
    )


def test_retrieval_endpoint_returns_404_for_unknown_requirement(client: TestClient) -> None:
    evidence_document = create_chunked_evidence_document(client)

    response = client.get(
        f"/api/v1/evidence-documents/{evidence_document['id']}/retrieval/UNKNOWN"
    )

    assert response.status_code == 404


def test_retrieval_endpoint_returns_404_for_unknown_evidence_document(
    client: TestClient,
) -> None:
    response = client.get(
        "/api/v1/evidence-documents/00000000-0000-0000-0000-000000000000/retrieval/A13-11"
    )

    assert response.status_code == 404
