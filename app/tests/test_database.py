import sqlite3

from app.database import initialize_database
from app.database import save_lead
from app.schemas import LeadCreate, Qualification


def test_database_initialization_creates_leads_table(tmp_path):
    database_file = tmp_path / "nested" / "prewise.sqlite3"
    initialize_database(database_file)
    with sqlite3.connect(database_file) as connection:
        row = connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='leads'").fetchone()
    assert row == ("leads",)


def test_legacy_schema_migrates_and_accepts_lead_without_losing_existing_row(tmp_path, monkeypatch):
    database_file = tmp_path / "legacy.sqlite3"
    with sqlite3.connect(database_file) as connection:
        connection.execute("CREATE TABLE leads (lead_id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT NOT NULL, message TEXT NOT NULL, name TEXT, email TEXT, phone TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        connection.execute("INSERT INTO leads (source,message,email) VALUES ('legacy','older lead','old@example.com')")
    monkeypatch.setenv("PREWISE_DATABASE_PATH", str(database_file))

    initialize_database(database_file)
    initialize_database(database_file)  # Migration is safe to repeat.
    lead = LeadCreate(source="website", message="Need a customer portal", email="new@example.com")
    qualification = Qualification(need="customer portal", confidence=.45, provider="test")
    lead_id, duplicate = save_lead("new-id", lead, qualification, 35, "WARM", "test reason", "approved_personalized_follow_up", "new")

    assert lead_id == "2"  # Legacy INTEGER PRIMARY KEY remains the ID format.
    assert not duplicate
    with sqlite3.connect(database_file) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(leads)")}
        rows = connection.execute("SELECT lead_id,source,message,email FROM leads ORDER BY lead_id").fetchall()
        indexes = {row[1] for row in connection.execute("PRAGMA index_list(leads)")}
    assert {"qualification", "score", "classification", "reason", "confidence", "status", "action", "event_key"} <= columns
    assert rows[0][1:] == ("legacy", "older lead", "old@example.com")
    assert rows[1][1:] == ("website", "Need a customer portal", "new@example.com")
    assert "idx_leads_event_key" in indexes
