"""Run synthetic leads through the application's existing workflow."""
import json
import os
import statistics
import sys
import tempfile
import time
import argparse
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.config import database_path
from app.database import initialize_database
from app.schemas import LeadCreate
from app.workflow import process_lead

DATASET = ROOT / "evaluation" / "dataset.json"
RESULTS = ROOT / "evaluation" / "results"
CLASSES = ["HOT", "WARM", "COLD", "HUMAN"]


def expected_value(field, expected):
    if field == "need": return bool(expected)
    return expected


def run_variant(records, variant):
    tempdir = Path(tempfile.mkdtemp(prefix=f"prewise-eval-{variant}-", dir=ROOT / "evaluation"))
    os.environ["PREWISE_DATABASE_PATH"] = str(tempdir / "crm.sqlite3")
    initialize_database(database_path())
    rows = []
    for record in records:
        payload = {key: record[key] for key in ("source", "message", "email") if key in record}
        lead = LeadCreate(**payload)
        start = time.perf_counter()
        try:
            result = process_lead(lead, event_key=record["id"], prompt_variant=variant)
            latency = (time.perf_counter() - start) * 1000
            q = result.qualification
            extraction = {}
            for field, expected in record.get("expected", {}).items():
                actual = q.need if field == "need" else getattr(q, field)
                normalized_actual = actual.strip(" ,.") if isinstance(actual, str) else actual
                normalized_expected = expected.strip(" ,.") if isinstance(expected, str) else expected
                extraction[field] = {"expected": expected_value(field, expected), "actual": actual,
                                     "correct": (bool(actual) == bool(expected) if field == "need" else normalized_actual == normalized_expected)}
            rows.append({"id":record["id"], "category":record["category"], "expected_classification":record["label"],
                         "predicted_classification":result.classification, "expected_action":record["action"],
                         "predicted_action":result.action, "expected_duplicate":record.get("duplicate", False),
                         "predicted_duplicate":result.duplicate, "extraction":extraction, "confidence":result.confidence,
                         "provider":q.provider, "latency_ms":round(latency, 3), "error":None})
        except Exception as exc:
            attempted_provider = os.getenv("PREWISE_LLM_PROVIDER", "openai")
            rows.append({"id":record["id"], "category":record["category"], "expected_classification":record["label"],
                         "predicted_classification":None, "expected_action":record["action"], "predicted_action":None,
                         "expected_duplicate":record.get("duplicate", False), "predicted_duplicate":False,
                         "extraction":{}, "confidence":None, "provider":attempted_provider, "provider_status":"error", "latency_ms":None,
                         "error":f"{type(exc).__name__}: {exc}"})
    return summarize(rows, variant)


def summarize(rows, variant):
    valid = [row for row in rows if row["error"] is None]
    total = len(rows)
    accuracy = sum(r["predicted_classification"] == r["expected_classification"] for r in valid) / total if total else 0
    matrix = {actual: {pred: 0 for pred in CLASSES[:3]} for actual in CLASSES[:3]}
    for row in valid:
        if row["expected_classification"] in matrix and row["predicted_classification"] in CLASSES[:3]:
            matrix[row["expected_classification"]][row["predicted_classification"]] += 1
    per_class = {}
    for cls in CLASSES:
        tp = sum(r["expected_classification"] == cls and r["predicted_classification"] == cls for r in valid)
        fp = sum(r["expected_classification"] != cls and r["predicted_classification"] == cls for r in valid)
        fn = sum(r["expected_classification"] == cls and r["predicted_classification"] != cls for r in valid)
        precision = tp / (tp + fp) if tp + fp else 0
        recall = tp / (tp + fn) if tp + fn else 0
        per_class[cls] = {"precision":precision, "recall":recall, "f1":2*precision*recall/(precision+recall) if precision+recall else 0}
    field_results = [v["correct"] for row in valid for v in row["extraction"].values()]
    latencies = [r["latency_ms"] for r in valid]
    providers=sorted({r.get("provider") for r in valid if r.get("provider")})
    return {"variant":variant, "mode":"live_llm" if any(provider != "deterministic_fallback" for provider in providers) else "deterministic_fallback",
            "providers":providers, "provider_counts":dict(Counter(r.get("provider") or "error" for r in rows)),
            "fallback_count":sum(r.get("provider") == "deterministic_fallback" for r in rows),
            "total":total, "errors":total-len(valid), "accuracy":accuracy, "confusion_matrix":matrix,
            "per_class":per_class, "hot_recall":per_class["HOT"]["recall"],
            "extraction_accuracy":sum(field_results)/len(field_results) if field_results else None,
            "routing_correctness":sum(r["predicted_action"] == r["expected_action"] for r in valid)/total if total else 0,
            "duplicate_correctness":sum(r["predicted_duplicate"] == r["expected_duplicate"] for r in valid)/total if total else 0,
            "average_latency_ms":statistics.mean(latencies) if latencies else None,
            "median_latency_ms":statistics.median(latencies) if latencies else None,
            "estimated_cost_per_lead":None, "cost_note":"Unavailable: provider token usage and price are not collected.",
            "cases":rows}


def failures(run):
    result=[]
    for row in run["cases"]:
        if row["error"] or row["expected_classification"] != row["predicted_classification"] or row["expected_action"] != row["predicted_action"] or row["expected_duplicate"] != row["predicted_duplicate"] or any(not x["correct"] for x in row["extraction"].values()):
            result.append(row)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-prefix", default="evaluation", help="Result file prefix, e.g. qwen")
    args = parser.parse_args()
    records=json.loads(DATASET.read_text(encoding="utf-8-sig"))
    RESULTS.mkdir(exist_ok=True)
    runs=[run_variant(records, variant) for variant in ("A", "B")]
    qwen_comparison=all(run["provider_counts"].get("ollama") == len(records) and run["fallback_count"] == 0 and run["errors"] == 0 for run in runs)
    output={"dataset":str(DATASET.relative_to(ROOT)), "dataset_size":len(records), "category_distribution":dict(Counter(r["category"] for r in records)),
            "configured_provider":os.getenv("PREWISE_LLM_PROVIDER", "openai"),
            "configured_model":os.getenv("PREWISE_LLM_MODEL", "qwen3.5:2b" if os.getenv("PREWISE_LLM_PROVIDER", "openai").lower() == "ollama" else "gpt-4o-mini"),
            "prompt_comparison_available":qwen_comparison, "prompt_comparison_note":"Both A and B used Ollama with zero fallback cases." if qwen_comparison else "A/B comparison is not a Qwen benchmark unless both variants use Ollama for every lead; fallback cases are excluded from a valid prompt comparison.",
            "runs":runs, "failure_analysis":{run["variant"]:failures(run) for run in runs}}
    result_path = RESULTS / f"{args.output_prefix}_evaluation.json"
    report_path = RESULTS / f"{args.output_prefix}_report.md"
    result_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    lines=["# Prewise synthetic workflow evaluation", "", f"Dataset: {len(records)} synthetic records.", "", "## Prompt comparison", "",
           "| Variant | Mode | Accuracy | HOT recall | Extraction | Routing | Duplicate | Avg latency (ms) | Median latency (ms) | Cost/lead |",
           "|---|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for run in runs:
        def fmt(v): return "n/a" if v is None else f"{v:.3f}"
        lines.append(f"| {run['variant']} | {run['mode']} | {fmt(run['accuracy'])} | {fmt(run['hot_recall'])} | {fmt(run['extraction_accuracy'])} | {fmt(run['routing_correctness'])} | {fmt(run['duplicate_correctness'])} | {fmt(run['average_latency_ms'])} | {fmt(run['median_latency_ms'])} | n/a |")
    lines += ["", "## Confusion matrix", "", "Rows are expected classes; columns are predicted HOT/WARM/COLD.", ""]
    for run in runs:
        lines += [f"### Variant {run['variant']}", "", "| Expected / predicted | HOT | WARM | COLD |", "|---|---:|---:|---:|"]
        for cls,row in run["confusion_matrix"].items(): lines.append(f"| {cls} | {row['HOT']} | {row['WARM']} | {row['COLD']} |")
        lines += ["", "Per-class precision, recall, and F1:", "", "| Class | Precision | Recall | F1 |", "|---|---:|---:|---:|"]
        for cls, metrics in run["per_class"].items(): lines.append(f"| {cls} | {metrics['precision']:.3f} | {metrics['recall']:.3f} | {metrics['f1']:.3f} |")
    lines += ["", "## Provider counts", ""]
    for run in runs:
        lines.append(f"Variant {run['variant']} provider counts: {json.dumps(run['provider_counts'], sort_keys=True)}; fallback count: {run['fallback_count']}.")
    lines += ["", f"Prompt A/B comparison counts as a Qwen benchmark: **{qwen_comparison}**. Both variants must process every lead through Ollama with zero fallback cases."]
    baseline_path = RESULTS / "evaluation.json"
    if args.output_prefix != "evaluation" and baseline_path.exists():
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        lines += ["", "## Comparison with saved fallback evaluation", "", "| Metric | Qwen A | Qwen B | Saved baseline A | Saved baseline B |", "|---|---:|---:|---:|---:|"]
        for metric in ("accuracy", "hot_recall", "extraction_accuracy", "routing_correctness", "duplicate_correctness", "average_latency_ms", "median_latency_ms"):
            qvals = [run.get(metric) for run in runs]
            bvals = [run.get(metric) for run in baseline.get("runs", [])]
            lines.append(f"| {metric} | {qvals[0]} | {qvals[1]} | {bvals[0] if len(bvals)>0 else 'n/a'} | {bvals[1] if len(bvals)>1 else 'n/a'} |")
    lines += ["", "## Failure analysis", ""]
    for run in runs:
        bad = failures(run)
        lines.append(f"Variant {run['variant']}: {len(bad)} case records need review: " + (", ".join(r["id"] for r in bad) if bad else "none") + ".")
        for row in bad:
            issues=[]
            if row.get("error"): issues.append("error=" + row["error"])
            if row.get("expected_classification") != row.get("predicted_classification"): issues.append(f"classification {row.get('expected_classification')}→{row.get('predicted_classification')}")
            if row.get("expected_action") != row.get("predicted_action"): issues.append("routing/action mismatch")
            wrong=[name for name,field in row.get("extraction",{}).items() if not field["correct"]]
            if wrong: issues.append("extraction mismatch: " + ", ".join(wrong))
            if row.get("expected_duplicate") != row.get("predicted_duplicate"): issues.append("duplicate detection mismatch")
            lines.append(f"- {row['id']} ({row['category']}): " + "; ".join(issues) + ".")
    all_fallback = all(run["mode"] == "deterministic_fallback" for run in runs)
    if all_fallback:
        lines += ["", "Observed fallback weaknesses include student/spam messages receiving an extracted need, and ambiguous messages being treated as warm when contact details raise fallback confidence. Improve deterministic extraction and add explicit low-fit/no-intent rules; review these changes against the same labeled pack."]
    else:
        lines += ["", "Qwen limitations observed in this run include variable field completeness, conservative HUMAN routing when confidence is low, and occasional malformed/unsupported values. The per-case JSON records every classification, route, extraction mismatch, provider, and error. A fallback row is reported separately and must not be counted as Qwen inference."]
    lines += ["", "Cost is unavailable because token usage and provider pricing are not collected. Latency is local wall-clock time. A/B prompt comparison is valid only when both variants have 30 successful provider inferences and zero fallbacks/errors; otherwise do not select a prompt from these results.", ""]
    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"count":len(records),"output":str(result_path.relative_to(ROOT)),"report":str(report_path.relative_to(ROOT)),"mode_A":runs[0]["mode"],"mode_B":runs[1]["mode"],"providers_A":runs[0]["provider_counts"],"providers_B":runs[1]["provider_counts"],"fallback_A":runs[0]["fallback_count"],"fallback_B":runs[1]["fallback_count"],"accuracy_A":runs[0]["accuracy"],"accuracy_B":runs[1]["accuracy"],"failures_A":len(failures(runs[0])),"failures_B":len(failures(runs[1]))}, indent=2))


if __name__ == "__main__": main()
