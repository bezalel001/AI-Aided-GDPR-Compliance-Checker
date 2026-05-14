from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.db.models import (
    AnalysisRunModel,
    JudgmentCitationModel,
    JudgmentModel,
    RetrievalResultModel,
)
from app.schemas.analysis_run import (
    AnalysisRunListItemResponse,
    AnalysisRunResponse,
    AnalysisRunResultResponse,
    StoredJudgmentCitationResponse,
    StoredJudgmentResponse,
    StoredRetrievalResultResponse,
)
from app.schemas.requirement import Requirement
from app.services.embeddings import get_embedding_model
from app.services.judging import JudgeError, execute_judge
from app.services.ollama import OllamaError
from app.services.requirements import get_requirement_by_code, load_active_requirements
from app.services.retrieval import RetrievalError, retrieve_chunks_for_requirement


class AnalysisRunError(ValueError):
    """Raised when an analysis run cannot be created or loaded."""


def resolve_requirements(requirement_codes: list[str] | None) -> list[Requirement]:
    if not requirement_codes:
        return list(load_active_requirements())

    requirements: list[Requirement] = []
    for code in requirement_codes:
        requirement = get_requirement_by_code(code)
        if requirement is None:
            raise AnalysisRunError(f"Requirement not found: {code}")
        requirements.append(requirement)
    return requirements


def create_analysis_run(
    db: Session,
    *,
    evidence_document_id: UUID,
    requirement_codes: list[str] | None,
    top_k: int,
) -> AnalysisRunModel:
    requirements = resolve_requirements(requirement_codes)
    embedding_model = get_embedding_model()
    run = AnalysisRunModel(
        id=uuid4(),
        evidence_document_id=evidence_document_id,
        status="queued",
        requirement_codes=[requirement.code for requirement in requirements],
        top_k=top_k,
        embedding_model=embedding_model.name,
        llm_model=settings.ollama_model,
        prompt_version=settings.judge_prompt_version,
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def process_analysis_run(db: Session, run_id: UUID) -> AnalysisRunModel:
    run = get_analysis_run(db, run_id)
    if run is None:
        raise AnalysisRunError(f"Analysis run not found: {run_id}")

    requirements = resolve_requirements(run.requirement_codes)
    embedding_model = get_embedding_model()
    run.status = "running"
    run.error_message = None
    db.commit()
    db.refresh(run)
    try:
        for requirement in requirements:
            retrieval_result = retrieve_chunks_for_requirement(
                db,
                evidence_document_id=run.evidence_document_id,
                requirement=requirement,
                top_k=run.top_k,
                embedding_model=embedding_model,
            )
            _store_retrieval_results(db, run.id, retrieval_result.chunks, requirement.code)

            judge_execution = execute_judge(
                requirement=requirement,
                retrieval_result=retrieval_result,
            )
            _store_judgment(
                db,
                run.id,
                requirement,
                judge_execution,
                retrieval_result.chunks,
            )

        run.status = "completed"
        run.completed_at = datetime.now(UTC)
        db.commit()
    except (RetrievalError, JudgeError, OllamaError, AnalysisRunError) as exc:
        run.status = "failed"
        run.error_message = str(exc)
        run.completed_at = datetime.now(UTC)
        db.commit()
        raise

    return get_analysis_run(db, run.id) or run


def process_analysis_run_safely(db: Session, run_id: UUID) -> None:
    try:
        process_analysis_run(db, run_id)
    except (RetrievalError, JudgeError, OllamaError, AnalysisRunError):
        # The run itself stores the failure status and error message.
        return


def _store_retrieval_results(db, run_id, chunks, requirement_code: str) -> None:
    db.add_all(
        [
            RetrievalResultModel(
                id=uuid4(),
                analysis_run_id=run_id,
                requirement_code=requirement_code,
                evidence_chunk_id=chunk.evidence_chunk_db_id,
                chunk_id=chunk.chunk_id,
                rank=chunk.rank,
                score=chunk.score,
                paragraph_ids=chunk.paragraph_ids,
                text=chunk.text,
            )
            for chunk in chunks
        ]
    )
    db.commit()


def _store_judgment(db, run_id, requirement, judge_execution, retrieved_chunks) -> None:
    output = judge_execution.output
    judgment = JudgmentModel(
        id=uuid4(),
        analysis_run_id=run_id,
        requirement_code=requirement.code,
        requirement_title=requirement.title,
        article_ref=requirement.article_ref,
        verdict=output.verdict.value,
        explanation=output.explanation,
        missing_info=output.missing_info,
        confidence=output.confidence,
        raw_llm_output=judge_execution.raw_output,
        model_name=judge_execution.model_name,
        prompt_version=judge_execution.prompt_version,
    )
    cited_chunks = [
        chunk for chunk in retrieved_chunks if chunk.chunk_id in output.evidence_chunk_ids
    ]
    judgment.citations = [
        JudgmentCitationModel(
            id=uuid4(),
            evidence_chunk_id=chunk.evidence_chunk_db_id,
            chunk_id=chunk.chunk_id,
            paragraph_ids=chunk.paragraph_ids,
            text=chunk.text,
        )
        for chunk in cited_chunks
    ]
    db.add(judgment)
    db.commit()


def get_analysis_run(db: Session, run_id: UUID) -> AnalysisRunModel | None:
    statement = (
        select(AnalysisRunModel)
        .options(
            selectinload(AnalysisRunModel.retrieval_results),
            selectinload(AnalysisRunModel.judgments).selectinload(JudgmentModel.citations),
        )
        .where(AnalysisRunModel.id == run_id)
    )
    return db.scalars(statement).first()


def list_analysis_runs(db: Session, *, limit: int = 25) -> list[AnalysisRunModel]:
    statement = (
        select(AnalysisRunModel)
        .options(selectinload(AnalysisRunModel.evidence_document))
        .order_by(desc(AnalysisRunModel.created_at))
        .limit(limit)
    )
    return list(db.scalars(statement))


def to_analysis_run_response(run: AnalysisRunModel) -> AnalysisRunResponse:
    return AnalysisRunResponse(
        id=run.id,
        evidence_document_id=run.evidence_document_id,
        status=run.status,
        requirement_codes=run.requirement_codes,
        top_k=run.top_k,
        embedding_model=run.embedding_model,
        llm_model=run.llm_model,
        prompt_version=run.prompt_version,
        error_message=run.error_message,
        created_at=run.created_at,
        completed_at=run.completed_at,
    )


def to_analysis_run_list_item_response(run: AnalysisRunModel) -> AnalysisRunListItemResponse:
    base = to_analysis_run_response(run).model_dump()
    return AnalysisRunListItemResponse(
        **base,
        evidence_document_title=run.evidence_document.title,
    )


def to_analysis_run_result_response(run: AnalysisRunModel) -> AnalysisRunResultResponse:
    base = to_analysis_run_response(run).model_dump()
    return AnalysisRunResultResponse(
        **base,
        retrieval_results=[
            StoredRetrievalResultResponse(
                requirement_code=result.requirement_code,
                chunk_id=result.chunk_id,
                evidence_chunk_id=result.evidence_chunk_id,
                rank=result.rank,
                score=result.score,
                paragraph_ids=result.paragraph_ids,
                text=result.text,
            )
            for result in sorted(
                run.retrieval_results,
                key=lambda result: (result.requirement_code, result.rank),
            )
        ],
        judgments=[
            StoredJudgmentResponse(
                requirement_code=judgment.requirement_code,
                requirement_title=judgment.requirement_title,
                article_ref=judgment.article_ref,
                verdict=judgment.verdict,
                explanation=judgment.explanation,
                missing_info=judgment.missing_info,
                confidence=judgment.confidence,
                model_name=judgment.model_name,
                prompt_version=judgment.prompt_version,
                citations=[
                    StoredJudgmentCitationResponse(
                        chunk_id=citation.chunk_id,
                        evidence_chunk_id=citation.evidence_chunk_id,
                        paragraph_ids=citation.paragraph_ids,
                        text=citation.text,
                    )
                    for citation in sorted(
                        judgment.citations,
                        key=lambda citation: citation.chunk_id,
                    )
                ],
            )
            for judgment in sorted(run.judgments, key=lambda judgment: judgment.requirement_code)
        ],
    )
