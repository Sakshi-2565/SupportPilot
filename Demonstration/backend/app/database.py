import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

from .schemas import TicketCreate


def connect(database_path: Path) -> sqlite3.Connection:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


@contextmanager
def database_connection(database_path: Path):
    connection = connect(database_path)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def initialize(database_path: Path) -> None:
    with database_connection(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                ticket_id TEXT PRIMARY KEY,
                requester_user_id INTEGER,
                subject TEXT NOT NULL,
                body TEXT NOT NULL,
                requester_email TEXT,
                workspace TEXT NOT NULL DEFAULT 'IT Service Desk',
                category TEXT NOT NULL,
                ticket_type TEXT NOT NULL DEFAULT 'Incident',
                ticket_type_confidence REAL NOT NULL DEFAULT 0,
                ticket_type_probabilities TEXT NOT NULL DEFAULT '{}',
                assigned_team TEXT NOT NULL DEFAULT 'Service Desk L1',
                category_source TEXT NOT NULL DEFAULT 'keyword_mock',
                priority TEXT NOT NULL,
                severity TEXT NOT NULL CHECK (severity IN ('Critical', 'High', 'Medium', 'Low')),
                priority_raw_prediction TEXT NOT NULL DEFAULT '',
                priority_confidence REAL NOT NULL DEFAULT 0,
                priority_source TEXT NOT NULL DEFAULT '',
                priority_probabilities TEXT NOT NULL DEFAULT '{}',
                severity_score INTEGER NOT NULL DEFAULT 0,
                severity_confidence REAL NOT NULL DEFAULT 0,
                severity_reasoning TEXT NOT NULL DEFAULT '',
                sla TEXT NOT NULL DEFAULT '{}',
                alignment_notes TEXT NOT NULL DEFAULT '',
                business_impact TEXT NOT NULL,
                affected_users INTEGER NOT NULL CHECK (affected_users >= 1),
                service_criticality TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                display_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('requester', 'support_agent', 'admin')),
                workspace_scope TEXT,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS auth_sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS ticket_resolutions (
                ticket_id TEXT PRIMARY KEY REFERENCES tickets(ticket_id) ON DELETE CASCADE,
                payload TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        existing_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(tickets)")
        }
        migrations = {
            "requester_user_id": "INTEGER REFERENCES users(user_id)",
            "workspace": "TEXT NOT NULL DEFAULT 'IT Service Desk'",
            "ticket_type": "TEXT NOT NULL DEFAULT 'Incident'",
            "ticket_type_confidence": "REAL NOT NULL DEFAULT 0",
            "ticket_type_probabilities": "TEXT NOT NULL DEFAULT '{}'",
            "assigned_team": "TEXT NOT NULL DEFAULT 'Service Desk L1'",
            "category_source": "TEXT NOT NULL DEFAULT 'keyword_mock'",
            "priority_raw_prediction": "TEXT NOT NULL DEFAULT ''",
            "priority_confidence": "REAL NOT NULL DEFAULT 0",
            "priority_source": "TEXT NOT NULL DEFAULT ''",
            "priority_probabilities": "TEXT NOT NULL DEFAULT '{}'",
            "severity_score": "INTEGER NOT NULL DEFAULT 0",
            "severity_confidence": "REAL NOT NULL DEFAULT 0",
            "severity_reasoning": "TEXT NOT NULL DEFAULT ''",
            "sla": "TEXT NOT NULL DEFAULT '{}'",
            "alignment_notes": "TEXT NOT NULL DEFAULT ''",
        }
        for column, definition in migrations.items():
            if column not in existing_columns:
                connection.execute(f"ALTER TABLE tickets ADD COLUMN {column} {definition}")


def insert_ticket(
    database_path: Path,
    ticket_id: UUID,
    ticket: TicketCreate,
    ticket_type: str,
    ticket_type_confidence: float,
    ticket_type_probabilities: dict[str, float],
    assigned_team: str,
    analysis: dict[str, Any],
    requester_user_id: int,
) -> dict[str, Any]:
    created_at = datetime.now(timezone.utc).isoformat()
    priority = analysis["priority"]
    severity = analysis["severity"]
    severity_inputs = severity["inputs"]
    values = {
        "ticket_id": str(ticket_id),
        "requester_user_id": requester_user_id,
        "subject": ticket.subject,
        "body": ticket.body,
        "requester_email": str(ticket.requester_email) if ticket.requester_email else None,
        "workspace": ticket.workspace.value,
        "category": ticket.category,
        "ticket_type": ticket_type,
        "ticket_type_confidence": ticket_type_confidence,
        "ticket_type_probabilities": json.dumps(ticket_type_probabilities),
        "assigned_team": assigned_team,
        "category_source": "user_selected_service_area",
        "priority": str(priority["predicted_priority"]).lower(),
        "severity": severity["level"],
        "priority_raw_prediction": str(priority["raw_model_prediction"]).lower(),
        "priority_confidence": float(priority["confidence"]),
        "priority_source": priority["model_source"],
        "priority_probabilities": json.dumps(priority["class_probabilities"]),
        "severity_score": int(severity["score"]),
        "severity_confidence": float(severity["confidence"]),
        "severity_reasoning": severity["reasoning"],
        "sla": json.dumps(analysis["sla"]),
        "alignment_notes": analysis["alignment_notes"],
        "business_impact": severity_inputs["business_impact"],
        "affected_users": int(severity_inputs["affected_users"]),
        "service_criticality": severity_inputs["service_criticality"],
        "created_at": created_at,
    }
    with database_connection(database_path) as connection:
        connection.execute(
            """
            INSERT INTO tickets (
                ticket_id, requester_user_id, subject, body, requester_email, workspace, category, ticket_type,
                ticket_type_confidence, ticket_type_probabilities, assigned_team,
                category_source, priority, severity,
                priority_raw_prediction, priority_confidence, priority_source,
                priority_probabilities, severity_score, severity_confidence,
                severity_reasoning, sla, alignment_notes,
                business_impact, affected_users, service_criticality, created_at
            ) VALUES (
                :ticket_id, :requester_user_id, :subject, :body, :requester_email, :workspace, :category, :ticket_type,
                :ticket_type_confidence, :ticket_type_probabilities, :assigned_team,
                :category_source, :priority, :severity,
                :priority_raw_prediction, :priority_confidence, :priority_source,
                :priority_probabilities, :severity_score, :severity_confidence,
                :severity_reasoning, :sla, :alignment_notes,
                :business_impact, :affected_users, :service_criticality, :created_at
            )
            """,
            values,
        )
    return {
        **values,
        "priority_probabilities": json.loads(values["priority_probabilities"]),
        "ticket_type_probabilities": json.loads(values["ticket_type_probabilities"]),
        "sla": json.loads(values["sla"]),
    }


def get_ticket(database_path: Path, ticket_id: UUID) -> dict[str, Any] | None:
    with database_connection(database_path) as connection:
        row = connection.execute(
            "SELECT * FROM tickets WHERE ticket_id = ?", (str(ticket_id),)
        ).fetchone()
    return _decode_record(row) if row else None


def save_resolution(database_path: Path, ticket_id: UUID, payload: dict[str, Any]) -> None:
    with database_connection(database_path) as connection:
        connection.execute(
            "INSERT INTO ticket_resolutions (ticket_id, payload, created_at) VALUES (?, ?, ?) "
            "ON CONFLICT(ticket_id) DO UPDATE SET payload = excluded.payload, created_at = excluded.created_at",
            (str(ticket_id), json.dumps(payload), datetime.now(timezone.utc).isoformat()),
        )


def get_resolution(database_path: Path, ticket_id: UUID) -> dict[str, Any] | None:
    with database_connection(database_path) as connection:
        row = connection.execute(
            "SELECT payload FROM ticket_resolutions WHERE ticket_id = ?", (str(ticket_id),)
        ).fetchone()
    return json.loads(row["payload"]) if row else None


def list_tickets(
    database_path: Path,
    limit: int,
    offset: int,
    workspace: str | None = None,
    requester_user_id: int | None = None,
) -> list[dict[str, Any]]:
    with database_connection(database_path) as connection:
        if requester_user_id is not None and workspace:
            rows = connection.execute(
                "SELECT * FROM tickets WHERE requester_user_id = ? AND workspace = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (requester_user_id, workspace, limit, offset),
            ).fetchall()
        elif requester_user_id is not None:
            rows = connection.execute(
                "SELECT * FROM tickets WHERE requester_user_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (requester_user_id, limit, offset),
            ).fetchall()
        elif workspace:
            rows = connection.execute(
                "SELECT * FROM tickets WHERE workspace = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (workspace, limit, offset),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT * FROM tickets ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
    return [_decode_record(row) for row in rows]


def get_user_by_email(database_path: Path, email: str) -> dict[str, Any] | None:
    with database_connection(database_path) as connection:
        row = connection.execute(
            "SELECT * FROM users WHERE email = ? COLLATE NOCASE", (email.casefold(),)
        ).fetchone()
    return dict(row) if row else None


def get_user(database_path: Path, user_id: int) -> dict[str, Any] | None:
    with database_connection(database_path) as connection:
        row = connection.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        ).fetchone()
    return dict(row) if row else None


def create_user(
    database_path: Path,
    email: str,
    display_name: str,
    password_hash: str,
    role: str,
    workspace_scope: str | None = None,
) -> dict[str, Any]:
    created_at = datetime.now(timezone.utc).isoformat()
    with database_connection(database_path) as connection:
        cursor = connection.execute(
            "INSERT INTO users (email, display_name, password_hash, role, workspace_scope, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (email.strip().casefold(), display_name.strip(), password_hash, role, workspace_scope, created_at),
        )
        user_id = int(cursor.lastrowid)
    user = get_user(database_path, user_id)
    assert user is not None
    return user


def list_users(database_path: Path) -> list[dict[str, Any]]:
    with database_connection(database_path) as connection:
        rows = connection.execute(
            "SELECT user_id, email, display_name, role, workspace_scope, is_active, created_at FROM users ORDER BY created_at"
        ).fetchall()
    return [dict(row) for row in rows]


def set_user_active(database_path: Path, user_id: int, is_active: bool) -> bool:
    with database_connection(database_path) as connection:
        cursor = connection.execute(
            "UPDATE users SET is_active = ? WHERE user_id = ?", (int(is_active), user_id)
        )
        if is_active:
            return cursor.rowcount > 0
        connection.execute("DELETE FROM auth_sessions WHERE user_id = ?", (user_id,))
        return cursor.rowcount > 0


def create_session(database_path: Path, token_hash: str, user_id: int, expires_at: str) -> None:
    with database_connection(database_path) as connection:
        connection.execute(
            "INSERT INTO auth_sessions (token_hash, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
            (token_hash, user_id, expires_at, datetime.now(timezone.utc).isoformat()),
        )


def get_session_user(database_path: Path, token_hash: str) -> dict[str, Any] | None:
    now = datetime.now(timezone.utc).isoformat()
    with database_connection(database_path) as connection:
        row = connection.execute(
            "SELECT users.* FROM auth_sessions JOIN users USING (user_id) WHERE token_hash = ? AND expires_at > ? AND users.is_active = 1",
            (token_hash, now),
        ).fetchone()
        if row is None:
            connection.execute("DELETE FROM auth_sessions WHERE expires_at <= ?", (now,))
    return dict(row) if row else None


def delete_session(database_path: Path, token_hash: str) -> None:
    with database_connection(database_path) as connection:
        connection.execute("DELETE FROM auth_sessions WHERE token_hash = ?", (token_hash,))


def _decode_record(row: sqlite3.Row) -> dict[str, Any]:
    record = dict(row)
    record["priority_probabilities"] = json.loads(record["priority_probabilities"])
    record["ticket_type_probabilities"] = json.loads(record["ticket_type_probabilities"])
    record["sla"] = json.loads(record["sla"])
    return record
