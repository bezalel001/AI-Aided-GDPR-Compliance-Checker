from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, Uuid, func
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
