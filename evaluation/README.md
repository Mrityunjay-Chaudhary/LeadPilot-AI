# Evaluation harness

Run from the project root with the E: project interpreter:

```powershell
$env:TEMP='E:\Prewise\tmp'; $env:TMP='E:\Prewise\tmp'
E:\Prewise\.venv\Scripts\python.exe evaluation\run_evaluation.py
```

`dataset.json` contains fictional contacts using reserved `.test` addresses. Each prompt run uses a separate SQLite database under this directory, keeping it isolated from the application database. The script writes actual per-case results to `results/evaluation.json` and the human-readable summary to `results/report.md`.

Without `PREWISE_LLM_API_KEY`, both variants use deterministic fallback. That does not provide a meaningful prompt comparison, and the report marks it unavailable. With the configured OpenAI-compatible provider, the same records run with prompt A and B while Python scoring and routing remain fixed. No API key or provider cost is fabricated or recorded.
