# Prewise synthetic workflow evaluation

Dataset: 30 synthetic records.

## Prompt comparison

| Variant | Mode | Accuracy | HOT recall | Extraction | Routing | Duplicate | Avg latency (ms) | Median latency (ms) | Cost/lead |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| A | deterministic_fallback | 0.933 | 1.000 | 0.909 | 0.933 | 1.000 | 6.415 | 6.018 | n/a |
| B | deterministic_fallback | 0.933 | 1.000 | 0.909 | 0.933 | 1.000 | 6.662 | 6.187 | n/a |

## Confusion matrix

Rows are expected classes; columns are predicted HOT/WARM/COLD.

### Variant A

| Expected / predicted | HOT | WARM | COLD |
|---|---:|---:|---:|
| HOT | 5 | 0 | 0 |
| WARM | 0 | 14 | 0 |
| COLD | 0 | 2 | 3 |

Per-class precision, recall, and F1:

| Class | Precision | Recall | F1 |
|---|---:|---:|---:|
| HOT | 1.000 | 1.000 | 1.000 |
| WARM | 0.875 | 1.000 | 0.933 |
| COLD | 1.000 | 0.600 | 0.750 |
| HUMAN | 1.000 | 1.000 | 1.000 |
### Variant B

| Expected / predicted | HOT | WARM | COLD |
|---|---:|---:|---:|
| HOT | 5 | 0 | 0 |
| WARM | 0 | 14 | 0 |
| COLD | 0 | 2 | 3 |

Per-class precision, recall, and F1:

| Class | Precision | Recall | F1 |
|---|---:|---:|---:|
| HOT | 1.000 | 1.000 | 1.000 |
| WARM | 0.875 | 1.000 | 0.933 |
| COLD | 1.000 | 0.600 | 0.750 |
| HUMAN | 1.000 | 1.000 | 1.000 |

## Failure analysis

Variant A: 4 case records need review: cold-02, cold-04, amb-04, adv-04.
Variant B: 4 case records need review: cold-02, cold-04, amb-04, adv-04.

Observed fallback weaknesses include student/spam messages receiving an extracted need, and ambiguous messages being treated as warm when contact details raise fallback confidence. Improve deterministic extraction and add explicit low-fit/no-intent rules; review these changes against the same labeled pack.

Cost is unavailable because token usage and provider pricing are not collected. Latency is measured locally and includes the configured provider call when enabled. With no API key, A/B prompts are not meaningfully compared; both runs exercise the deterministic fallback. The current evaluation uses deterministic fallback, so prompt B has no measured advantage over A.
