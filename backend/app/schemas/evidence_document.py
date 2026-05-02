from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EvidenceDocumentSourceType(StrEnum):
    pasted_text = "pasted_text"
    text_file = "text_file"
    pdf_file = "pdf_file"


class EvidenceParagraph(BaseModel):
    id: str
    index: int
    text: str


class EvidenceDocumentCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = None
    text: str = Field(min_length=1)


class EvidenceDocumentResponse(BaseModel):
    id: UUID
    title: str
    source_type: EvidenceDocumentSourceType
    filename: str | None
    raw_text: str
    paragraph_count: int
    created_at: datetime


class EvidenceDocumentDetailResponse(EvidenceDocumentResponse):
    paragraphs: list[EvidenceParagraph]


class EvidenceDocumentListResponse(BaseModel):
    items: list[EvidenceDocumentResponse]
    count: int
