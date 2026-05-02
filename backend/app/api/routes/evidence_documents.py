from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.db.models import EvidenceDocumentModel
from app.db.session import get_db
from app.schemas.evidence_document import (
    EvidenceDocumentCreateRequest,
    EvidenceDocumentDetailResponse,
    EvidenceDocumentListResponse,
    EvidenceDocumentResponse,
    EvidenceDocumentSourceType,
)
from app.services.evidence_documents import (
    EvidenceDocumentIngestionError,
    create_evidence_document,
    extract_pdf_text,
    get_evidence_document,
    list_evidence_documents,
)

router = APIRouter(prefix="/evidence-documents", tags=["evidence_documents"])


def to_evidence_document_response(document: EvidenceDocumentModel) -> EvidenceDocumentResponse:
    return EvidenceDocumentResponse(
        id=document.id,
        title=document.title,
        source_type=EvidenceDocumentSourceType(document.source_type),
        filename=document.filename,
        raw_text=document.raw_text,
        paragraph_count=document.paragraph_count,
        created_at=document.created_at,
    )


def to_evidence_document_detail_response(
    document: EvidenceDocumentModel,
) -> EvidenceDocumentDetailResponse:
    return EvidenceDocumentDetailResponse(
        **to_evidence_document_response(document).model_dump(),
        paragraphs=[
            {"id": paragraph.paragraph_id, "index": paragraph.index, "text": paragraph.text}
            for paragraph in document.paragraphs
        ],
    )


@router.post("", response_model=EvidenceDocumentDetailResponse, status_code=status.HTTP_201_CREATED)
def create_text_evidence_document(
    payload: EvidenceDocumentCreateRequest,
    db: Session = Depends(get_db),
) -> EvidenceDocumentDetailResponse:
    try:
        document = create_evidence_document(
            db=db,
            text=payload.text,
            title=payload.title,
            source_type=EvidenceDocumentSourceType.pasted_text,
        )
    except EvidenceDocumentIngestionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return to_evidence_document_detail_response(document)


@router.post("/upload", response_model=EvidenceDocumentDetailResponse, status_code=status.HTTP_201_CREATED)
async def upload_evidence_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> EvidenceDocumentDetailResponse:
    content = await file.read()

    if file.content_type in {"text/plain", "application/octet-stream"}:
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise HTTPException(status_code=422, detail="Uploaded text file must be UTF-8 encoded") from exc
        source_type = EvidenceDocumentSourceType.text_file
    elif file.content_type == "application/pdf":
        try:
            text = extract_pdf_text(content)
        except EvidenceDocumentIngestionError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        source_type = EvidenceDocumentSourceType.pdf_file
    else:
        raise HTTPException(status_code=415, detail="Only plain text and PDF uploads are supported")

    try:
        document = create_evidence_document(
            db=db,
            text=text,
            title=file.filename,
            filename=file.filename,
            source_type=source_type,
        )
    except EvidenceDocumentIngestionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return to_evidence_document_detail_response(document)


@router.get("", response_model=EvidenceDocumentListResponse)
def retrieve_evidence_documents(db: Session = Depends(get_db)) -> EvidenceDocumentListResponse:
    documents = [
        to_evidence_document_response(document) for document in list_evidence_documents(db)
    ]
    return EvidenceDocumentListResponse(items=documents, count=len(documents))


@router.get("/{evidence_document_id}", response_model=EvidenceDocumentDetailResponse)
def retrieve_evidence_document(
    evidence_document_id: UUID,
    db: Session = Depends(get_db),
) -> EvidenceDocumentDetailResponse:
    document = get_evidence_document(db, evidence_document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Evidence document not found")

    return to_evidence_document_detail_response(document)
