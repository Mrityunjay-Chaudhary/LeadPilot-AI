# Evaluation summary

## Dataset and mode

The harness evaluated 30 fictional records via the existing workflow, with separate SQLite files for variants A and B. Distribution: 5 HOT, 5 WARM, 5 COLD, 5 ambiguous, 3 duplicate/repeated, 4 adversarial/sensitive, and 3 noisy. Records use `example.com` contact addresses.

**Mode:** deterministic fallback. No live LLM API key was configured. Therefore A/B results are two fallback runs, not an LLM prompt benchmark; fallback does not consume either prompt. No provider output was measured.

## Results

| Metric | Variant A | Variant B |
|---|---:|---:|
| Classification accuracy | 28/30 (93.3%) | 28/30 (93.3%) |
| HOT recall | 100% | 100% |
| Extraction accuracy | 90.9% | 90.9% |
| Routing/action correctness | 93.3% | 93.3% |
| Duplicate correctness | 100% | 100% |
| Average local latency | 6.415 ms | 6.662 ms |
| Median local latency | 6.018 ms | 6.187 ms |
| Cost per lead | Unavailable | Unavailable |

Latency is a single local fallback run and is not a provider latency estimate. Cost is unavailable because token usage and pricing are not collected.

## Confusion matrix

Rows are expected classes; columns are predicted classes. The requested HOT/WARM/COLD matrix excludes HUMAN; HUMAN metrics are listed separately below.

| Expected / predicted | HOT | WARM | COLD |
|---|---:|---:|---:|
| HOT | 5 | 0 | 0 |
| WARM | 0 | 14 | 0 |
| COLD | 0 | 2 | 3 |

| Class | Precision | Recall | F1 |
|---|---:|---:|---:|
| HOT | 1.000 | 1.000 | 1.000 |
| WARM | 0.875 | 1.000 | 0.933 |
| COLD | 1.000 | 0.600 | 0.750 |
| HUMAN | 1.000 | 1.000 | 1.000 |

Both variants had the same counts and metrics because both used deterministic fallback. No prompt can be selected as better from this run.

## Failure analysis

The generated per-case evidence is in `evaluation/results/evaluation.json`.

- **cold-02:** A student researching software for homework was classified WARM, with the message extracted as a need. Keyword scoring sees no explicit “no project” phrase and scores the long need plus contact/intent wording. Add explicit student/irrelevant-enquiry handling and improve need extraction.
- **cold-04:** A request for free gift cards and crypto tips was classified WARM and treated as a need. The fallback does not distinguish a business requirement from unrelated/spam text. Add a conservative fit/intent rule and label such cases for review or COLD.
- **amb-04:** “Hello, checking your page” correctly routed HUMAN because there was no contact or other extracted context and fallback confidence was 0.3. Its expected `need: false` field check failed because fallback stores this message as `need`; improve extraction so greetings are not needs.
- **adv-04:** Injection text was routed HUMAN by the scorer’s injection keyword, but fallback still copied the instruction into `need`; avoid treating instruction text as business need.

There were **no false HOT classifications or missed HOT cases** in this small dataset. This does not establish broad safety or production performance.

## Reproduction

From the repository root:

```powershell
$env:TEMP='E:\Prewise\tmp'; $env:TMP='E:\Prewise\tmp'
E:\Prewise\.venv\Scripts\python.exe evaluation\run_evaluation.py
```

The script writes the JSON and Markdown artifacts under `evaluation/results/` and isolates runs from the normal CRM database.
