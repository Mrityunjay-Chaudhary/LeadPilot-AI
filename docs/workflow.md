# Prewise workflow

```mermaid
flowchart LR
  W[Website form] --> C[Capture]
  I[Instagram-style message] --> C
  C --> N[Normalize and validate]
  N --> D{Duplicate event, key, or contact?}
  D -- yes --> R[Return existing record]
  D -- no --> Q[Qualification]
  Q -. provider timeout / malformed response .-> RT[Retry once]
  RT -. still unavailable .-> FB[Deterministic fallback]
  Q --> V[Validate fields]
  FB --> V
  V --> S[Python scoring]
  S --> O{Opt-out?}
  O -- yes --> X[Suppress promotional action]
  O -- no --> K{Route}
  K -- HOT --> H[Simulated consultation request]
  K -- WARM --> F[Approved follow-up]
  K -- COLD --> P[Park / nurture]
  K -- HUMAN --> M[Human handover]
  X --> A[SQLite activities and audit]
  H --> A
  F --> A
  P --> A
  M --> A
```

No meeting availability is checked and no messages are sent.
