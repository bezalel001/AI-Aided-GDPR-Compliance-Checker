from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.retrieval import RetrievalRequest, RetrievalResponse
from app.services.requirements import get_requirement_by_code, load_active_requirements
from app.services.retrieval import RetrievalError, retrieve_chunks_for_requirement

router = APIRouter(
    prefix="/evidence-documents/{evidence_document_id}/retrieval",
    tags=["retrieval"],
)


@router.post("", response_model=RetrievalResponse)
def retrieve_for_requirements(
    evidence_document_id: UUID,
    payload: RetrievalRequest,
    db: Session = Depends(get_db),
) -> RetrievalResponse:
    if payload.requirement_codes:
        requirements = []
        for code in payload.requirement_codes:
            requirement = get_requirement_by_code(code)
            if requirement is None:
                raise HTTPException(status_code=404, detail=f"Requirement not found: {code}")
            requirements.append(requirement)
    else:
        requirements = list(load_active_requirements())

    try:
        results = [
            retrieve_chunks_for_requirement(
                db,
                evidence_document_id=evidence_document_id,
                requirement=requirement,
                top_k=payload.top_k,
            )
            for requirement in requirements
        ]
    except RetrievalError as exc:
        status_code = 404 if str(exc) == "Evidence document not found" else 422
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc

    return RetrievalResponse(
        evidence_document_id=evidence_document_id,
        results=results,
        count=len(results),
    )


@router.get("/{requirement_code}", response_model=RetrievalResponse)
def retrieve_for_requirement(
    evidence_document_id: UUID,
    requirement_code: str,
    top_k: int = Query(default=5, ge=1, le=20),
    db: Session = Depends(get_db),
) -> RetrievalResponse:
    requirement = get_requirement_by_code(requirement_code)
    if requirement is None:
        raise HTTPException(status_code=404, detail="Requirement not found")

    try:
        result = retrieve_chunks_for_requirement(
            db,
            evidence_document_id=evidence_document_id,
            requirement=requirement,
            top_k=top_k,
        )
    except RetrievalError as exc:
        status_code = 404 if str(exc) == "Evidence document not found" else 422
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc

    return RetrievalResponse(
        evidence_document_id=evidence_document_id,
        results=[result],
        count=1,
    )
