import json
from pathlib import Path

from app.evaluation.heuristic_judge import HeuristicJudgeClient
from app.evaluation.runner import EvaluationConfig, run_evaluation


def test_run_evaluation_writes_metrics_and_case_outputs(tmp_path) -> None:
    result = run_evaluation(
        EvaluationConfig(
            dataset_path=Path("data/evaluation/gdpr_transparency_eval.json"),
            output_json_path=tmp_path / "results.json",
            output_csv_path=tmp_path / "results.csv",
            judge_client=HeuristicJudgeClient(),
            use_hashing_embeddings=True,
        )
    )

    assert result["dataset"] == "gdpr_transparency_eval_v1"
    assert result["case_count"] == 10
    assert 0 <= result["metrics"]["verdict_accuracy"] <= 1
    assert 0 <= result["metrics"]["retrieval_hit_rate"] <= 1
    assert (tmp_path / "results.csv").exists()

    written = json.loads((tmp_path / "results.json").read_text(encoding="utf-8"))
    assert written["case_count"] == 10
    assert written["cases"][0]["document_id"] == "exampleco_notice"


def test_heuristic_judge_returns_strict_json() -> None:
    output = HeuristicJudgeClient().generate_json(
        """
        Requirement:
        code: A13-11

        Evidence chunks:
        chunk_id: c0001
        paragraph_ids: p0001, p0002
        text: Retention

        We keep account records for 24 months.
        """
    )
    payload = json.loads(output)

    assert payload["verdict"] == "supported"
    assert payload["evidence_chunk_ids"] == ["c0001"]
