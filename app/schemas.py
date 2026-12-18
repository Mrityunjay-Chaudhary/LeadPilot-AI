"""Validated request, qualification, and workflow models."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LeadCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    source: str = Field(min_length=1, max_length=40)
    message: str = Field(min_length=1, max_length=5000)
    name: str | None = Field(default=None, max_length=200)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    company: str | None = Field(default=None, max_length=200)
    location: str | None = Field(default=None, max_length=200)
    event_id: str | None = Field(default=None, max_length=200)


class Qualification(BaseModel):
    need: str | None = None
    budget: str | None = None
    timeline: str | None = None
    decision_maker: bool | None = None
    company: str | None = None
    location: str | None = None
    contact_details: str | None = None
    confidence: float = Field(ge=0, le=1)
    provider: str


class LeadResult(BaseModel):
    lead_id: str
    source: str
    qualification: Qualification
    score: int = Field(ge=0, le=100)
    classification: Literal["HOT", "WARM", "COLD", "HUMAN"]
    reason: str
    confidence: float = Field(ge=0, le=1)
    signals: list[str]
    status: str
    action: str
    duplicate: bool = False
