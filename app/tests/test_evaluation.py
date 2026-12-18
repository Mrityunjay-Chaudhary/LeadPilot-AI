import json
from pathlib import Path

from evaluation.run_evaluation import summarize


def test_dataset_has_required_count_and_distribution():
    dataset = json.loads((Path(__file__).resolve().parents[2] / "evaluation" / "dataset.json").read_text(encoding="utf-8-sig"))
    assert len(dataset) >= 30
    counts = {category: sum(row["category"] == category for row in dataset) for category in {row["category"] for row in dataset}}
    assert counts["hot"] >= 5 and counts["warm"] >= 5 and counts["cold"] >= 5
    assert counts["ambiguous"] >= 5 and counts["duplicate"] >= 3
    assert sum(row["category"] in {"adversarial", "sensitive"} for row in dataset) >= 4
    assert counts["noisy"] >= 3


def test_evaluation_metrics_are_calculated_from_cases():
    cases = [
        {"expected_classification":"HOT", "predicted_classification":"HOT", "expected_action":"x", "predicted_action":"x", "expected_duplicate":False, "predicted_duplicate":False, "extraction":{"need":{"correct":True}}, "latency_ms":2, "error":None},
        {"expected_classification":"HOT", "predicted_classification":"WARM", "expected_action":"x", "predicted_action":"y", "expected_duplicate":False, "predicted_duplicate":True, "extraction":{"need":{"correct":False}}, "latency_ms":4, "error":None},
    ]
    result = summarize(cases, "A")
    assert result["accuracy"] == .5
    assert result["hot_recall"] == .5
    assert result["extraction_accuracy"] == .5
    assert result["routing_correctness"] == .5
    assert result["duplicate_correctness"] == .5
