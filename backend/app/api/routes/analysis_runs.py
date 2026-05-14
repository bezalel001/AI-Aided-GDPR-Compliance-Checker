from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.analysis_run import (
    AnalysisRunCreateRequest,
    AnalysisRunListResponse,
    AnalysisRunResponse,
    AnalysisRunResultResponse,
)
from app.schemas.report import AnalysisReportResponse
from app.services.analysis_runs import (
    AnalysisRunError,
    create_analysis_run,
    get_analysis_run,
    list_analysis_runs,
    process_analysis_run_safely,
    to_analysis_run_list_item_response,
    to_analysis_run_response,
    to_analysis_run_result_response,
)
from app.services.reports import build_analysis_report

router = APIRouter(prefix="/analysis-runs", tags=["analysis_runs"])


@router.post("", response_model=AnalysisRunResponse, status_code=status.HTTP_201_CREATED)
def start_analysis_run(
    payload: AnalysisRunCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> AnalysisRunResponse:
    try:
        run = create_analysis_run(
            db,
            evidence_document_id=payload.evidence_document_id,
            requirement_codes=payload.requirement_codes,
            top_k=payload.top_k,
        )
    except AnalysisRunError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    background_tasks.add_task(process_analysis_run_safely, db, run.id)

    return to_analysis_run_response(run)


@router.get("", response_model=AnalysisRunListResponse)
def retrieve_analysis_runs(
    limit: int = 25,
    db: Session = Depends(get_db),
) -> AnalysisRunListResponse:
    bounded_limit = max(1, min(limit, 100))
    runs = list_analysis_runs(db, limit=bounded_limit)
    items = [to_analysis_run_list_item_response(run) for run in runs]
    return AnalysisRunListResponse(items=items, count=len(items))


@router.get("/{run_id}", response_model=AnalysisRunResponse)
def retrieve_analysis_run(
    run_id: UUID,
    db: Session = Depends(get_db),
) -> AnalysisRunResponse:
    run = get_analysis_run(db, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Analysis run not found")
    return to_analysis_run_response(run)


@router.get("/{run_id}/results", response_model=AnalysisRunResultResponse)
def retrieve_analysis_run_results(
    run_id: UUID,
    db: Session = Depends(get_db),
) -> AnalysisRunResultResponse:
    run = get_analysis_run(db, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Analysis run not found")
    if run.status != "completed":
        raise HTTPException(status_code=409, detail="Analysis run has not completed")
    return to_analysis_run_result_response(run)


@router.get("/{run_id}/report", response_model=AnalysisReportResponse)
def retrieve_analysis_report(
    run_id: UUID,
    db: Session = Depends(get_db),
) -> AnalysisReportResponse:
    run = get_analysis_run(db, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Analysis run not found")
    if run.status != "completed":
        raise HTTPException(status_code=409, detail="Analysis run has not completed")
    return build_analysis_report(run)
