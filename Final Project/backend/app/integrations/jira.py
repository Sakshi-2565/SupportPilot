from __future__ import annotations

import json
import re
from threading import RLock
from typing import Any, Optional

import requests

from ..config import settings
from ..db.repo import Repository, new_id, now_iso
from .errors import IntegrationError

PRIORITY_MAP = {"Critical": "Highest", "High": "High", "Medium": "Medium", "Low": "Low"}
TIMEOUT = 20
JIRA_STATUS = {"AI Resolved": "Done", "Resolved": "Done", "Closed": "Done", "Open": "To Do",
               "Escalated": "In Progress", "In Progress": "In Progress", "Awaiting Requester": "In Progress"}
_create_lock = RLock()


def plain(node):
    if isinstance(node, str):
        return node
    if not isinstance(node, dict):
        return ""
    if node.get("type") == "hardBreak":
        return "\n"
    return node.get("text", "") + "".join(plain(n) for n in node.get("content", [])) + ("\n" if node.get("type") == "paragraph" else "")


def _doc(text: str) -> dict[str, Any]:
    """Atlassian Document Format: one paragraph per line."""
    paragraphs = [{"type": "paragraph", "content": [{"type": "text", "text": line}]} for line in text.split("\n") if line.strip()]
    return {"type": "doc", "version": 1, "content": paragraphs or [{"type": "paragraph", "content": []}]}


class JiraClient:
    def __init__(self, repo: Repository):
        self.repo = repo

    @property
    def configured(self) -> bool:
        return settings.jira_configured

    # ---- HTTP ----
    def _call(self, method: str, path: str, **kw) -> requests.Response:
        try:
            r = requests.request(method, f"{settings.jira_base_url}{path}", auth=(settings.jira_email, settings.jira_api_token),
                                 headers={"Accept": "application/json"}, timeout=TIMEOUT, allow_redirects=False, **kw)
        except requests.RequestException as exc:
            raise IntegrationError(f"Could not reach Jira: {type(exc).__name__}") from exc
        if not 200 <= r.status_code < 300:
            detail = ""
            try:
                j = r.json()
                detail = "; ".join([*j.get("errorMessages", []), *[f"{k}: {v}" for k, v in (j.get("errors") or {}).items()]])
            except (ValueError, AttributeError, TypeError):
                pass
            hint = {401: "check JIRA_EMAIL and JIRA_API_TOKEN", 403: "this account lacks permission in the project",
                    404: "check JIRA_BASE_URL and JIRA_PROJECT_KEY"}.get(r.status_code, "")
            raise IntegrationError(f"Jira returned {r.status_code}. {detail}{' (' + hint + ')' if hint else ''}".strip())
        if r.status_code != 204:
            try:
                r.json()
            except ValueError:
                raise IntegrationError("Jira returned invalid JSON. Check JIRA_BASE_URL.") from None
        return r

    def project_issues(self):
        """Index only issues labelled by this integration, including older issues."""
        issues = {}
        params = {"jql": f'project = "{settings.jira_project_key}" AND labels = supportpilot',
                  "fields": "description,status,assignee", "maxResults": 100}
        while True:
            data = self._call("GET", "/rest/api/3/search/jql", params=params).json()
            if not isinstance(data.get("issues"), list):
                raise IntegrationError("Could not verify existing Jira issues.")
            for issue in data["issues"]:
                fields = issue["fields"]
                refs = re.findall(r"^SupportPilot ticket: ([\w-]+)\s*$", plain(fields.get("description")), re.M)
                issues[issue["key"]] = {"ref": refs[-1] if refs else None,
                                        "status": fields["status"]["name"], "assignee": fields.get("assignee")}
            token = data.get("nextPageToken")
            if not token:
                return issues
            if token == params.get("nextPageToken"):
                raise IntegrationError("Jira search pagination stalled.")
            params["nextPageToken"] = token

    def link(self, ticket_id, key, status):
        return self.repo.insert("jira_tickets", {
            "jira_id": new_id("JRA"), "ticket_id": ticket_id, "jira_issue_key": key, "jira_status": status,
            "jira_url": f"{settings.jira_base_url}/browse/{key}", "mode": "jira-cloud", "last_updated": now_iso()})

    def create_issue(self, ticket: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Create a Jira issue for the ticket. Returns None if Jira is not configured. Raises IntegrationError on failure."""
        if not self.configured:
            return None
        with _create_lock:
            return self._create(ticket)

    def _create(self, ticket):
        existing = self.repo.list("jira_tickets", {"ticket_id": ticket["ticket_id"]}, limit=1)
        if existing:
            return existing[0]
        text = (f"{ticket['description']}\n\nSupportPilot ticket: {ticket['ticket_id']}\n"
                f"Category: {ticket.get('category')} | Priority: {ticket.get('priority')} | Severity: {ticket.get('severity')}")
        fields: dict[str, Any] = {
            "project": {"key": settings.jira_project_key},
            "summary": f"[{ticket.get('category', 'IT')}] {ticket['subject']}"[:250],
            "issuetype": {"name": settings.jira_issue_type},
            "description": _doc(text),
            "labels": ["supportpilot", str(ticket.get("category", "general")).lower().replace(" ", "-")],
        }
        if ticket.get("priority") in PRIORITY_MAP:
            fields["priority"] = {"name": PRIORITY_MAP[ticket["priority"]]}
        try:
            r = self._call("POST", "/rest/api/3/issue", json={"fields": fields})
        except IntegrationError as exc:
            if "priority" in str(exc).lower() and "priority" in fields:
                fields.pop("priority")
                r = self._call("POST", "/rest/api/3/issue", json={"fields": fields})
            else:
                raise
        key = r.json().get("key")
        if not key:
            raise IntegrationError("Jira did not return an issue key. Compare Jira before retrying.")
        row = self.link(ticket["ticket_id"], key, "Unknown")
        return self.repo.update("jira_tickets", row["jira_id"], {"jira_status": self._status(key)})

    def update_status(self, ticket_id: str, status: str, comment: str | None = None) -> Optional[dict[str, Any]]:
        if not self.configured:
            return None
        rows = self.repo.list("jira_tickets", {"ticket_id": ticket_id}, limit=1)
        if not rows:
            return None
        row = rows[0]
        base = f"/rest/api/3/issue/{row['jira_issue_key']}"
        current = self._status(row["jira_issue_key"])
        if current.casefold() != status.casefold():
            transitions = self._call("GET", f"{base}/transitions").json().get("transitions", [])
            match = next((t for t in transitions if t["to"]["name"].casefold() == status.casefold()), None)
            if not match:
                names = ", ".join(sorted({t["to"]["name"] for t in transitions})) or "none"
                raise IntegrationError(f"Jira workflow has no transition to '{status}' from '{current}' (available: {names}).")
            self._call("POST", f"{base}/transitions", json={"transition": {"id": match["id"]}})
            current = self._status(row["jira_issue_key"])
            if current.casefold() != status.casefold():
                raise IntegrationError(f"Jira still reports {current}, expected {status}.")
        updated = self.repo.update("jira_tickets", row["jira_id"], {"jira_status": current, "last_updated": now_iso()})
        if comment:
            self.add_comment(ticket_id, comment)
        return updated

    def add_comment(self, ticket_id: str, text: str) -> bool:
        rows = self.repo.list("jira_tickets", {"ticket_id": ticket_id}, limit=1)
        if not rows or not self.configured:
            return False
        self._call("POST", f"/rest/api/3/issue/{rows[0]['jira_issue_key']}/comment", json={"body": _doc(text + "\n[SupportPilot]")})
        return True

    def _status(self, key: str) -> str:
        try:
            return self._call("GET", f"/rest/api/3/issue/{key}", params={"fields": "status"}).json()["fields"]["status"]["name"]
        except (KeyError, TypeError, ValueError):
            raise IntegrationError(f"Could not read Jira status for {key}.") from None

    def check(self) -> dict[str, Any]:
        if not self.configured:
            return {"ok": False, "message": "Not configured. Set JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN and JIRA_PROJECT_KEY."}
        try:
            me = self._call("GET", "/rest/api/3/myself").json()
            self._call("GET", f"/rest/api/3/project/{settings.jira_project_key}")
            return {"ok": True, "message": f"Connected as {me.get('displayName') or me.get('emailAddress') or settings.jira_email}."}
        except IntegrationError as exc:
            return {"ok": False, "message": str(exc)}

    def tickets(self):
        offset = 0
        while True:
            page, total = self.repo.ticket_page({}, 100, offset)
            links = self.repo.lookup("jira_tickets", "ticket_id", "*", [t["ticket_id"] for t in page])
            for ticket in page:
                if ticket.get("source") != "demo":
                    yield ticket, links.get(ticket["ticket_id"])
            offset += len(page)
            if not page or offset >= total:
                break

    def sync_missing(self, limit=100):
        result = {"created": 0, "failed": 0}
        if not self.configured:
            return result
        issues = None
        for ticket, link in self.tickets():
            tid = ticket["ticket_id"]
            target = JIRA_STATUS.get(ticket["status"])
            if not target or (link and link["jira_status"] == target):
                continue
            if limit <= 0:
                break
            limit -= 1
            try:
                if issues is None:
                    issues = self.project_issues()
                if not link:
                    matches = [key for key, item in issues.items() if item["ref"] == tid]
                    with _create_lock:
                        if self.repo.list("jira_tickets", {"ticket_id": tid}, limit=1):
                            continue
                        if len(matches) > 1:
                            raise IntegrationError("Multiple Jira matches. Review before retrying.")
                        if matches:
                            key = matches[0]
                            if self.repo.list("jira_tickets", {"jira_issue_key": key}, limit=1):
                                raise IntegrationError("Issue already linked to another ticket.")
                            self.link(tid, key, issues[key]["status"])
                            result["relinked"] = result.get("relinked", 0) + 1
                            continue
                        self.create_issue(ticket)
                        result["created"] += 1
                else:
                    remote = issues.get(link["jira_issue_key"])
                    if not remote or remote["ref"] != tid or remote["status"] not in (target, link["jira_status"]):
                        raise IntegrationError("Jira changed independently. Compare before updating.")
                self.update_status(tid, target)
                if link:
                    result["updated"] = result.get("updated", 0) + 1
                elif ticket.get("assigned_to"):
                    self.set_assignee(tid, self.repo.get("users", ticket["assigned_to"]))
            except IntegrationError as exc:
                result["failed"] += 1
                result.setdefault("errors", []).append(f"{tid}: {exc}")
                if issues is None:
                    break
        return result

    def account_id(self, user):
        email = user["email"].strip().casefold()
        mapped = account_map().get(email)
        params = {"project": settings.jira_project_key}
        params.update({"accountId": mapped} if mapped else {"query": email})
        people = self._call("GET", "/rest/api/3/user/assignable/search", params=params).json()
        ids = {p["accountId"] for p in people if p.get("active", True) and p.get("accountId")
               and (p["accountId"] == mapped if mapped else email and email == (p.get("emailAddress") or "").casefold())}
        if len(ids) != 1:
            raise IntegrationError("No unique assignable Jira account. Check project access and JIRA_ACCOUNT_MAP.")
        return ids.pop()

    def set_assignee(self, tid, user):
        if not self.configured:
            return
        rows = self.repo.list("jira_tickets", {"ticket_id": tid}, limit=1)
        if not rows:
            return
        base = "/rest/api/3/issue/" + rows[0]["jira_issue_key"]
        account = self.account_id(user) if user else None
        self._call("PUT", base + "/assignee", json={"accountId": account})
        fields = self._call("GET", base, params={"fields": "assignee"}).json()["fields"]
        if "assignee" not in fields or (fields["assignee"] or {}).get("accountId") != account:
            raise IntegrationError("Jira did not confirm the assignment.")

    def comments(self, key):
        start = 0
        while True:
            data = self._call("GET", f"/rest/api/3/issue/{key}/comment",
                              params={"startAt": start, "maxResults": 100}).json()
            yield from data["comments"]
            start += len(data["comments"])
            if start >= data["total"]:
                return
            if not data["comments"] or data.get("startAt", start) < start - len(data["comments"]):
                raise IntegrationError("Jira comment pagination stalled.")


def account_map():
    try:
        mapping = json.loads(settings.jira_account_map or "{}")
        if isinstance(mapping, dict) and all(isinstance(v, str) and v.strip() for v in mapping.values()):
            return {k.strip().casefold(): v.strip() for k, v in mapping.items()}
    except ValueError:
        pass
    raise IntegrationError("JIRA_ACCOUNT_MAP must be a JSON object mapping staff emails to Jira account IDs.")


def reply_text(comment):
    prefix = "Reply to requester by" if comment["author_role"] in ("admin", "support_engineer") else "Reply from requester"
    return f"{prefix} {comment['author_name']}:\n{comment['body']}\n[SupportPilot comment {comment['comment_id']}]"
