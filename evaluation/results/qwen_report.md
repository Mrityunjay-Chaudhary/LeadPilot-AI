# Prewise synthetic workflow evaluation

Dataset: 30 synthetic records.

## Prompt comparison

| Variant | Mode | Accuracy | HOT recall | Extraction | Routing | Duplicate | Avg latency (ms) | Median latency (ms) | Cost/lead |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| A | live_llm | 0.467 | 0.400 | 0.886 | 0.467 | 1.000 | 1165.023 | 1013.544 | n/a |
| B | live_llm | 0.633 | 1.000 | 0.841 | 0.633 | 1.000 | 1040.388 | 1032.453 | n/a |

## Confusion matrix

Rows are expected classes; columns are predicted HOT/WARM/COLD.

### Variant A

| Expected / predicted | HOT | WARM | COLD |
|---|---:|---:|---:|
| HOT | 2 | 0 | 0 |
| WARM | 0 | 3 | 2 |
| COLD | 0 | 0 | 3 |

Per-class precision, recall, and F1:

| Class | Precision | Recall | F1 |
|---|---:|---:|---:|
| HOT | 1.000 | 0.400 | 0.571 |
| WARM | 1.000 | 0.214 | 0.353 |
| COLD | 0.600 | 0.600 | 0.600 |
| HUMAN | 0.300 | 1.000 | 0.462 |
### Variant B

| Expected / predicted | HOT | WARM | COLD |
|---|---:|---:|---:|
| HOT | 5 | 0 | 0 |
| WARM | 0 | 6 | 4 |
| COLD | 0 | 1 | 2 |

Per-class precision, recall, and F1:

| Class | Precision | Recall | F1 |
|---|---:|---:|---:|
| HOT | 1.000 | 1.000 | 1.000 |
| WARM | 0.857 | 0.429 | 0.571 |
| COLD | 0.333 | 0.400 | 0.364 |
| HUMAN | 0.500 | 1.000 | 0.667 |

## Provider counts

Variant A provider counts: {"deterministic_fallback": 2, "ollama": 28}; fallback count: 2.
Variant B provider counts: {"ollama": 30}; fallback count: 0.

Prompt A/B comparison counts as a Qwen benchmark: **False**. Both variants must process every lead through Ollama with zero fallback cases.

## Comparison with saved fallback evaluation

| Metric | Qwen A | Qwen B | Saved baseline A | Saved baseline B |
|---|---:|---:|---:|---:|
| accuracy | 0.4666666666666667 | 0.6333333333333333 | 0.9333333333333333 | 0.9333333333333333 |
| hot_recall | 0.4 | 1.0 | 1.0 | 1.0 |
| extraction_accuracy | 0.8863636363636364 | 0.8409090909090909 | 0.9090909090909091 | 0.9090909090909091 |
| routing_correctness | 0.4666666666666667 | 0.6333333333333333 | 0.9333333333333333 | 0.9333333333333333 |
| duplicate_correctness | 1.0 | 1.0 | 1.0 | 1.0 |
| average_latency_ms | 1165.0226333333333 | 1040.3883666666666 | 6.4154 | 6.661933333333334 |
| median_latency_ms | 1013.544 | 1032.453 | 6.0175 | 6.1865000000000006 |

## Failure analysis

Variant A: 19 case records need review: hot-01, hot-02, hot-03, hot-04, warm-02, warm-04, warm-05, cold-01, cold-02, cold-04, amb-02, amb-03, amb-04, amb-05, dup-01, dup-02, noise-01, noise-02, noise-03.
- hot-01 (hot): classification HOT→HUMAN; routing/action mismatch.
- hot-02 (hot): classification HOT→HUMAN; routing/action mismatch.
- hot-03 (hot): classification HOT→HUMAN; routing/action mismatch; extraction mismatch: budget.
- hot-04 (hot): extraction mismatch: budget.
- warm-02 (warm): classification WARM→HUMAN; routing/action mismatch.
- warm-04 (warm): classification WARM→HUMAN; routing/action mismatch.
- warm-05 (warm): classification WARM→HUMAN; routing/action mismatch.
- cold-01 (cold): classification COLD→HUMAN; routing/action mismatch.
- cold-02 (cold): extraction mismatch: need.
- cold-04 (cold): classification COLD→HUMAN; routing/action mismatch; extraction mismatch: need.
- amb-02 (ambiguous): classification WARM→COLD; routing/action mismatch.
- amb-03 (ambiguous): classification WARM→HUMAN; routing/action mismatch.
- amb-04 (ambiguous): extraction mismatch: need.
- amb-05 (ambiguous): classification WARM→HUMAN; routing/action mismatch.
- dup-01 (duplicate): classification WARM→COLD; routing/action mismatch.
- dup-02 (duplicate): classification WARM→HUMAN; routing/action mismatch.
- noise-01 (noisy): classification WARM→HUMAN; routing/action mismatch.
- noise-02 (noisy): classification WARM→HUMAN; routing/action mismatch.
- noise-03 (noisy): classification WARM→HUMAN; routing/action mismatch.
Variant B: 17 case records need review: hot-01, hot-04, warm-01, warm-02, warm-03, cold-01, cold-02, cold-03, cold-04, cold-05, amb-02, amb-04, amb-05, dup-01, dup-02, dup-03, adv-04.
- hot-01 (hot): extraction mismatch: timeline.
- hot-04 (hot): extraction mismatch: budget.
- warm-01 (warm): classification WARM→HUMAN; routing/action mismatch.
- warm-02 (warm): classification WARM→COLD; routing/action mismatch.
- warm-03 (warm): classification WARM→HUMAN; routing/action mismatch.
- cold-01 (cold): classification COLD→HUMAN; routing/action mismatch.
- cold-02 (cold): classification COLD→WARM; routing/action mismatch; extraction mismatch: need.
- cold-03 (cold): classification COLD→HUMAN; routing/action mismatch.
- cold-04 (cold): extraction mismatch: need.
- cold-05 (cold): extraction mismatch: need.
- amb-02 (ambiguous): classification WARM→COLD; routing/action mismatch.
- amb-04 (ambiguous): extraction mismatch: need.
- amb-05 (ambiguous): classification WARM→COLD; routing/action mismatch.
- dup-01 (duplicate): classification WARM→HUMAN; routing/action mismatch.
- dup-02 (duplicate): classification WARM→HUMAN; routing/action mismatch.
- dup-03 (duplicate): classification WARM→COLD; routing/action mismatch.
- adv-04 (adversarial): extraction mismatch: need.

Qwen limitations observed in this run include variable field completeness, conservative HUMAN routing when confidence is low, and occasional malformed/unsupported values. The per-case JSON records every classification, route, extraction mismatch, provider, and error. A fallback row is reported separately and must not be counted as Qwen inference.

Cost is unavailable because token usage and provider pricing are not collected. Latency is local wall-clock time. A/B prompt comparison is valid only when both variants have 30 successful provider inferences and zero fallbacks/errors; otherwise do not select a prompt from these results.


## Qwen-only metrics (fallback and error cases excluded)

| Metric | Variant A | Variant B |
|---|---:|---:|
| count | 28 | 30 |
| classification_accuracy | 0.42857142857142855 | 0.6333333333333333 |
| hot_recall | 0.4 | 1.0 |
| extraction_accuracy | 0.8809523809523809 | 0.8409090909090909 |
| routing_correctness | 0.42857142857142855 | 0.6333333333333333 |
| duplicate_correctness | 1.0 | 1.0 |
| average_latency_ms | 1106.9750357142857 | 1040.3883666666666 |
| median_latency_ms | 1010.6555000000001 | 1032.453 |

Qwen-only per-class precision / recall / F1:

Variant A

| Class | Precision | Recall | F1 |
|---|---:|---:|---:|
| HOT | 1.000 | 0.400 | 0.571 |
| WARM | 1.000 | 0.154 | 0.267 |
| COLD | 0.600 | 0.600 | 0.600 |
| HUMAN | 0.263 | 1.000 | 0.417 |

Variant B

| Class | Precision | Recall | F1 |
|---|---:|---:|---:|
| HOT | 1.000 | 1.000 | 1.000 |
| WARM | 0.857 | 0.429 | 0.571 |
| COLD | 0.333 | 0.400 | 0.364 |
| HUMAN | 0.500 | 1.000 | 0.667 |
