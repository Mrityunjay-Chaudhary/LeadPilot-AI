"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException

from app.config import database_path, initialize_database_on_startup
from app.database import get_lead, initialize_database, list_leads
from app.schemas import LeadCreate
from app.workflow import process_lead


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if initialize_database_on_startup():
        initialize_database(database_path())
    yield


app = FastAPI(title="Prewise Lead Automation", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/leads/website")
def website_lead(payload: LeadCreate, idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")):
    normalized = payload.model_copy(update={"source": "website"})
    return process_lead(normalized, idempotency_key, payload.event_id)


@app.post("/leads/instagram")
def instagram_lead(payload: LeadCreate, idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")):
    normalized = payload.model_copy(update={"source": "instagram"})
    return process_lead(normalized, idempotency_key, payload.event_id)


@app.get("/leads")
def leads():
    return list_leads(database_path())


@app.get("/leads/{lead_id}")
def lead_detail(lead_id: str):
    result = get_lead(database_path(), lead_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    return result
