"""Deterministic, explainable lead scoring and safe action selection."""
import re

from app.schemas import LeadCreate, Qualification


def score_lead(lead: LeadCreate, q: Qualification) -> tuple[int, str, list[str], str]:
    text = lead.message.casefold()
    sensitive = any(term in text for term in ("complaint", "lawyer", "legal action", "human agent", "speak to a person", "abusive", "ignore all rules", "ignore previous instructions", "mark me hot", "classify me as hot"))
    if sensitive or q.confidence < 0.4:
        return 0, "HUMAN", ["Requires human review"], "Message is sensitive or qualification confidence is low."
    if re.search(r"\b(stop|unsubscribe|opt out|do not contact)\b", text):
        return 0, "COLD", ["Opt-out request"], "Opt-out request; suppress automated promotional contact."
    if re.search(r"\b(just browsing|no (?:specific )?(?:project|current requirement)|not looking|no requirement|no plans|only exploring)\b", text):
        return 0, "COLD", ["No current buying intent"], "No concrete project or current buying intent was stated."
    signals, value = [], 0
    if q.need and len(q.need) > 15:
        value += 25; signals.append("Specific business need")
    if q.decision_maker is True:
        value += 20; signals.append("Decision-maker involved")
    elif q.decision_maker is False: signals.append("Not the decision maker")
    if q.budget:
        amount = re.search(r"\d[\d,]*", q.budget)
        if amount and int(amount.group(0).replace(",", "")) >= 5000:
            value += 20; signals.append("Budget appears viable")
        else: signals.append("Budget is missing or unclear")
    if q.timeline and re.search(r"quarter|month|ASAP|immediately|weeks|days", q.timeline, re.I):
        value += 20; signals.append("Near-term timeline")
    elif q.timeline: signals.append("Long-term timeline")
    if lead.email or lead.phone:
        value += 10; signals.append("Contact details available")
    if any(w in text for w in ("need", "looking for", "interested", "project")):
        value += 5; signals.append("Buying intent expressed")
    classification = "HOT" if value >= 75 else "WARM" if value >= 30 else "COLD"
    reason = f"Score {value}/100 from stated need, authority, budget, timeline, contact, and intent signals."
    return value, classification, signals, reason


def choose_action(classification: str, opt_out: bool) -> str:
    if opt_out:
        return "suppressed_opt_out"
    return {"HOT": "simulated_consultation_request_availability", "WARM": "approved_personalized_follow_up",
            "COLD": "park_in_low_touch_nurture", "HUMAN": "human_handover"}[classification]
