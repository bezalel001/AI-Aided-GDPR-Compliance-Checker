import argparse
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.evaluation.heuristic_judge import HeuristicJudgeClient
from app.evaluation.runner import EvaluationConfig, run_evaluation


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run GDPR transparency checker evaluation against labeled examples."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("data/evaluation/gdpr_transparency_eval.json"),
        help="Path to the labeled evaluation dataset JSON.",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("tmp/evaluation/results.json"),
        help="Path for JSON metrics and per-case results.",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=Path("tmp/evaluation/results.csv"),
        help="Path for flat per-case CSV results.",
    )
    parser.add_argument(
        "--judge",
        choices=["heuristic", "ollama"],
        default="heuristic",
        help="Judge backend. Use heuristic for fast baseline evaluation, ollama for real LLM runs.",
    )
    parser.add_argument(
        "--embedding",
        choices=["configured", "hashing"],
        default="hashing",
        help="Use configured embeddings or fast deterministic hashing baseline.",
    )
    args = parser.parse_args()

    result = run_evaluation(
        EvaluationConfig(
            dataset_path=args.dataset,
            output_json_path=args.output_json,
            output_csv_path=args.output_csv,
            judge_client=HeuristicJudgeClient() if args.judge == "heuristic" else None,
            use_hashing_embeddings=args.embedding == "hashing",
        )
    )
    metrics = result["metrics"]
    print(f"Dataset: {result['dataset']}")
    print(f"Cases: {result['case_count']}")
    print(f"Verdict accuracy: {metrics['verdict_accuracy']}")
    print(f"Retrieval hit rate: {metrics['retrieval_hit_rate']}")
    print(f"Evidence precision: {metrics['evidence_precision']}")
    print(f"Evidence recall: {metrics['evidence_recall']}")
    print(f"Supported precision: {metrics['supported_precision']}")
    print(f"Supported recall: {metrics['supported_recall']}")
    print(f"JSON: {args.output_json}")
    print(f"CSV: {args.output_csv}")


if __name__ == "__main__":
    main()
