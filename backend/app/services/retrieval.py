from uuid import UUID

from sqlalchemy.orm import Session

from app.schemas.requirement import Requirement
from app.schemas.retrieval import RequirementRetrievalResult, RetrievedEvidenceChunk
from app.services.embeddings import EmbeddingModel, HashingEmbeddingModel, cosine_similarity
from app.services.evidence_chunks import get_chunk_paragraph_ids, list_evidence_chunks
from app.services.evidence_documents import get_evidence_document


class RetrievalError(ValueError):
    """Raised when retrieval cannot be performed."""


def build_requirement_query(requirement: Requirement) -> str:
    return " ".join(
        [
            requirement.title,
            requirement.category,
            requirement.text,
            requirement.expected_evidence,
            requirement.missing_info_hints,
        ]
    )


def retrieve_chunks_for_requirement(
    db: Session,
    *,
    evidence_document_id: UUID,
    requirement: Requirement,
    top_k: int,
    embedding_model: EmbeddingModel | None = None,
) -> RequirementRetrievalResult:
    if get_evidence_document(db, evidence_document_id) is None:
        raise RetrievalError("Evidence document not found")

    chunks = list_evidence_chunks(db, evidence_document_id=evidence_document_id)
    if not chunks:
        raise RetrievalError("Evidence document has no chunks. Create chunks before retrieval.")

    model = embedding_model or HashingEmbeddingModel()
    query_text = build_requirement_query(requirement)
    embeddings = model.embed_texts([query_text, *[chunk.text for chunk in chunks]])
    query_embedding = embeddings[0]
    chunk_embeddings = embeddings[1:]

    scored_chunks = sorted(
        [
            (chunk, cosine_similarity(query_embedding, chunk_embedding))
            for chunk, chunk_embedding in zip(chunks, chunk_embeddings)
        ],
        key=lambda item: item[1],
        reverse=True,
    )

    retrieved = [
        RetrievedEvidenceChunk(
            chunk_id=chunk.chunk_id,
            evidence_chunk_db_id=chunk.id,
            score=round(score, 6),
            rank=rank,
            paragraph_ids=get_chunk_paragraph_ids(chunk),
            text=chunk.text,
        )
        for rank, (chunk, score) in enumerate(scored_chunks[:top_k], start=1)
    ]

    return RequirementRetrievalResult(
        requirement_code=requirement.code,
        requirement_title=requirement.title,
        article_ref=requirement.article_ref,
        query_text=query_text,
        top_k=top_k,
        chunks=retrieved,
    )
