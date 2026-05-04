import csv
import json
import time
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.schemas.judgment import Verdict
from app.services.embeddings import HashingEmbeddingModel, get_embedding_model
from app.schemas.evidence_document import EvidenceDocumentSourceType
from app.services.evidence_chunks import create_chunks_for_evidence_document
from app.services.evidence_documents import create_evidence_document
from app.services.judging import JudgeClient, judge_requirement
from app.services.requirements import get_requirement_by_code
from app.services.retrieval import retrieve_chunks_for_requirement


@dataclass(frozen=True)
class EvaluationConfig:
    dataset_path: Path
    output_json_path: Path
    output_csv_path: Path | None = None
    judge_client: JudgeClient | None = None
    use_hashing_embeddings: bool = False


def run_evaluation(config: EvaluationConfig) -> dict:
    dataset = _load_dataset(config.dataset_path)
    started_at = time.perf_counter()
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    rows: list[dict] = []
    with SessionLocal() as db:
        for document in dataset["documents"]:
            rows.extend(_evaluate_document(db, document, dataset, config))

    metrics = _calculate_metrics(rows, runtime_seconds=time.perf_counter() - started_at)
    result = {
        "dataset": dataset["name"],
        "document_count": len(dataset["documents"]),
        "case_count": len(rows),
        "metrics": metrics,
        "cases": rows,
    }
    _write_json(config.output_json_path, result)
    if config.output_csv_path is not None:
        _write_csv(config.output_csv_path, rows)
    return result


def _evaluate_document(
    db: Session,
    document: dict,
    dataset: dict,
    config: EvaluationConfig,
) -> list[dict]:
    evidence_document = create_evidence_document(
        db=db,
        text=document["text"],
        title=document["title"],
        source_type=EvidenceDocumentSourceType.pasted_text,
    )
    create_chunks_for_evidence_document(
        db,
        evidence_document_id=evidence_document.id,
        chunk_size=dataset["chunk_size"],
        overlap=dataset["overlap"],
    )

    rows: list[dict] = []
    for label in document["labels"]:
        case_started_at = time.perf_counter()
        requirement = get_requirement_by_code(label["requirement_code"])
        if requirement is None:
            raise ValueError(f"Unknown requirement code in dataset: {label['requirement_code']}")

        embedding_model = HashingEmbeddingModel() if config.use_hashing_embeddings else get_embedding_model()
        retrieval_result = retrieve_chunks_for_requirement(
            db,
            evidence_document_id=evidence_document.id,
            requirement=requirement,
            top_k=dataset["top_k"],
            embedding_model=embedding_model,
        )
        judgment = judge_requirement(
            evidence_document_id=evidence_document.id,
            requirement=requirement,
            retrieval_result=retrieval_result,
            client=config.judge_client,
        )

        retrieved_chunk_ids = [chunk.chunk_id for chunk in retrieval_result.chunks]
        predicted_evidence_chunk_ids = [chunk.chunk_id for chunk in judgment.evidence]
        expected_evidence_chunk_ids = label["expected_evidence_chunk_ids"]

        rows.append(
            {
                "document_id": document["id"],
                "document_title": document["title"],
                "evidence_document_id": str(evidence_document.id),
                "requirement_code": requirement.code,
                "expected_verdict": label["expected_verdict"],
                "predicted_verdict": judgment.verdict.value,
                "verdict_correct": judgment.verdict.value == label["expected_verdict"],
                "expected_evidence_chunk_ids": expected_evidence_chunk_ids,
                "retrieved_chunk_ids": retrieved_chunk_ids,
                "predicted_evidence_chunk_ids": predicted_evidence_chunk_ids,
                "retrieval_hit": _has_overlap(retrieved_chunk_ids, expected_evidence_chunk_ids),
                "evidence_precision": _precision(
                    predicted_evidence_chunk_ids,
                    expected_evidence_chunk_ids,
                ),
                "evidence_recall": _recall(
                    predicted_evidence_chunk_ids,
                    expected_evidence_chunk_ids,
                ),
                "confidence": judgment.confidence,
                "runtime_seconds": round(time.perf_counter() - case_started_at, 4),
                "model_name": judgment.model_name,
                "embedding_model": embedding_model.name,
            }
        )

    return rows


def _calculate_metrics(rows: list[dict], *, runtime_seconds: float) -> dict:
    supported_labels = [
        row for row in rows if row["expected_verdict"] == Verdict.supported.value
    ]
    supported_predictions = [
        row for row in rows if row["predicted_verdict"] == Verdict.supported.value
    ]
    supported_true_positive = [
        row
        for row in rows
        if row["expected_verdict"] == Verdict.supported.value
        and row["predicted_verdict"] == Verdict.supported.value
    ]

    return {
        "verdict_accuracy": _mean([row["verdict_correct"] for row in rows]),
        "retrieval_hit_rate": _mean([row["retrieval_hit"] for row in rows]),
        "evidence_precision": _mean([row["evidence_precision"] for row in rows]),
        "evidence_recall": _mean([row["evidence_recall"] for row in rows]),
        "supported_precision": _safe_divide(
            len(supported_true_positive),
            len(supported_predictions),
        ),
        "supported_recall": _safe_divide(
            len(supported_true_positive),
            len(supported_labels),
        ),
        "average_case_runtime_seconds": _mean([row["runtime_seconds"] for row in rows]),
        "total_runtime_seconds": round(runtime_seconds, 4),
    }


def _load_dataset(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "document_id",
        "requirement_code",
        "expected_verdict",
        "predicted_verdict",
        "verdict_correct",
        "retrieval_hit",
        "evidence_precision",
        "evidence_recall",
        "confidence",
        "runtime_seconds",
        "model_name",
        "embedding_model",
    ]
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({fieldname: row[fieldname] for fieldname in fieldnames})


def _has_overlap(left: list[str], right: list[str]) -> bool:
    if not right:
        return True
    return bool(set(left) & set(right))


def _precision(predicted: list[str], expected: list[str]) -> float:
    if not predicted:
        return 1.0 if not expected else 0.0
    return len(set(predicted) & set(expected)) / len(set(predicted))


def _recall(predicted: list[str], expected: list[str]) -> float:
    if not expected:
        return 1.0 if not predicted else 0.0
    return len(set(predicted) & set(expected)) / len(set(expected))


def _mean(values: list[bool | float]) -> float:
    if not values:
        return 0.0
    return round(sum(float(value) for value in values) / len(values), 4)


def _safe_divide(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 0.0
    return round(numerator / denominator, 4)
