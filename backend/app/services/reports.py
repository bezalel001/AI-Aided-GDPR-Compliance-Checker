from collections import Counter

from app.db.models import AnalysisRunModel
from app.schemas.analysis_run import (
    StoredJudgmentCitationResponse,
    StoredJudgmentResponse,
)
from app.schemas.report import (
    AnalysisReportResponse,
    EvidenceCoverageItem,
    ReportGapItem,
    VerdictSummary,
)


def build_analysis_report(run: AnalysisRunModel) -> AnalysisReportResponse:
    judgments = sorted(run.judgments, key=lambda judgment: judgment.requirement_code)
    retrieval_counts = Counter(result.requirement_code for result in run.retrieval_results)
    verdict_counts = Counter(judgment.verdict for judgment in judgments)

    supported_count = verdict_counts["supported"]
    partially_supported_count = verdict_counts["partially_supported"]
    requirement_count = len(run.requirement_codes)
    coverage_percent = _calculate_coverage_percent(
        supported_count=supported_count,
        partially_supported_count=partially_supported_count,
        requirement_count=requirement_count,
    )

    stored_judgments = [_to_stored_judgment_response(judgment) for judgment in judgments]
    gaps = [
        ReportGapItem(
            requirement_code=judgment.requirement_code,
            requirement_title=judgment.requirement_title,
            article_ref=judgment.article_ref,
            verdict=judgment.verdict,
            missing_info=judgment.missing_info,
        )
        for judgment in judgments
        if judgment.verdict != "supported"
    ]

    return AnalysisReportResponse(
        analysis_run_id=run.id,
        evidence_document_id=run.evidence_document_id,
        status=run.status,
        created_at=run.created_at,
        completed_at=run.completed_at,
        requirement_count=requirement_count,
        verdict_summary=VerdictSummary(
            supported=supported_count,
            partially_supported=partially_supported_count,
            not_supported=verdict_counts["not_supported"],
            unclear=verdict_counts["unclear"],
        ),
        coverage_percent=coverage_percent,
        gap_count=len(gaps),
        gaps=gaps,
        evidence_coverage=[
            EvidenceCoverageItem(
                requirement_code=judgment.requirement_code,
                requirement_title=judgment.requirement_title,
                article_ref=judgment.article_ref,
                verdict=judgment.verdict,
                cited_chunk_count=len(judgment.citations),
                retrieved_chunk_count=retrieval_counts[judgment.requirement_code],
            )
            for judgment in judgments
        ],
        judgments=stored_judgments,
        embedding_model=run.embedding_model,
        llm_model=run.llm_model,
        prompt_version=run.prompt_version,
    )


def _calculate_coverage_percent(
    *,
    supported_count: int,
    partially_supported_count: int,
    requirement_count: int,
) -> float:
    if requirement_count == 0:
        return 0.0

    weighted_coverage = supported_count + (partially_supported_count * 0.5)
    return round((weighted_coverage / requirement_count) * 100, 2)


def _to_stored_judgment_response(judgment) -> StoredJudgmentResponse:
    citations = sorted(judgment.citations, key=lambda citation: citation.chunk_id)
    return StoredJudgmentResponse(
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
            for citation in citations
        ],
    )
