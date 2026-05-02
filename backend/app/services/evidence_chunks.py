from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import EvidenceChunkModel, EvidenceDocumentModel, EvidenceParagraphModel


class EvidenceChunkingError(ValueError):
    """Raised when evidence chunks cannot be created for a document."""


def build_paragraph_windows(
    paragraphs: list[EvidenceParagraphModel],
    *,
    chunk_size: int,
    overlap: int,
) -> list[list[EvidenceParagraphModel]]:
    if chunk_size < 1:
        raise EvidenceChunkingError("chunk_size must be at least 1")
    if overlap < 0:
        raise EvidenceChunkingError("overlap must be at least 0")
    if overlap >= chunk_size:
        raise EvidenceChunkingError("overlap must be smaller than chunk_size")
    if not paragraphs:
        raise EvidenceChunkingError("Evidence document has no paragraphs to chunk")

    step = chunk_size - overlap
    return [paragraphs[index : index + chunk_size] for index in range(0, len(paragraphs), step)]


def create_chunks_for_evidence_document(
    db: Session,
    *,
    evidence_document_id: UUID,
    chunk_size: int = 2,
    overlap: int = 0,
) -> list[EvidenceChunkModel]:
    document = db.scalars(
        select(EvidenceDocumentModel)
        .options(selectinload(EvidenceDocumentModel.paragraphs))
        .where(EvidenceDocumentModel.id == evidence_document_id)
    ).first()
    if document is None:
        raise EvidenceChunkingError("Evidence document not found")

    paragraphs = sorted(document.paragraphs, key=lambda paragraph: paragraph.index)
    windows = build_paragraph_windows(paragraphs, chunk_size=chunk_size, overlap=overlap)

    db.query(EvidenceChunkModel).filter(
        EvidenceChunkModel.evidence_document_id == evidence_document_id
    ).delete()

    chunks = [
        EvidenceChunkModel(
            id=uuid4(),
            evidence_document_id=evidence_document_id,
            chunk_id=f"c{index:04d}",
            index=index,
            start_paragraph_id=window[0].paragraph_id,
            end_paragraph_id=window[-1].paragraph_id,
            start_paragraph_index=window[0].index,
            end_paragraph_index=window[-1].index,
            text="\n\n".join(paragraph.text for paragraph in window),
        )
        for index, window in enumerate(windows, start=1)
    ]
    db.add_all(chunks)
    db.commit()

    return list_evidence_chunks(db, evidence_document_id=evidence_document_id)


def list_evidence_chunks(
    db: Session,
    *,
    evidence_document_id: UUID,
) -> list[EvidenceChunkModel]:
    statement = (
        select(EvidenceChunkModel)
        .where(EvidenceChunkModel.evidence_document_id == evidence_document_id)
        .order_by(EvidenceChunkModel.index)
    )
    return list(db.scalars(statement).all())


def get_chunk_paragraph_ids(chunk: EvidenceChunkModel) -> list[str]:
    return [
        f"p{paragraph_index:04d}"
        for paragraph_index in range(chunk.start_paragraph_index, chunk.end_paragraph_index + 1)
    ]
