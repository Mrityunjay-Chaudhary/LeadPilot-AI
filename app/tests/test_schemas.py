import pytest
from pydantic import ValidationError

from app.schemas import LeadCreate


def test_lead_schema_accepts_valid_payload():
    lead = LeadCreate(source="website", message="Looking for a software solution", email="lead@example.com")
    assert lead.source == "website"
    assert lead.email == "lead@example.com"


@pytest.mark.parametrize("payload", [
    {"source": "website", "message": ""},
    {"source": "website", "message": "Need help", "email": "not-an-email"},
    {"source": "website", "message": "Need help", "unexpected": True},
])
def test_lead_schema_rejects_invalid_payload(payload):
    with pytest.raises(ValidationError):
        LeadCreate.model_validate(payload)
