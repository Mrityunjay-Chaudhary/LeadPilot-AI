"""Lead workflow orchestration."""
import uuid
import json

from app.config import database_path
from app.database import existing_request, save_lead
from app.qualification import qualify
from app.schemas import LeadCreate, LeadResult
from app.scoring import choose_action, score_lead


def process_lead(lead: LeadCreate, idempotency_key: str | None = None, event_key: str | None = None, prompt_variant: str = "A") -> LeadResult:
    repeated_id = existing_request(database_path(), idempotency_key, event_key)
    if repeated_id:
        from app.database import get_lead
        stored = get_lead(database_path(), repeated_id)
        return LeadResult(lead_id=repeated_id, source=stored["source"], qualification=json.loads(stored["qualification"]), score=stored["score"],
                          classification=stored["classification"], reason=stored["reason"], confidence=stored["confidence"],
                          signals=["Idempotent replay; original result returned"], status=stored["status"], action=stored["action"], duplicate=True)
    q = qualify(lead, prompt_variant)
    value, classification, signals, reason = score_lead(lead, q)
    opt_out = any(word in lead.message.casefold() for word in ("stop", "unsubscribe", "opt out", "do not contact"))
    action = choose_action(classification, opt_out)
    lead_id = str(uuid.uuid4())
    status = "needs_human" if classification == "HUMAN" else "new"
    actual_id, duplicate = save_lead(lead_id, lead, q, value, classification, reason, action, status, idempotency_key, event_key)
    return LeadResult(lead_id=actual_id, source=lead.source, qualification=q, score=value,
                      classification=classification, reason=reason, confidence=q.confidence,
                      signals=signals, status="duplicate" if duplicate else status, action=action, duplicate=duplicate)
