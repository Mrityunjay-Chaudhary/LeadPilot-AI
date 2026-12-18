# Four-minute interview demo script

## 0:00–0:35 — Set the scope

“Prewise is a small assignment prototype for turning inbound enquiries into a consistent, reviewable handoff. It is not a production CRM. Website and Instagram are simulated API sources; no real platform integration, message delivery, or meeting booking occurs.”

## 0:35–1:15 — Show capture and persistence

“Both capture routes validate the same Pydantic lead payload. I’ll submit a synthetic website enquiry with an event ID and contact. The workflow normalizes the source, checks the idempotency key/event/contact, and saves a unique lead plus activity and audit records in SQLite. Repeating the event returns the stored result instead of choosing the action again.”

## 1:15–2:00 — Explain qualification and guardrails

“Qualification extracts need, budget, timeline, decision-maker, company, location, and contact. Here I’m showing the report generated from the existing deterministic fallback so the run is reproducible without a paid service. Qwen can be enabled locally through Ollama; its output is schema-validated and unsupported fields are grounded against the submitted text. Python—not the model—scores and routes. Complaints, injection phrases, low-confidence cases, and opt-outs are handled by Python rules.”

## 2:00–2:50 — Walk the sample handoff

Open `docs/sample-lead-intelligence-report.html` in a browser and point out the prospect overview, stated need, extracted facts, actual score signals, confidence/provider label, missing discovery information, and action. Explain that the sample is fictional and the service alignment is deliberately unconfirmed because no formal Prewise service catalogue is documented. A HOT action asks the prospect for availability; it does not assert a booking.

## 2:50–3:30 — Show evaluation evidence

“The synthetic pack has 30 labeled cases. The deterministic fallback baseline scored 28/30 accuracy and 100% HOT recall. The separate Qwen evaluation records provider per lead and separates fallback cases. Prompt A had two fallback cases, so it is not a complete Qwen prompt benchmark; Variant B used Qwen for all 30. The report lists class metrics and each case that needs review. Cost is unavailable because we don’t collect token usage or pricing.”

## 3:30–4:00 — Close with limitations

“The prototype favors understandable rules, SQLite, and repeatable local tests. The fallback and keyword safety checks are limited, the evaluation set is small and synthetic, and the local model’s results were weaker than fallback on this dataset. Before real use, I’d improve field extraction and sensitive-case review, then repeat a controlled model evaluation. No real customer or outbound action is involved in this demo.”
