from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.retrieval import RetrievedEvidenceChunk


class Verdict(StrEnum):
    supported = "supported"
    partially_supported = "partially_supported"
    not_supported = "not_supported"
    unclear = "unclear"


class JudgeRequest(BaseModel):
    top_k: int = Field(default=5, ge=1, le=20)


class JudgeModelOutput(BaseModel):
    verdict: Verdict
    evidence_chunk_ids: list[str] = Field(default_factory=list)
    explanation: str
    missing_info: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)


class RequirementJudgmentResponse(BaseModel):
    evidence_document_id: UUID
    requirement_code: str
    requirement_title: str
    article_ref: str
    verdict: Verdict
    evidence: list[RetrievedEvidenceChunk]
    explanation: str
    missing_info: list[str]
    confidence: float
    model_name: str
    prompt_version: str
