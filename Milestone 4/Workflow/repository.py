import json
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone


def now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def connect(path):
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()


class Store:
    def __init__(self, path):
        self.path = path
        with connect(path) as db:
            db.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS tickets(
                id TEXT PRIMARY KEY, created TEXT, subject TEXT, category TEXT, priority TEXT,
                severity TEXT, original TEXT, status TEXT, elapsed REAL, detail TEXT, solution TEXT);
            CREATE INDEX IF NOT EXISTS ordered ON tickets(created DESC);
            CREATE TABLE IF NOT EXISTS feedback(
                ticket_id TEXT PRIMARY KEY, rating INTEGER CHECK(rating BETWEEN 1 AND 5),
                solved INTEGER, comment TEXT, submitted TEXT, rated_status TEXT);
            """)

    def save(self, result):
        created = now()
        with connect(self.path) as db:
            for _ in range(10):
                key = "TKT-" + created[:10].replace("-", "") + "-" + secrets.token_hex(3).upper()
                if db.execute("""INSERT INTO tickets VALUES (?,?,?,?,?,?,?,?,?,?,NULL)
                        ON CONFLICT(id) DO NOTHING""", (key, created, result["subject"], result["category"],
                        result["priority"], result["severity"], result["status"], result["status"],
                        result["elapsed_ms"], json.dumps(result))).rowcount:
                    return key
        raise RuntimeError("Ticket ID allocation failed")

    def get(self, key):
        with connect(self.path) as db:
            row = db.execute("SELECT * FROM tickets WHERE id=?", (key,)).fetchone()
            if not row:
                raise KeyError(key)
            feedback = db.execute("SELECT * FROM feedback WHERE ticket_id=?", (key,)).fetchone()
            return {**json.loads(row["detail"]), "id":key, "created":row["created"],
                    "status":row["status"], "original":row["original"], "solution":row["solution"],
                    "feedback":dict(feedback) if feedback else None}

    def complete(self, key, solution):
        with connect(self.path) as db:
            if not db.execute("""UPDATE tickets SET solution=?,status=CASE WHEN EXISTS
                    (SELECT 1 FROM feedback WHERE ticket_id=tickets.id) THEN 'Closed' ELSE 'Resolved' END
                    WHERE id=? AND status='Escalated'""",
                              (solution, key)).rowcount:
                raise ValueError("Only escalated tickets can be resolved here.")

    def rate(self, key, rating, solved, comment):
        with connect(self.path) as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT status FROM tickets WHERE id=?", (key,)).fetchone()
            if not row:
                raise KeyError(key)
            if row["status"] not in ("AI Resolved","Resolved") or db.execute(
                    "SELECT 1 FROM feedback WHERE ticket_id=?", (key,)).fetchone():
                raise ValueError("Feedback needs a proposed fix and is accepted once per ticket.")
            db.execute("INSERT INTO feedback VALUES (?,?,?,?,?,?)", (key,rating,solved,comment,now(),row["status"]))
            db.execute("UPDATE tickets SET status=? WHERE id=?", ("Closed" if solved else "Escalated",key))

    def summary(self):
        with connect(self.path) as db:
            db.execute("BEGIN")
            data = dict(db.execute("""SELECT COUNT(*) total, COUNT(CASE WHEN original='AI Resolved' THEN 1 END) ai,
                COUNT(CASE WHEN status='Escalated' THEN 1 END) waiting,
                AVG(CASE WHEN original='AI Resolved' THEN elapsed END) mean_ms FROM tickets""").fetchone())
            feedback = dict(db.execute("""SELECT COUNT(*) ratings, COUNT(CASE WHEN rating>=4 THEN 1 END) satisfied,
                COUNT(CASE WHEN rated_status='AI Resolved' THEN 1 END) ai_rated,
                COUNT(CASE WHEN rated_status='AI Resolved' AND solved=1 THEN 1 END) ai_fixed
                FROM feedback JOIN tickets ON tickets.id=feedback.ticket_id""").fetchone())
            data.update(feedback)
            data["csat"] = 100*data["satisfied"]/data["ratings"] if data["ratings"] else None
            for col in ["status","category","priority"]:
                data[col] = dict(db.execute(f"SELECT {col}, COUNT(*) FROM tickets GROUP BY {col} ORDER BY COUNT(*) DESC"))
            return data

    def queue(self, status, query, offset):
        sql = "SELECT id,subject,status,priority,category,created FROM tickets WHERE 1=1"
        args = []
        if status:
            sql += " AND status=?"
            args.append(status)
        if query:
            sql += " AND (instr(lower(subject),lower(?)) OR instr(lower(id),lower(?)))"
            args.extend([query,query])
        with connect(self.path) as db:
            return [dict(r) for r in db.execute(sql+" ORDER BY created DESC LIMIT 21 OFFSET ?", [*args,offset])]
