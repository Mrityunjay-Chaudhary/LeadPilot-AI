# Mini PRD — Prewise lead workflow prototype

## Problem

Technology-services teams receive enquiries through forms and social messages. The content varies and often lacks key qualification facts. A lightweight workflow can normalize those submissions, capture known facts, score with a consistent rubric, and identify cases needing human attention.

## Users

- Sales or business-development staff reviewing inbound enquiries.
- A technical evaluator demonstrating a safe, explainable AI workflow.
- A developer integrating simulated lead sources during an assignment review.

## Goals and non-goals

Goals are to accept website and Instagram-style submissions, validate a common payload, persist each lead, deduplicate repeat submissions, identify need/budget/timeline/authority where possible, explain the resulting classification, and select a safe simulated next step.

This prototype does not send messages, book meetings, connect to social platforms, sync with a real CRM, provide a frontend, or guarantee production-grade safety or availability.

## Functional requirements

1. `POST /leads/website` and `POST /leads/instagram` accept a Pydantic lead payload.
2. `event_id`, `Idempotency-Key`, and normalized email/phone support repeat detection.
3. Qualification uses a configured OpenAI-compatible provider or deterministic fallback.
4. Python scoring returns HOT, WARM, COLD, or HUMAN with a score, signals, and reason.
5. The workflow suppresses opt-out promotions and sends sensitive/unclear cases to human review.
6. SQLite stores leads, activities, request keys, and audit events; GET endpoints read leads.
7. Simulated actions distinguish consultation request, approved follow-up, nurture, and handover.

## Human control and reliability

Python controls classification and action selection. The LLM extracts fields only. Provider calls have bounded timeout and one retry before fallback. Status transitions are explicitly limited in code. A failed action can be recorded and given one simulated retry, but there is no external delivery system. Audit entries avoid raw contact data in their detail field and mask email/phone.

## Main journey

Lead submits a form or simulated social message → API validates it → repeated event/request/contact is returned or deduplicated → qualification extracts facts → Python scores and routes → SQLite stores the record and activity/audit trail → staff can inspect it through GET endpoints.

## Success measures

For this assignment, the evaluation harness measures classification accuracy, per-class precision/recall/F1, HOT recall, field extraction accuracy, routing correctness, duplicate handling, local latency, and failure cases. The latest measured fallback results are in `docs/evaluation-summary.md`. These are synthetic-set results, not production outcomes.

## Risks and assumptions

Keyword-based safety rules can miss paraphrases or overmatch benign wording. Deterministic extraction can mistake message text for a need. LLM responses can be slow, malformed, or costly; no measured provider cost is available. SQLite is local and does not provide a distributed queue. Synthetic labels are limited and hand-authored. A future real deployment would require human-reviewed evaluation, stronger privacy and security controls, real integration testing, and operational monitoring.
