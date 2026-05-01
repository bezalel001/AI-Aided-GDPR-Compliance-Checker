from io import BytesIO

from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

from app.services.evidence_documents import (
    extract_pdf_text,
    normalize_text,
    split_paragraphs,
)


def make_pdf_bytes(text: str) -> bytes:
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(72, 720, text)
    pdf.save()
    return buffer.getvalue()


def test_normalize_text_standardizes_whitespace() -> None:
    text = " First paragraph. \r\n\r\n\r\n Second\tparagraph. "

    assert normalize_text(text) == "First paragraph.\n\nSecond paragraph."


def test_split_paragraphs_assigns_stable_paragraph_ids() -> None:
    paragraphs = split_paragraphs("First paragraph.\n\nSecond paragraph.")

    assert [paragraph.id for paragraph in paragraphs] == ["p0001", "p0002"]
    assert [paragraph.index for paragraph in paragraphs] == [1, 2]


def test_extract_pdf_text_returns_text_from_pdf() -> None:
    text = extract_pdf_text(make_pdf_bytes("Privacy notice PDF text"))

    assert "Privacy notice PDF text" in text


def test_create_text_evidence_document_endpoint_stores_normalized_paragraphs(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/evidence-documents",
        json={
            "title": "Example Notice",
            "text": "Who we are\n\nWe are ExampleCo.\n\nContact us at privacy@example.com.",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Example Notice"
    assert body["source_type"] == "pasted_text"
    assert body["paragraph_count"] == 3
    assert body["paragraphs"][0] == {"id": "p0001", "index": 1, "text": "Who we are"}


def test_retrieve_evidence_document_endpoint_returns_existing_document(
    client: TestClient,
) -> None:
    created = client.post(
        "/api/v1/evidence-documents",
        json={"title": "Example Notice", "text": "First.\n\nSecond."},
    ).json()

    response = client.get(f"/api/v1/evidence-documents/{created['id']}")

    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_list_evidence_documents_endpoint_returns_documents(client: TestClient) -> None:
    client.post("/api/v1/evidence-documents", json={"title": "A", "text": "First."})
    client.post("/api/v1/evidence-documents", json={"title": "B", "text": "Second."})

    response = client.get("/api/v1/evidence-documents")

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    assert {item["title"] for item in body["items"]} == {"A", "B"}


def test_upload_text_evidence_document_endpoint_accepts_utf8_text_file(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/evidence-documents/upload",
        files={"file": ("notice.txt", b"First paragraph.\n\nSecond paragraph.", "text/plain")},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["filename"] == "notice.txt"
    assert body["source_type"] == "text_file"
    assert body["paragraph_count"] == 2


def test_upload_pdf_evidence_document_endpoint_accepts_pdf_file(client: TestClient) -> None:
    response = client.post(
        "/api/v1/evidence-documents/upload",
        files={"file": ("notice.pdf", make_pdf_bytes("PDF privacy notice"), "application/pdf")},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["filename"] == "notice.pdf"
    assert body["source_type"] == "pdf_file"
    assert "PDF privacy notice" in body["raw_text"]


def test_upload_evidence_document_endpoint_rejects_unsupported_file(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/evidence-documents/upload",
        files={
            "file": (
                "notice.docx",
                b"doc",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )

    assert response.status_code == 415
