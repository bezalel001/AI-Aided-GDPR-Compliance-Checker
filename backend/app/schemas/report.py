from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.analysis_run import StoredJudgmentResponse


class VerdictSummary(BaseModel):
    supported: int = 0
    partially_supported: int = 0
    not_supported: int = 0
    unclear: int = 0


class ReportGapItem(BaseModel):
    requirement_code: str
    requirement_title: str
    article_ref: str
    verdict: str
    missing_info: list[str]


class EvidenceCoverageItem(BaseModel):
    requirement_code: str
    requirement_title: str
    article_ref: str
    verdict: str
    cited_chunk_count: int
    retrieved_chunk_count: int


class AnalysisReportResponse(BaseModel):
    analysis_run_id: UUID
    evidence_document_id: UUID
    status: str
    created_at: datetime
    completed_at: datetime | None
    requirement_count: int
    verdict_summary: VerdictSummary
    coverage_percent: float = Field(ge=0.0, le=100.0)
    gap_count: int
    gaps: list[ReportGapItem]
    evidence_coverage: list[EvidenceCoverageItem]
    judgments: list[StoredJudgmentResponse]
    embedding_model: str
    llm_model: str
    prompt_version: str
