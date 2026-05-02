from uuid import UUID

from pydantic import BaseModel, Field


class EvidenceChunkCreateRequest(BaseModel):
    chunk_size: int = Field(default=2, ge=1, le=20)
    overlap: int = Field(default=0, ge=0, le=19)


class EvidenceChunkResponse(BaseModel):
    id: UUID
    evidence_document_id: UUID
    chunk_id: str
    index: int
    start_paragraph_id: str
    end_paragraph_id: str
    start_paragraph_index: int
    end_paragraph_index: int
    paragraph_ids: list[str]
    text: str


class EvidenceChunkListResponse(BaseModel):
    items: list[EvidenceChunkResponse]
    count: int
