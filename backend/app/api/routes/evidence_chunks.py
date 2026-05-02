from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.models import EvidenceChunkModel
from app.db.session import get_db
from app.schemas.evidence_chunk import (
    EvidenceChunkCreateRequest,
    EvidenceChunkListResponse,
    EvidenceChunkResponse,
)
from app.services.evidence_chunks import (
    EvidenceChunkingError,
    create_chunks_for_evidence_document,
    get_chunk_paragraph_ids,
    list_evidence_chunks,
)
from app.services.evidence_documents import get_evidence_document

router = APIRouter(
    prefix="/evidence-documents/{evidence_document_id}/chunks",
    tags=["evidence_chunks"],
)


def to_evidence_chunk_response(chunk: EvidenceChunkModel) -> EvidenceChunkResponse:
    return EvidenceChunkResponse(
        id=chunk.id,
        evidence_document_id=chunk.evidence_document_id,
        chunk_id=chunk.chunk_id,
        index=chunk.index,
        start_paragraph_id=chunk.start_paragraph_id,
        end_paragraph_id=chunk.end_paragraph_id,
        start_paragraph_index=chunk.start_paragraph_index,
        end_paragraph_index=chunk.end_paragraph_index,
        paragraph_ids=get_chunk_paragraph_ids(chunk),
        text=chunk.text,
    )


@router.post("", response_model=EvidenceChunkListResponse, status_code=status.HTTP_201_CREATED)
def create_evidence_chunks(
    evidence_document_id: UUID,
    payload: EvidenceChunkCreateRequest,
    db: Session = Depends(get_db),
) -> EvidenceChunkListResponse:
    try:
        chunks = create_chunks_for_evidence_document(
            db,
            evidence_document_id=evidence_document_id,
            chunk_size=payload.chunk_size,
            overlap=payload.overlap,
        )
    except EvidenceChunkingError as exc:
        status_code = 404 if str(exc) == "Evidence document not found" else 422
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc

    items = [to_evidence_chunk_response(chunk) for chunk in chunks]
    return EvidenceChunkListResponse(items=items, count=len(items))


@router.get("", response_model=EvidenceChunkListResponse)
def retrieve_evidence_chunks(
    evidence_document_id: UUID,
    db: Session = Depends(get_db),
) -> EvidenceChunkListResponse:
    if get_evidence_document(db, evidence_document_id) is None:
        raise HTTPException(status_code=404, detail="Evidence document not found")

    chunks = list_evidence_chunks(db, evidence_document_id=evidence_document_id)
    items = [to_evidence_chunk_response(chunk) for chunk in chunks]
    return EvidenceChunkListResponse(items=items, count=len(items))
