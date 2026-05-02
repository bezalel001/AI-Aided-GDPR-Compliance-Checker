from uuid import UUID

from pydantic import BaseModel, Field


class RetrievalRequest(BaseModel):
    requirement_codes: list[str] | None = None
    top_k: int = Field(default=5, ge=1, le=20)


class RetrievedEvidenceChunk(BaseModel):
    chunk_id: str
    evidence_chunk_db_id: UUID
    score: float
    rank: int
    paragraph_ids: list[str]
    text: str


class RequirementRetrievalResult(BaseModel):
    requirement_code: str
    requirement_title: str
    article_ref: str
    query_text: str
    top_k: int
    chunks: list[RetrievedEvidenceChunk]


class RetrievalResponse(BaseModel):
    evidence_document_id: UUID
    results: list[RequirementRetrievalResult]
    count: int
