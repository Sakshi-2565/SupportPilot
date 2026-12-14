"""Local Milestone 1 API. No cloud connections or production credentials."""
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import secrets
import sqlite3
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import AliasChoices, BaseModel, ConfigDict, Field
from person_2_classification.classifier import get_classifier
from person_3_triage.priority_severity_service import PrioritySeverityService

DB = Path(__file__).with_name("tickets.sqlite3")
app = FastAPI(title="SupportPilot | Milestone 1", version="1.0")
triage = PrioritySeverityService()


class Ticket(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    subject: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=10, max_length=5000,
                             validation_alias=AliasChoices("description", "body"))
    business_impact: Literal["critical", "high", "medium", "low"] | None = None
    affected_users: int | None = Field(None, ge=1, le=1_000_000, strict=True)
    service_criticality: Literal["tier_1", "tier_2", "tier_3", "tier_4"] | None = None


def connect():
    db = sqlite3.connect(DB, timeout=10)
    db.execute("""CREATE TABLE IF NOT EXISTS tickets (
        ticket_id TEXT PRIMARY KEY, created_at TEXT NOT NULL, subject TEXT NOT NULL,
        description TEXT NOT NULL, category TEXT NOT NULL, priority TEXT NOT NULL,
        severity TEXT NOT NULL, severity_score INTEGER NOT NULL, details TEXT NOT NULL)""")
    db.row_factory = sqlite3.Row
    return db


@app.get("/api/v1/health")
def health():
    return {"category_loaded": get_classifier().ready, "priority_loaded": triage.model is not None,
            "database": "sqlite"}


@app.post("/api/v1/tickets", status_code=201)
def create_ticket(ticket: Ticket):
    text = f"{ticket.subject} {ticket.description}"
    classification = get_classifier().predict(text)
    result = triage.evaluate_ticket(text, ticket.business_impact, ticket.affected_users,
                                    ticket.service_criticality)
    now = datetime.now(timezone.utc)
    fields = dict(created_at=now.isoformat(), subject=ticket.subject, description=ticket.description,
                  category=classification["category"], priority=result["priority"]["predicted_priority"],
                  severity=result["severity"]["level"], severity_score=result["severity"]["score"])
    details = {"classification": classification, "triage": result}
    with closing(connect()) as db, db:
        for _ in range(10):
            tid = f"TKT-{now:%Y%m%d}-{secrets.token_hex(3).upper()}"
            params = dict(ticket_id=tid, **fields, details=json.dumps(details))
            saved = db.execute("""INSERT INTO tickets
                (ticket_id,created_at,subject,description,category,priority,severity,severity_score,details)
                VALUES (:ticket_id,:created_at,:subject,:description,:category,:priority,:severity,
                        :severity_score,:details) ON CONFLICT(ticket_id) DO NOTHING""", params)
            if saved.rowcount:
                return dict(ticket_id=tid, **fields, **details)
    raise HTTPException(503, "Could not allocate a unique ticket ID.")


@app.get("/api/v1/tickets/{ticket_id}")
def get_ticket(ticket_id: str):
    with closing(connect()) as db:
        row = db.execute("SELECT * FROM tickets WHERE ticket_id=?", (ticket_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Ticket not found")
    data = dict(row)
    data.update(json.loads(data.pop("details")))
    return data
