"""Local single-operator ticket workflow. The journal is separate from Milestone 1."""
import json
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from person_1_agents.coordinator import Coordinator
from person_2_resolution.agents import KnowledgeRetrievalAgent, ResolutionAgent
from person_3_jira.client import import_fields, JiraError
from person_3_jira.mapping import PRIORITY_MAP, JIRA_STATUS
from person_4_email.notifications import send

FIELDS = ("priority", "assignee", "status")
DB = Path(__file__).with_name("milestone3.sqlite3")


def validate_changes(fields):
    if not fields or not set(fields) <= set(FIELDS):
        raise ValueError("Choose priority, assignee or status")
    if "status" in fields and fields["status"] not in JIRA_STATUS:
        raise ValueError("Unknown status")
    if "priority" in fields and fields["priority"] not in PRIORITY_MAP:
        raise ValueError("Unknown priority")
    owner = fields.get("assignee")
    if owner is not None and not re.fullmatch(r"[\w:.-]{1,150}", owner):
        raise ValueError("Expected a Jira account ID")


class Workflow:
    def __init__(self, db=DB, search=None, provider=None, jira=None, mail=False, fallback=False):
        self.db, self.jira, self.mail = db, jira, mail
        self.agents = Coordinator(KnowledgeRetrievalAgent(search), ResolutionAgent(provider, fallback))
        with closing(sqlite3.connect(db)) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS tickets(id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, ticket_id TEXT,
                    at TEXT, kind TEXT, details TEXT);
                CREATE INDEX IF NOT EXISTS history ON events(ticket_id, seq);""")

    def record(self, t, kind, details, new=False):
        with closing(sqlite3.connect(self.db)) as conn, conn:
            sql = "INSERT INTO tickets VALUES (?,?)"
            if not new:
                sql += " ON CONFLICT(id) DO UPDATE SET data=excluded.data"
            conn.execute(sql, (t["ticket_id"], json.dumps(t)))
            conn.execute("INSERT INTO events(ticket_id,at,kind,details) VALUES (?,?,?,?)",
                         (t["ticket_id"], datetime.now(timezone.utc).isoformat(), kind, json.dumps(details)))

    def get(self, tid):
        with closing(sqlite3.connect(self.db)) as conn:
            row = conn.execute("SELECT data FROM tickets WHERE id=?", (tid,)).fetchone()
        if not row:
            raise ValueError("Unknown ticket")
        return json.loads(row[0])

    def history(self, tid):
        with closing(sqlite3.connect(self.db)) as conn:
            return [dict(seq=n, at=at, kind=k, details=json.loads(d)) for n, at, k, d in conn.execute(
                "SELECT seq,at,kind,details FROM events WHERE ticket_id=? ORDER BY seq", (tid,))]

    def notify(self, t, event):
        try:
            result = send(t, event, self.mail)
        except Exception as exc:
            result = {"state": "failed", "error": type(exc).__name__}
        self.record(t, "email." + event, result)

    def submit(self, source, recipient):
        if not re.fullmatch(r"TKT-\d{8}-[A-Z0-9]{6}", source.get("ticket_id", "")):
            raise ValueError("Supply a Milestone 1 ticket ID")
        if not re.fullmatch(r"[\w.+-]+@[\w.-]+\.[\w-]+", recipient):
            raise ValueError("Invalid requester address")
        t = {f: source[f] for f in ("ticket_id", "subject", "description", "category", "severity", "priority")}
        if t["severity"] not in PRIORITY_MAP or t["category"] not in {
                "Access","VPN","Email","Security","Software","Hardware","Network","General IT"}:
            raise ValueError("Invalid category or severity")
        if not t["subject"].strip() or not t["description"].strip() or re.search(r"[\r\n]", t["subject"]):
            raise ValueError("Invalid ticket text")
        validate_changes({"priority": t["priority"], "assignee": source.get("assignee")})
        t.update(recipient=recipient, status="Processing", assignee=source.get("assignee"))
        try:
            self.record(t, "received", {}, new=True)
        except sqlite3.IntegrityError:
            return self.get(t["ticket_id"])
        self.notify(t, "received")
        ctx = self.agents.process(source)
        t.update(ctx.decision, diagnosis=ctx.diagnosis, resolution=ctx.resolution, runs=ctx.runs)
        self.record(t, "decision", ctx.decision)
        self.sync(t["ticket_id"], "link")
        t = self.get(t["ticket_id"])
        self.notify(t, "resolution" if t["status"] == "AI Resolved" else "status")
        return t

    def update(self, tid, changes):
        validate_changes(changes)
        t = self.get(tid)
        changes = {k:v for k,v in changes.items() if t.get(k) != v}
        if not changes:
            return t
        if changes.get("status") == "AI Resolved":
            raise ValueError("Only the validated resolution agent can mark AI Resolved")
        t.update(changes)
        self.record(t, "local.update", changes)
        self.sync(tid, "push", tuple(changes))
        t = self.get(tid)
        if "status" in changes:
            self.notify(t, "status")
        return t

    def sync(self, tid, action, fields=FIELDS):
        t = self.get(tid)
        if not self.jira:
            self.record(t, "jira.disabled", {"action": action})
            return t
        if action not in ("link", "push", "pull", "compare") or not fields or not set(fields) <= set(FIELDS):
            raise ValueError("Invalid synchronization parameters")
        try:
            if action == "link" and not t.get("jira_key"):
                key, created = self.jira.ensure_issue(t)
                t["jira_key"] = key
                t["jira_origin"] = self.jira.url
                self.record(t, "jira.linked", {"key":key, "created":created})
                if created:
                    action = "push"
                    fields = tuple(f for f in FIELDS if f != "assignee" or t.get("assignee"))
                else:
                    action = "compare"
            if not t.get("jira_key"):
                raise JiraError("No issue link. Use link after checking Jira.")
            if t.get("jira_origin") != self.jira.url:
                raise JiraError("The linked issue belongs to another Jira site.")
            old = t.get("remote")
            observed = (self.jira.push(t, fields) if action == "push" else self.jira.read(t["jira_key"]))
            t["remote"] = observed
            changed = {}
            if action == "pull":
                values = import_fields(t, observed, fields)
                validate_changes(values)
                changed = {k:v for k,v in values.items() if t.get(k) != v}
                t.update(changed)
            t.pop("jira_error", None)
            self.record(t, "jira." + action, {"before": old, "after": observed, "imported": changed})
            if "status" in changed:
                self.notify(t, "status")
        except (JiraError, KeyError, TypeError, ValueError) as exc:
            t["jira_error"] = str(exc) if isinstance(exc, JiraError) else "Unexpected Jira fields"
            self.record(t, "jira.failed", {"action":action, "error":t["jira_error"]})
        return t
