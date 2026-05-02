from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.judgment import JudgeRequest, RequirementJudgmentResponse
from app.services.judging import JudgeError, judge_requirement
from app.services.ollama import OllamaError
from app.services.requirements import get_requirement_by_code
from app.services.retrieval import RetrievalError, retrieve_chunks_for_requirement

router = APIRouter(
    prefix="/evidence-documents/{evidence_document_id}/judgments",
    tags=["judgments"],
)


@router.post("/{requirement_code}", response_model=RequirementJudgmentResponse)
def judge_evidence_for_requirement(
    evidence_document_id: UUID,
    requirement_code: str,
    payload: JudgeRequest,
    db: Session = Depends(get_db),
) -> RequirementJudgmentResponse:
    requirement = get_requirement_by_code(requirement_code)
    if requirement is None:
        raise HTTPException(status_code=404, detail="Requirement not found")

    try:
        retrieval_result = retrieve_chunks_for_requirement(
            db,
            evidence_document_id=evidence_document_id,
            requirement=requirement,
            top_k=payload.top_k,
        )
        return judge_requirement(
            evidence_document_id=evidence_document_id,
            requirement=requirement,
            retrieval_result=retrieval_result,
        )
    except RetrievalError as exc:
        status_code = 404 if str(exc) == "Evidence document not found" else 422
        raise HTTPException(status_code=status_code, detail=str(exc)) from exc
    except OllamaError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except JudgeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
