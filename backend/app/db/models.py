from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class EvidenceDocumentModel(Base):
    __tablename__ = "evidence_documents"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False)
    filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    paragraphs: Mapped[list["EvidenceParagraphModel"]] = relationship(
        back_populates="evidence_document",
        cascade="all, delete-orphan",
        order_by="EvidenceParagraphModel.index",
    )
    chunks: Mapped[list["EvidenceChunkModel"]] = relationship(
        back_populates="evidence_document",
        cascade="all, delete-orphan",
        order_by="EvidenceChunkModel.index",
    )

    @property
    def paragraph_count(self) -> int:
        return len(self.paragraphs)


class EvidenceParagraphModel(Base):
    __tablename__ = "evidence_paragraphs"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    evidence_document_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evidence_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    paragraph_id: Mapped[str] = mapped_column(String(20), nullable=False)
    index: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)

    evidence_document: Mapped[EvidenceDocumentModel] = relationship(back_populates="paragraphs")


class EvidenceChunkModel(Base):
    __tablename__ = "evidence_chunks"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    evidence_document_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evidence_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    chunk_id: Mapped[str] = mapped_column(String(20), nullable=False)
    index: Mapped[int] = mapped_column(Integer, nullable=False)
    start_paragraph_id: Mapped[str] = mapped_column(String(20), nullable=False)
    end_paragraph_id: Mapped[str] = mapped_column(String(20), nullable=False)
    start_paragraph_index: Mapped[int] = mapped_column(Integer, nullable=False)
    end_paragraph_index: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)

    evidence_document: Mapped[EvidenceDocumentModel] = relationship(back_populates="chunks")


class AnalysisRunModel(Base):
    __tablename__ = "analysis_runs"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    evidence_document_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evidence_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="running")
    requirement_codes: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    top_k: Mapped[int] = mapped_column(Integer, nullable=False)
    embedding_model: Mapped[str] = mapped_column(String(100), nullable=False)
    llm_model: Mapped[str] = mapped_column(String(100), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(50), nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    evidence_document: Mapped[EvidenceDocumentModel] = relationship()
    retrieval_results: Mapped[list["RetrievalResultModel"]] = relationship(
        back_populates="analysis_run",
        cascade="all, delete-orphan",
    )
    judgments: Mapped[list["JudgmentModel"]] = relationship(
        back_populates="analysis_run",
        cascade="all, delete-orphan",
    )


class RetrievalResultModel(Base):
    __tablename__ = "retrieval_results"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    analysis_run_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    requirement_code: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    evidence_chunk_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evidence_chunks.id", ondelete="CASCADE"),
        nullable=False,
    )
    chunk_id: Mapped[str] = mapped_column(String(20), nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    paragraph_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)

    analysis_run: Mapped[AnalysisRunModel] = relationship(back_populates="retrieval_results")
    evidence_chunk: Mapped[EvidenceChunkModel] = relationship()


class JudgmentModel(Base):
    __tablename__ = "judgments"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    analysis_run_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("analysis_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    requirement_code: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    requirement_title: Mapped[str] = mapped_column(String(255), nullable=False)
    article_ref: Mapped[str] = mapped_column(String(80), nullable=False)
    verdict: Mapped[str] = mapped_column(String(40), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    missing_info: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    raw_llm_output: Mapped[str] = mapped_column(Text, nullable=False)
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(50), nullable=False)

    analysis_run: Mapped[AnalysisRunModel] = relationship(back_populates="judgments")
    citations: Mapped[list["JudgmentCitationModel"]] = relationship(
        back_populates="judgment",
        cascade="all, delete-orphan",
    )


class JudgmentCitationModel(Base):
    __tablename__ = "judgment_citations"

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    judgment_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("judgments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    evidence_chunk_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evidence_chunks.id", ondelete="CASCADE"),
        nullable=False,
    )
    chunk_id: Mapped[str] = mapped_column(String(20), nullable=False)
    paragraph_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)

    judgment: Mapped[JudgmentModel] = relationship(back_populates="citations")
    evidence_chunk: Mapped[EvidenceChunkModel] = relationship()
