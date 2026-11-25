"""Jira Cloud integration with a local mock mode."""
from __future__ import annotations

import logging
import hashlib
import hmac
from typing import Any
from urllib.parse import urlsplit

from ..config import settings
from ..db.repo import Repository, new_id, now_iso
from .errors import IntegrationError

log = logging.getLogger("supportpilot.jira")


class JiraIntegrationError(IntegrationError):
    """Jira configuration or API error."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code

# Status and priority mappings.

PRIORITY_MAP: dict[str, str] = {
    "Critical": "Highest", "High": "High", "Medium": "Medium", "Low": "Low",
}
PRIORITY_REVERSE: dict[str, str] = {v: k for k, v in PRIORITY_MAP.items()}

# SupportPilot status to Jira.
STATUS_TO_JIRA: dict[str, str] = {
    "Open": "To Do", "Processing": "To Do", "In Progress": "In Progress",
    "Escalated": "In Progress", "AI Resolved": "Done", "Resolved": "Done", "Closed": "Done",
}

# Jira status category to SupportPilot status.
JIRA_STATUS_CATEGORY_MAP: dict[str, str] = {
    "new": "Open", "indeterminate": "In Progress", "done": "Resolved",
}


class JiraClient:
    """Jira client for mock and real modes."""

    def __init__(self, repo: Repository):
        self.repo = repo
        self.mode = settings.jira_mode
        if self.mode not in {"mock", "real"}:
            raise JiraIntegrationError("JIRA_MODE must be 'mock' or 'real'.", 503)

    @property
    def configured(self) -> bool:
        return self.mode == "mock" or settings.jira_configured

    def create_issue(self, ticket: dict[str, Any], summary_extra: str = "") -> dict[str, Any]:
        """Create and store a Jira issue."""
        existing = self.get_by_ticket(ticket["ticket_id"])
        if existing:
            return existing
        if self.mode == "real":
            key, url, remote_id = self._real_create(ticket)
        else:
            n = self.repo.count("jira_tickets") + 101
            key = f"{settings.jira_project_key}-{n}"
            url = f"https://mock-jira.local/browse/{key}"
            remote_id = f"mock-{n}"

        jira_priority = PRIORITY_MAP.get(ticket.get("priority", "Medium"), "Medium")
        return self.repo.insert("jira_tickets", {
            "jira_id": new_id("JRA"),
            "ticket_id": ticket["ticket_id"],
            "jira_issue_key": key,
            "jira_remote_id": remote_id,
            "jira_status": "To Do",
            "jira_priority": jira_priority,
            "jira_assignee": None,
            "jira_assignee_account_id": None,
            "jira_url": url,
            "mode": "jira-cloud" if self.mode == "real" else "mock",
            "sync_enabled": True,
            "last_synced": now_iso(),
            "last_updated": now_iso(),
        })

    def update_status(
        self,
        ticket_id: str,
        status: str,
        comment: str | None = None,
        *,
        reflect_to_ticket: bool = False,
    ) -> dict[str, Any] | None:
        """Update Jira status and optionally mirror it locally."""
        rows = self.repo.list("jira_tickets", where={"ticket_id": ticket_id}, limit=1)
        if not rows:
            return None
        row = rows[0]
        jira_status = STATUS_TO_JIRA.get(status, status)
        if self.mode == "real":
            self._real_transition(row["jira_issue_key"], jira_status, comment)
        updated = self.repo.update("jira_tickets", row["jira_id"], {
            "jira_status": jira_status, "last_synced": now_iso(), "last_updated": now_iso(),
        })
        if reflect_to_ticket:
            self._reflect_status_to_ticket(ticket_id, jira_status)
        return updated

    def update_priority(self, ticket_id: str, sp_priority: str) -> dict[str, Any] | None:
        """Update Jira and SupportPilot priority."""
        rows = self.repo.list("jira_tickets", where={"ticket_id": ticket_id}, limit=1)
        if not rows:
            return None
        row = rows[0]
        jira_priority = PRIORITY_MAP.get(sp_priority, "Medium")
        if self.mode == "real":
            self._real_update_fields(row["jira_issue_key"], {"priority": {"name": jira_priority}})
        updated = self.repo.update("jira_tickets", row["jira_id"], {
            "jira_priority": jira_priority, "last_synced": now_iso(), "last_updated": now_iso(),
        })
        self._reflect_priority_to_ticket(ticket_id, jira_priority)
        return updated

    def assign_issue(self, ticket_id: str, assignee_account_id: str | None, assignee_display: str | None = None) -> dict[str, Any] | None:
        """Assign or unassign the issue."""
        rows = self.repo.list("jira_tickets", where={"ticket_id": ticket_id}, limit=1)
        if not rows:
            return None
        row = rows[0]
        account_id = (assignee_account_id or "").strip() or None
        if self.mode == "real":
            self._real_assign(row["jira_issue_key"], account_id)
        display = (assignee_display or account_id) if account_id else assignee_display or "Unassigned"
        return self.repo.update("jira_tickets", row["jira_id"], {
            "jira_assignee": display, "jira_assignee_account_id": account_id,
            "last_synced": now_iso(), "last_updated": now_iso(),
        })

    def add_comment(self, ticket_id: str, comment: str) -> dict[str, Any] | None:
        """Add a comment to the issue."""
        rows = self.repo.list("jira_tickets", where={"ticket_id": ticket_id}, limit=1)
        if not rows:
            return None
        row = rows[0]
        if self.mode == "real":
            self._real_add_comment(row["jira_issue_key"], comment)
        return self.repo.update("jira_tickets", row["jira_id"], {"last_updated": now_iso()})

    def get_remote_issue(self, jira_issue_key: str) -> dict[str, Any] | None:
        """Fetch an issue from Jira Cloud."""
        if self.mode != "real":
            return None
        return self._real_get_issue(jira_issue_key)

    def sync_issue(self, jira_id: str) -> dict[str, Any] | None:
        """Pull an issue's current fields into SupportPilot."""
        row = self.repo.get("jira_tickets", jira_id)
        if not row:
            return None
        if self.mode != "real":
            synced_at = now_iso()
            return self.repo.update("jira_tickets", jira_id, {"last_synced": synced_at, "last_updated": synced_at})
        remote = self._real_get_issue(row["jira_issue_key"])
        if not remote:
            return row
        patch = self._extract_sync_patch(remote)
        patch["last_synced"] = now_iso()
        patch["last_updated"] = patch["last_synced"]
        updated = self.repo.update("jira_tickets", jira_id, patch)
        self._reflect_status_to_ticket(row["ticket_id"], remote.get("fields", {}).get("status", {}))
        self._reflect_priority_to_ticket(row["ticket_id"], patch.get("jira_priority"))
        return updated

    def sync_all(self) -> list[dict[str, Any]]:
        """Sync all enabled Jira issues."""
        results = []
        for row in self.repo.list("jira_tickets"):
            if row.get("sync_enabled") is False:
                continue
            updated = self.sync_issue(row["jira_id"])
            if updated:
                results.append(updated)
        return results

    def handle_webhook(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Apply a Jira webhook update to its linked ticket."""
        event = payload.get("webhookEvent", payload.get("issue_event_type_name", "unknown"))
        issue = payload.get("issue", {})
        if not isinstance(issue, dict):
            return {"synced": False, "reason": "invalid issue payload"}
        key = issue.get("key", "")
        if not isinstance(key, str) or not key.strip():
            return {"synced": False, "reason": "no issue key in payload"}

        rows = self.repo.list("jira_tickets", where={"jira_issue_key": key}, limit=1)
        if not rows:
            return {"synced": False, "reason": f"issue {key} not tracked by SupportPilot"}

        row = rows[0]
        patch = self._extract_sync_patch_from_webhook(issue)
        if not patch:
            return {"synced": False, "reason": "webhook issue has no sync fields"}
        patch["last_synced"] = now_iso()
        patch["last_updated"] = now_iso()
        self.repo.update("jira_tickets", row["jira_id"], patch)

        status_obj = issue.get("fields", {}).get("status") or {}
        self._reflect_status_to_ticket(row["ticket_id"], status_obj)
        self._reflect_priority_to_ticket(row["ticket_id"], patch.get("jira_priority"))

        log.info("Jira webhook processed: event=%s key=%s ticket=%s", event, key, row["ticket_id"])
        return {"synced": True, "event": event, "jira_key": key, "ticket_id": row["ticket_id"]}

    @staticmethod
    def verify_webhook_signature(body: bytes, signature: str | None) -> bool:
        """Verify the Jira webhook signature."""
        secret = settings.jira_webhook_secret
        if not secret:
            return settings.jira_mode != "real"
        if not signature or "=" not in signature:
            return False
        method, supplied_digest = signature.split("=", 1)
        if method.casefold() != "sha256":
            return False
        expected_digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected_digest, supplied_digest.strip().casefold())

    def get_by_ticket(self, ticket_id: str) -> dict[str, Any] | None:
        rows = self.repo.list("jira_tickets", where={"ticket_id": ticket_id}, limit=1)
        return rows[0] if rows else None

    def list_issues(self, limit: int = 50) -> list[dict[str, Any]]:
        return self.repo.list("jira_tickets", order_by="last_updated", desc=True, limit=limit)

    def get_sync_summary(self) -> dict[str, Any]:
        total = self.repo.count("jira_tickets")
        synced = len([r for r in self.repo.list("jira_tickets") if r.get("last_synced")])
        return {
            "mode": self.mode, "project_key": settings.jira_project_key,
            "total_issues": total, "synced_issues": synced,
            "jira_base_url": settings.jira_base_url or "(not configured)",
            "configured": self.configured,
        }

    def check(self) -> dict[str, Any]:
        if self.mode == "mock":
            return {"ok": False, "message": "Mock mode is active; Jira Cloud is not connected."}
        if not self._has_real_config():
            return {"ok": False, "message": "Set JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN and JIRA_PROJECT_KEY."}
        try:
            account = self._request("GET", "myself").json()
            self._request("GET", f"project/{settings.jira_project_key}")
            name = account.get("displayName") or account.get("emailAddress") or settings.jira_email
            return {"ok": True, "message": f"Connected as {name}."}
        except JiraIntegrationError as exc:
            return {"ok": False, "message": str(exc)}

    def sync_missing(self, limit: int = 100) -> dict[str, int]:
        created = failed = 0
        have = {row["ticket_id"] for row in self.repo.list("jira_tickets", limit=5000)}
        for ticket in self.repo.list("tickets", order_by="created_at", limit=limit):
            if ticket["ticket_id"] in have or ticket.get("source") == "demo":
                continue
            try:
                self.create_issue(ticket)
                target = {
                    "AI Resolved": "Done", "Resolved": "Done", "Closed": "Done",
                    "Escalated": "In Progress", "In Progress": "In Progress",
                }.get(ticket.get("status"))
                if target:
                    self.update_status(ticket["ticket_id"], target)
                created += 1
            except JiraIntegrationError:
                failed += 1
        return {"created": created, "failed": failed}

    @staticmethod
    def _has_real_config() -> bool:
        parsed = urlsplit(settings.jira_base_url)
        local_http = parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"}
        return bool(
            (parsed.scheme == "https" or local_http) and parsed.netloc and settings.jira_email
            and settings.jira_api_token and settings.jira_project_key
        )

    def _auth(self) -> dict[str, str]:
        import base64
        parsed = urlsplit(settings.jira_base_url)
        local_http = parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"}
        if not self._has_real_config() or (parsed.scheme != "https" and not local_http) or not parsed.netloc:
            raise JiraIntegrationError(
                "Real Jira mode needs an HTTPS JIRA_BASE_URL, JIRA_EMAIL, JIRA_API_TOKEN and JIRA_PROJECT_KEY.", 503,
            )
        token = base64.b64encode(f"{settings.jira_email}:{settings.jira_api_token}".encode()).decode()
        return {"Authorization": f"Basic {token}", "Content-Type": "application/json", "Accept": "application/json"}

    def _api_url(self, path: str) -> str:
        return f"{settings.jira_base_url.rstrip('/')}/rest/api/3/{path.lstrip('/')}"

    def _request(self, method: str, path: str, **kwargs):
        import requests

        try:
            response = requests.request(
                method, self._api_url(path), headers=self._auth(), timeout=20, **kwargs,
            )
            response.raise_for_status()
            return response
        except JiraIntegrationError:
            raise
        except requests.RequestException as exc:
            status = exc.response.status_code if exc.response is not None else 502
            log.warning("Jira API request failed: method=%s path=%s status=%s", method, path, status)
            raise JiraIntegrationError(f"Jira API request failed (HTTP {status}). Check Jira access and project permissions.") from exc

    def _real_create(self, ticket: dict[str, Any]) -> tuple[str, str, str]:
        description_content = [
            self._adf_block("SupportPilot ticket", "heading", level=2),
            self._adf_block(
                f"{ticket['description']}\n\n"
                f"SupportPilot ticket: {ticket['ticket_id']} | "
                f"Severity: {ticket.get('severity')} | Priority: {ticket.get('priority')}"
            ),
        ]
        if ticket.get("diagnosis_summary"):
            description_content.extend([
                self._adf_block("Diagnosis", "heading", level=2),
                self._adf_block(str(ticket["diagnosis_summary"])),
            ])

        articles = ticket.get("retrieved_articles") or []
        if articles:
            article_lines = [
                " — ".join(part for part in (
                    str(article.get("title", "Knowledge article")),
                    str(article.get("source", "")),
                    f"relevance {float(article['score']):.2f}" if article.get("score") is not None else "",
                ) if part)
                for article in articles if isinstance(article, dict)
            ]
            if article_lines:
                description_content.extend([
                    self._adf_block("Retrieved knowledge", "heading", level=2),
                    self._adf_list(article_lines),
                ])

        if ticket.get("resolution"):
            description_content.extend([
                self._adf_block("AI resolution recommendation", "heading", level=2),
                self._adf_block(str(ticket["resolution"])),
            ])
        steps = [str(step) for step in ticket.get("resolution_steps", []) if str(step).strip()]
        if steps:
            description_content.append(self._adf_block("Recommended steps", "heading", level=3))
            description_content.append(self._adf_list(steps, list_type="orderedList"))
        sources = [str(source) for source in ticket.get("resolution_sources", []) if str(source).strip()]
        if sources:
            description_content.extend([
                self._adf_block("Sources cited", "heading", level=3),
                self._adf_list(sources),
            ])
        if ticket.get("resolution_grounded") is not None:
            confidence = ticket.get("resolution_confidence")
            confidence_text = f"; confidence {float(confidence):.2f}" if confidence is not None else ""
            grounded_text = "grounded" if ticket["resolution_grounded"] else "not verified as grounded"
            description_content.append(self._adf_block(f"Validation: {grounded_text}{confidence_text}."))
        if ticket.get("escalation_reason"):
            team = ticket.get("escalation_team") or "Support"
            description_content.extend([
                self._adf_block("Human follow-up", "heading", level=2),
                self._adf_block(f"Assigned team: {team}. Reason: {ticket['escalation_reason']}"),
            ])

        body = {"fields": {
            "project": {"key": settings.jira_project_key},
            "summary": f"[{ticket.get('category', 'IT')}] {ticket['subject']}"[:250],
            "issuetype": {"name": settings.jira_issue_type},
            "priority": {"name": PRIORITY_MAP.get(ticket.get("priority", "Medium"), "Medium")},
            "labels": ["supportpilot", str(ticket.get("category", "general")).lower().replace(" ", "-")],
            "description": {"type": "doc", "version": 1, "content": description_content},
        }}
        r = self._request("POST", "issue", json=body)
        data = r.json()
        key = data["key"]
        remote_id = data["id"]
        return key, f"{settings.jira_base_url.rstrip('/')}/browse/{key}", remote_id

    @staticmethod
    def _adf_block(text: str, block_type: str = "paragraph", level: int | None = None) -> dict[str, Any]:
        block: dict[str, Any] = {
            "type": block_type,
            "content": [{"type": "text", "text": text}],
        }
        if level is not None:
            block["attrs"] = {"level": level}
        return block

    @classmethod
    def _adf_list(cls, items: list[str], list_type: str = "bulletList") -> dict[str, Any]:
        return {
            "type": list_type,
            "content": [
                {"type": "listItem", "content": [cls._adf_block(item)]}
                for item in items
            ],
        }

    def _real_get_issue(self, key: str) -> dict[str, Any] | None:
        r = self._request("GET", f"issue/{key}", params={"fields": "status,priority,assignee,summary,updated"})
        return r.json()

    def _real_transition(self, key: str, status: str, comment: str | None) -> None:
        transitions = self._request("GET", f"issue/{key}/transitions").json().get("transitions", [])
        match = next((t for t in transitions if t.get("to", {}).get("name", "").casefold() == status.casefold()), None)
        if not match:
            raise JiraIntegrationError(f"Jira has no available transition to '{status}' for {key}.", 409)
        if comment:
            self._real_add_comment(key, comment)
        self._request("POST", f"issue/{key}/transitions", json={"transition": {"id": match["id"]}})

    def _real_update_fields(self, key: str, fields: dict[str, Any]) -> None:
        self._request("PUT", f"issue/{key}", json={"fields": fields})

    def _real_assign(self, key: str, account_id: str | None) -> None:
        self._request("PUT", f"issue/{key}/assignee", json={"accountId": account_id})

    def _real_add_comment(self, key: str, comment: str) -> None:
        self._request("POST", f"issue/{key}/comment", json={"body": {"type": "doc", "version": 1, "content": [
            {"type": "paragraph", "content": [{"type": "text", "text": comment}]}
        ]}})

    @staticmethod
    def _extract_sync_patch(remote: dict[str, Any]) -> dict[str, Any]:
        fields = remote.get("fields", {})
        status_obj = fields.get("status", {})
        priority_obj = fields.get("priority", {})
        assignee = fields.get("assignee") or {}
        return {
            "jira_status": status_obj.get("name", "To Do"),
            "jira_priority": priority_obj.get("name"),
            "jira_assignee": assignee.get("displayName") or assignee.get("accountId") or "Unassigned",
            "jira_assignee_account_id": assignee.get("accountId"),
        }

    @staticmethod
    def _extract_sync_patch_from_webhook(issue: dict[str, Any]) -> dict[str, Any]:
        fields = issue.get("fields", {})
        patch: dict[str, Any] = {}
        if "status" in fields:
            patch["jira_status"] = (fields.get("status") or {}).get("name")
        if "priority" in fields:
            patch["jira_priority"] = (fields.get("priority") or {}).get("name")
        if "assignee" in fields:
            assignee = fields.get("assignee") or {}
            patch["jira_assignee"] = assignee.get("displayName") or assignee.get("accountId") or "Unassigned"
            patch["jira_assignee_account_id"] = assignee.get("accountId")
        return patch

    def _reflect_status_to_ticket(self, ticket_id: str, jira_status: dict[str, Any] | str | None) -> None:
        if not jira_status:
            return
        status_obj = jira_status if isinstance(jira_status, dict) else {"name": jira_status}
        jira_lower = str(status_obj.get("name", "")).casefold()
        category = str((status_obj.get("statusCategory") or {}).get("key", "")).casefold()
        sp_status = JIRA_STATUS_CATEGORY_MAP.get(category)
        if not sp_status:
            if jira_lower in {"done", "closed", "resolved"}:
                sp_status = "Resolved"
            elif jira_lower in {"in progress", "in review", "in development"}:
                sp_status = "In Progress"
            elif jira_lower in {"to do", "open", "backlog"}:
                sp_status = "Open"
        if sp_status:
            ticket = self.repo.get("tickets", ticket_id)
            if ticket:
                patch: dict[str, Any] = {"status": sp_status, "updated_at": now_iso()}
                if sp_status == "Resolved":
                    patch["resolved_at"] = now_iso()
                    patch["resolution_type"] = "human"
                else:
                    patch["resolved_at"] = None
                    patch["resolution_type"] = None
                self.repo.update("tickets", ticket_id, patch)

    def _reflect_priority_to_ticket(self, ticket_id: str, jira_priority: str | None) -> None:
        if not jira_priority:
            return
        sp_priority = PRIORITY_REVERSE.get(jira_priority)
        if sp_priority:
            self.repo.update("tickets", ticket_id, {"priority": sp_priority, "updated_at": now_iso()})
