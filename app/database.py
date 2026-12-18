"""SQLite initialization for the initial project stage."""

import sqlite3
import json
import re
from pathlib import Path


def initialize_database(path: str | Path) -> None:
    database_path = Path(path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS leads (
                lead_id TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                message TEXT NOT NULL,
                name TEXT,
                email TEXT,
                phone TEXT,
                qualification TEXT NOT NULL DEFAULT '{}',
                score INTEGER NOT NULL DEFAULT 0,
                classification TEXT NOT NULL DEFAULT 'COLD',
                reason TEXT NOT NULL DEFAULT '',
                confidence REAL NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'new',
                action TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        connection.execute("CREATE TABLE IF NOT EXISTS activities (activity_id INTEGER PRIMARY KEY AUTOINCREMENT, lead_id TEXT NOT NULL, activity TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(lead_id) REFERENCES leads(lead_id))")
        connection.execute("CREATE TABLE IF NOT EXISTS requests (request_key TEXT PRIMARY KEY, lead_id TEXT NOT NULL)")
        connection.execute("CREATE TABLE IF NOT EXISTS failed_actions (action_id INTEGER PRIMARY KEY AUTOINCREMENT, lead_id TEXT NOT NULL, action TEXT NOT NULL, outcome TEXT NOT NULL DEFAULT 'failed', attempts INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        connection.execute("CREATE TABLE IF NOT EXISTS audit_events (event_id INTEGER PRIMARY KEY AUTOINCREMENT, lead_id TEXT, event_type TEXT NOT NULL, details TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
        # Add columns in place so older databases and their records remain intact.
        migrations = {
            "lead_id": "TEXT",
            "source": "TEXT NOT NULL DEFAULT ''",
            "message": "TEXT NOT NULL DEFAULT ''",
            "name": "TEXT",
            "email": "TEXT",
            "phone": "TEXT",
            "qualification": "TEXT NOT NULL DEFAULT '{}'",
            "score": "INTEGER NOT NULL DEFAULT 0",
            "classification": "TEXT NOT NULL DEFAULT 'COLD'",
            "reason": "TEXT NOT NULL DEFAULT ''",
            "confidence": "REAL NOT NULL DEFAULT 0",
            "status": "TEXT NOT NULL DEFAULT 'new'",
            "action": "TEXT NOT NULL DEFAULT ''",
            "created_at": "TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP",
            "event_key": "TEXT",
        }
        columns = {row[1] for row in connection.execute("PRAGMA table_info(leads)")}
        for column, definition in migrations.items():
            if column not in columns:
                connection.execute(f"ALTER TABLE leads ADD COLUMN {column} {definition}")
        lead_info = {row[1]: row for row in connection.execute("PRAGMA table_info(leads)")}
        if not lead_info["lead_id"][5]:
            connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_leads_lead_id ON leads(lead_id)")
        connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_leads_event_key ON leads(event_key)")


ALLOWED_TRANSITIONS = {"new": {"qualified", "needs_human", "parked"}, "qualified": {"needs_human", "parked"}, "needs_human": {"qualified", "parked"}, "parked": set()}


def transition_status(path: str | Path, lead_id: str, new_status: str) -> None:
    with sqlite3.connect(path) as connection:
        row = connection.execute("SELECT status FROM leads WHERE lead_id=?", (lead_id,)).fetchone()
        if row is None:
            raise ValueError("Lead not found")
        if new_status not in ALLOWED_TRANSITIONS.get(row[0], set()):
            raise ValueError(f"Invalid status transition: {row[0]} -> {new_status}")
        connection.execute("UPDATE leads SET status=? WHERE lead_id=?", (new_status, lead_id))
        audit(connection, lead_id, "status_transition", f"{row[0]} -> {new_status}")


def mask_contact(email: str | None, phone: str | None) -> str:
    masked_email = re.sub(r"(^.).*(@.*$)", r"\1***\2", email or "")
    masked_phone = ("***" + phone[-2:]) if phone else ""
    return ",".join(value for value in (masked_email, masked_phone) if value)


def audit(connection, lead_id: str | None, event_type: str, details: str) -> None:
    connection.execute("INSERT INTO audit_events (lead_id,event_type,details) VALUES (?,?,?)", (lead_id, event_type, details))


def existing_request(path: str | Path, key: str | None, event_key: str | None):
    if not key and not event_key: return None
    with sqlite3.connect(path) as connection:
        if key:
            row = connection.execute("SELECT lead_id FROM requests WHERE request_key=?", ("idem:" + key,)).fetchone()
            if row: return row[0]
        if event_key:
            row = connection.execute("SELECT lead_id FROM leads WHERE event_key=?", (event_key,)).fetchone()
            if row: return row[0]
    return None


def find_duplicate(path: str | Path, email: str | None, phone: str | None):
    with sqlite3.connect(path) as connection:
        if email:
            row = connection.execute("SELECT lead_id FROM leads WHERE lower(trim(email))=?", (email.strip().lower(),)).fetchone()
            if row: return row[0]
        if phone:
            normalized = "".join(c for c in phone if c.isdigit())
            for (lead_id, existing) in connection.execute("SELECT lead_id,phone FROM leads WHERE phone IS NOT NULL"):
                if "".join(c for c in existing if c.isdigit()) == normalized: return lead_id
    return None


def save_lead(lead_id, lead, qualification, score, classification, reason, action, status, idempotency_key=None, event_key=None):
    from app.config import database_path
    path = database_path()
    initialize_database(path)
    duplicate_id = find_duplicate(path, str(lead.email) if lead.email else None, lead.phone)
    if duplicate_id:
        with sqlite3.connect(path) as connection:
            connection.execute("INSERT INTO activities (lead_id,activity) VALUES (?,?)", (duplicate_id, "Duplicate submission received"))
        return duplicate_id, True
    with sqlite3.connect(path) as connection:
        lead_info = {row[1]: row for row in connection.execute("PRAGMA table_info(leads)")}
        columns = ["source", "message", "name", "email", "phone", "qualification", "score", "classification", "reason", "confidence", "status", "action", "event_key"]
        values = [lead.source, lead.message, lead.name, str(lead.email) if lead.email else None, lead.phone,
                  qualification.model_dump_json(), score, classification, reason, qualification.confidence, status, action, event_key]
        # An older schema may use INTEGER PRIMARY KEY AUTOINCREMENT. Let SQLite
        # allocate that ID; current schemas keep the generated UUID string.
        legacy_integer_id = lead_info["lead_id"][2].upper() == "INTEGER" and lead_info["lead_id"][5] == 1
        if not legacy_integer_id:
            columns.insert(0, "lead_id")
            values.insert(0, lead_id)
        placeholders = ",".join("?" for _ in columns)
        cursor = connection.execute(f"INSERT INTO leads ({','.join(columns)}) VALUES ({placeholders})", values)
        stored_lead_id = str(cursor.lastrowid) if legacy_integer_id else lead_id
        if idempotency_key:
            connection.execute("INSERT OR IGNORE INTO requests VALUES (?,?)", ("idem:" + idempotency_key, stored_lead_id))
        activity = "Human review requested" if classification == "HUMAN" else f"Simulated action selected: {action}"
        connection.execute("INSERT INTO activities (lead_id,activity) VALUES (?,?)", (stored_lead_id, activity))
        audit(connection, stored_lead_id, "captured", f"source={lead.source}; contact={mask_contact(str(lead.email) if lead.email else None, lead.phone)}")
        audit(connection, stored_lead_id, "qualified", f"provider={qualification.provider}")
        audit(connection, stored_lead_id, "classified", f"classification={classification}; score={score}")
        audit(connection, stored_lead_id, "action_selected", action)
        audit(connection, stored_lead_id, "action_outcome", "simulated; no external message or booking sent")
        if "suppressed" in action: audit(connection, stored_lead_id, "opt_out", "promotional action suppressed")
        if classification == "HUMAN": audit(connection, stored_lead_id, "human_handover", "review requested")
    return stored_lead_id, False


def audit_failure(path: str | Path, lead_id: str, action: str) -> int:
    with sqlite3.connect(path) as connection:
        cursor = connection.execute("INSERT INTO failed_actions (lead_id,action) VALUES (?,?)", (lead_id, action))
        return cursor.lastrowid


def retry_failed_action(path: str | Path, action_id: int) -> bool:
    """Only simulate retry after a failed record; atomically mark one attempt complete."""
    with sqlite3.connect(path) as connection:
        row = connection.execute("SELECT outcome,attempts FROM failed_actions WHERE action_id=?", (action_id,)).fetchone()
        if not row or row[0] != "failed" or row[1] >= 1: return False
        connection.execute("UPDATE failed_actions SET outcome='simulated_retry', attempts=attempts+1 WHERE action_id=? AND outcome='failed'", (action_id,))
        return connection.total_changes == 1


def list_leads(path: str | Path):
    with sqlite3.connect(path) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute("SELECT * FROM leads ORDER BY created_at DESC").fetchall()
    return [dict(row) for row in rows]


def get_lead(path: str | Path, lead_id: str):
    with sqlite3.connect(path) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute("SELECT * FROM leads WHERE lead_id=?", (lead_id,)).fetchone()
        if row is None: return None
        result = dict(row)
        result["activities"] = [activity[0] for activity in connection.execute("SELECT activity FROM activities WHERE lead_id=? ORDER BY activity_id", (lead_id,))]
    return result
