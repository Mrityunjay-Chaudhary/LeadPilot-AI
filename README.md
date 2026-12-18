# Prewise Lead Automation

Prewise is a small AI-assisted lead workflow prototype for a technology services business. It accepts simulated website and Instagram leads, extracts qualification fields, stores them in SQLite, assigns an explainable class, and records a simulated next action. It is an academic assignment prototype, not a production-ready CRM.

## Problem and approach

Inbound enquiries arrive in inconsistent forms and need a quick, consistent first pass. This prototype provides one validated lead schema and one Python workflow across the two simulated channels. Python controls scoring and routing. Qualification can use an OpenAI-compatible provider when configured; without a key it uses clearly labeled deterministic fallback extraction.

## Features

- Website and Instagram-style capture endpoints.
- Pydantic validation and SQLite persistence.
- Contact deduplication, webhook `event_id`, and `Idempotency-Key` replay handling.
- Optional LLM qualification with bounded timeout, one retry, and deterministic fallback.
- Explainable HOT, WARM, COLD, and HUMAN outcomes.
- Simulated consultation/follow-up/nurture actions, opt-out suppression, and human handover.
- Activity and audit records, including masked contact data in audit details.
- A 30-record synthetic evaluation harness with JSON and Markdown output.

## Architecture

```mermaid
flowchart LR
  W[Website form] --> C[Capture API]
  I[Instagram-style DM] --> C
  C --> N[Validate and normalize with Pydantic]
  N --> D{Event, request, or contact duplicate?}
  D -- yes --> R[Return stored lead result]
  D -- no --> Q[Qualify: configured LLM or deterministic fallback]
  Q --> V[Validate structured fields]
  Q -. timeout or invalid provider response .-> F[Retry once, then fallback]
  F --> V
  V --> S[Deterministic Python score]
  S --> O{Opt-out?}
  O -- yes --> X[Suppress promotion]
  O -- no --> T{Classification}
  T -- HOT --> H[Simulated consult request]
  T -- WARM --> U[Approved follow-up template]
  T -- COLD --> P[Park / low-touch nurture]
  T -- HUMAN --> M[Human handover]
  X --> A[SQLite activity and audit history]
  H --> A
  U --> A
  P --> A
  M --> A
```

See [docs/workflow.md](docs/workflow.md) for the standalone diagram.

## Technology and structure

- Python 3.13, FastAPI, Pydantic, SQLite, pytest.
- No frontend, external social integration, or real message/calendar service.

```text
app/                 API, schemas, workflow, database and tests
evaluation/           Synthetic dataset, runner, results and usage notes
docs/                 Rubric, prompts, PRD, evaluation summary, reflection
.env.example          Environment-variable reference
requirements.txt      Python package requirements
```

## Windows setup

Run from the repository root. These commands create the venv and pip cache on E:.

```powershell
python --version  # expected Python 3.13
python -m venv .venv
$env:PIP_CACHE_DIR = 'E:\Prewise\cache\pip'
New-Item -ItemType Directory -Force 'E:\Prewise\cache\pip' | Out-Null
E:\Prewise\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The current `requirements.txt` includes FastAPI, HTTPX, pytest, and email-validator. SQLite is in Python's standard library. The test command below uses pytest's `--basetemp` on E: because the default Windows temporary directory may not be writable in this environment.

## Configuration

Copy `.env.example` as a reference; the application does not load `.env` automatically. Set variables in the PowerShell process before launching:

```powershell
$env:PREWISE_DATABASE_PATH = 'E:\Prewise\data\prewise.sqlite3'
$env:PREWISE_INITIALIZE_DATABASE = 'true'
$env:PREWISE_LLM_PROVIDER = 'ollama'
$env:PREWISE_OLLAMA_URL = 'http://127.0.0.1:11434/api/chat'
$env:PREWISE_LLM_MODEL = 'qwen3.5:2b'
$env:PREWISE_LLM_TIMEOUT_SECONDS = '5'
```

The database defaults to `data/prewise.sqlite3`. For local Ollama, start Ollama and confirm the model is already installed with `ollama list`; this project does not download models. Set `PREWISE_LLM_PROVIDER=ollama`, `PREWISE_OLLAMA_URL=http://127.0.0.1:11434/api/chat`, and model `qwen3.5:2b`. Ollama needs no API key. Its native local chat endpoint is used because the Qwen model returned empty reasoning-only responses through the OpenAI-compatible endpoint during verification. For hosted OpenAI-compatible mode, leave provider as `openai`, set `PREWISE_LLM_BASE_URL` and `PREWISE_LLM_API_KEY`. If a provider is unavailable or returns invalid output, qualification falls back to `deterministic_fallback`. Provider/model names are logged without lead text or credentials. Keep real keys out of source control and logs.

## Run the API

The application object is `app.main:app`. Uvicorn serves the FastAPI application:

```powershell
E:\Prewise\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```


## API

Request fields for both capture routes: `source` (string), `message` (1–5000 characters), optional `name`, `email`, `phone`, `company`, `location`, and `event_id`. Unknown fields are rejected. The endpoint sets the canonical source based on the route.

```http
GET /health
```

Returns `{"status":"ok"}`.

```http
POST /leads/website
POST /leads/instagram
Idempotency-Key: form-submit-123
Content-Type: application/json
```

Example body:

```json
{
  "source": "website",
  "event_id": "synthetic-event-001",
  "message": "We need a customer portal this quarter. Budget $12000.",
  "email": "lead@example.com",
  "company": "Example Workshop"
}
```

The response includes `lead_id`, qualification, score, classification, reason, confidence, signals, status, action, and duplicate flag.

```http
GET /leads
GET /leads/{lead_id}
```

The detail endpoint includes stored activities; unknown IDs return 404. All actions are simulated. A HOT result requests suitable availability but does not check a calendar or confirm a booking.

## Tests and evaluation

```powershell
$env:TEMP = 'E:\Prewise\tmp'
$env:TMP = 'E:\Prewise\tmp'
New-Item -ItemType Directory -Force 'E:\Prewise\tmp' | Out-Null
E:\Prewise\.venv\Scripts\python.exe -m pytest app\tests -v -p no:cacheprovider --basetemp='E:\Prewise\tmp\pytest-run'
E:\Prewise\.venv\Scripts\python.exe evaluation\run_evaluation.py
```

Evaluation writes `evaluation/results/evaluation.json` and `evaluation/results/report.md`; it uses a separate SQLite file per variant and never uses the application DB. It contains 30 fictional records. Results from the verified fallback run: 28/30 classification accuracy (93.3%), HOT recall 100%, extraction accuracy 90.9%, routing correctness 93.3%, duplicate correctness 100%. Cost is unavailable. Both prompt variants used fallback, so the matching A/B figures are not an LLM benchmark. Full details and failures are in [docs/evaluation-summary.md](docs/evaluation-summary.md).

## Limitations

- Deterministic extraction is intentionally simple and performs poorly on some noisy, irrelevant, or ambiguous cases.
- Safety screening uses keyword rules; it is not comprehensive semantic moderation.
- LLM use is optional and has not been measured in the committed evaluation run.
- No real messaging, booking, social platform integration, CRM sync, or production monitoring exists.
- SQLite and local retries are suitable for this prototype only.
- The ASGI server dependency is missing from `requirements.txt` at this time.

## AI assistance disclosure

This repository was developed with AI coding assistance. The human author reviewed the implementation, ran the reported tests/evaluation, and should be prepared to explain the design and limitations during review.
