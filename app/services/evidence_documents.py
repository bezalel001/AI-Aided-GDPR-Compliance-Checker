import re
from io import BytesIO
from uuid import UUID, uuid4

from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    AnalysisRunModel,
    EvidenceChunkModel,
    EvidenceDocumentModel,
    EvidenceParagraphModel,
)
from app.schemas.evidence_document import EvidenceDocumentSourceType, EvidenceParagraph


class EvidenceDocumentIngestionError(ValueError):
    """Raised when submitted evidence document content cannot be ingested."""


def normalize_text(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = re.sub(r"[ \t]+", " ", normalized)
    normalized = re.sub(r" *\n *", "\n", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def split_paragraphs(text: str) -> tuple[EvidenceParagraph, ...]:
    normalized = normalize_text(text)
    if not normalized:
        raise EvidenceDocumentIngestionError("Evidence document text is empty after normalization")

    parts = [part.strip() for part in re.split(r"\n\s*\n", normalized) if part.strip()]
    return tuple(
        EvidenceParagraph(id=f"p{index:04d}", index=index, text=part)
        for index, part in enumerate(parts, start=1)
    )


def extract_pdf_text(content: bytes) -> str:
    try:
        reader = PdfReader(BytesIO(content))
        page_text = [page.extract_text() or "" for page in reader.pages]
    except Exception as exc:
        raise EvidenceDocumentIngestionError("Could not extract text from uploaded PDF") from exc

    extracted = normalize_text("\n\n".join(text for text in page_text if text.strip()))
    if not extracted:
        raise EvidenceDocumentIngestionError("Uploaded PDF does not contain extractable text")

    return extracted


def create_evidence_document(
    *,
    db: Session,
    text: str,
    source_type: EvidenceDocumentSourceType,
    title: str | None = None,
    filename: str | None = None,
) -> EvidenceDocumentModel:
    normalized = normalize_text(text)
    paragraphs = split_paragraphs(normalized)
    evidence_document = EvidenceDocumentModel(
        id=uuid4(),
        title=title or filename or "Untitled evidence document",
        source_type=source_type.value,
        filename=filename,
        raw_text=normalized,
        paragraphs=[
            EvidenceParagraphModel(
                id=uuid4(),
                paragraph_id=paragraph.id,
                index=paragraph.index,
                text=paragraph.text,
            )
            for paragraph in paragraphs
        ],
    )
    db.add(evidence_document)
    db.commit()
    db.refresh(evidence_document)
    return evidence_document


def list_evidence_documents(db: Session) -> list[EvidenceDocumentModel]:
    statement = (
        select(EvidenceDocumentModel)
        .options(selectinload(EvidenceDocumentModel.paragraphs))
        .order_by(EvidenceDocumentModel.created_at.desc())
    )
    return list(db.scalars(statement).all())


def get_evidence_document(db: Session, evidence_document_id: UUID) -> EvidenceDocumentModel | None:
    statement = (
        select(EvidenceDocumentModel)
        .options(selectinload(EvidenceDocumentModel.paragraphs))
        .where(EvidenceDocumentModel.id == evidence_document_id)
    )
    return db.scalars(statement).first()


def clear_evidence_documents(db: Session) -> None:
    db.query(AnalysisRunModel).delete()
    db.query(EvidenceChunkModel).delete()
    db.query(EvidenceParagraphModel).delete()
    db.query(EvidenceDocumentModel).delete()
    db.commit()
