from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field


class AnalysisRunStatus(StrEnum):
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"


class AnalysisRunCreateRequest(BaseModel):
    evidence_document_id: UUID
    requirement_codes: list[str] | None = None
    top_k: int = Field(default=5, ge=1, le=20)


class StoredRetrievalResultResponse(BaseModel):
    requirement_code: str
    chunk_id: str
    evidence_chunk_id: UUID
    rank: int
    score: float
    paragraph_ids: list[str]
    text: str


class StoredJudgmentCitationResponse(BaseModel):
    chunk_id: str
    evidence_chunk_id: UUID
    paragraph_ids: list[str]
    text: str


class StoredJudgmentResponse(BaseModel):
    requirement_code: str
    requirement_title: str
    article_ref: str
    verdict: str
    explanation: str
    missing_info: list[str]
    confidence: float
    model_name: str
    prompt_version: str
    citations: list[StoredJudgmentCitationResponse]


class AnalysisRunResponse(BaseModel):
    id: UUID
    evidence_document_id: UUID
    status: AnalysisRunStatus
    requirement_codes: list[str]
    top_k: int
    embedding_model: str
    llm_model: str
    prompt_version: str
    error_message: str | None
    created_at: datetime
    completed_at: datetime | None


class AnalysisRunListItemResponse(AnalysisRunResponse):
    evidence_document_title: str


class AnalysisRunListResponse(BaseModel):
    items: list[AnalysisRunListItemResponse]
    count: int


class AnalysisRunResultResponse(AnalysisRunResponse):
    retrieval_results: list[StoredRetrievalResultResponse]
    judgments: list[StoredJudgmentResponse]
