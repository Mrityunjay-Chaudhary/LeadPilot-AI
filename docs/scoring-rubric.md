# Scoring rubric as implemented

The rubric reflects `app/scoring.py`; it is deterministic Python logic and cannot be overridden by the lead's requested classification.

## Points and classification

The normal score adds these signals:

| Signal | Points | Implementation detail |
|---|---:|---|
| Specific stated need | 25 | `need` exists and is longer than 15 characters |
| Decision-maker involved | 20 | `decision_maker is True` |
| Viable budget | 20 | First numeric amount in budget is at least 5,000 |
| Near-term timeline | 20 | Timeline contains quarter, month, ASAP, immediately, weeks, or days |
| Contact available | 10 | Email or phone exists |
| Buying-intent wording | 5 | Message contains `need`, `looking for`, `interested`, or `project` |

Classification thresholds are HOT at 75+, WARM at 30–74, otherwise COLD. A long-term timeline adds no points. An unclear budget adds no points. Missing authority adds no points; an explicit `False` only contributes a signal note.

## HUMAN and safety overrides

Before normal scoring, complaint/legal/human-request terms and the listed prompt-injection phrases force HUMAN. Qualification confidence below 0.4 also forces HUMAN. Explicit opt-out terms produce COLD in scoring and `suppressed_opt_out` in action selection. The workflow also suppresses the promotional action if an opt-out phrase is found.

The order matters: HUMAN detection runs before opt-out classification. An opt-out suppresses the action even if other signals would otherwise qualify it. The system uses small keyword lists and does not provide comprehensive semantic detection.

## Confidence

Scoring returns the qualification confidence unchanged as the workflow confidence. Deterministic fallback assigns 0.45 if any of company, location, contact, budget, or timeline is present, otherwise 0.3. The LLM provider must return a confidence from 0 to 1, validated by Pydantic. Confidence below 0.4 requires human review.

This is an assignment rubric, not a calibrated probability or a claim about purchase likelihood.
