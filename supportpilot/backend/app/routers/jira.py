"""Jira management endpoints."""
from __future__ import annotations

import json
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

from ..auth import staff_only
from ..config import settings
from ..db.repo import get_repo, now_iso
from ..integrations.jira import JiraClient
from .. import pipeline

router = APIRouter(prefix="/api/v1/jira", tags=["jira"])


class JiraAssignRequest(BaseModel):
    ticket_id: str
    assignee_account_id: Optional[str] = None
    assignee_display: Optional[str] = None


class JiraCommentRequest(BaseModel):
    ticket_id: str
    comment: str = Field(..., min_length=1, max_length=5000)


class JiraPriorityRequest(BaseModel):
    ticket_id: str
    priority: str = Field(..., pattern=r"^(Critical|High|Medium|Low)$")


class JiraStatusRequest(BaseModel):
    ticket_id: str
    status: str = Field(..., min_length=1, max_length=100)
    comment: Optional[str] = Field(None, max_length=5000)


@router.get("/summary")
def jira_summary(user=Depends(staff_only)):
    """Get Jira integration status."""
    repo = get_repo()
    jira = JiraClient(repo)
    summary = jira.get_sync_summary()
    summary["recent_issues"] = jira.list_issues(limit=10)
    return summary


@router.get("/issues")
def list_jira_issues(limit: int = Query(50, ge=1, le=500), user=Depends(staff_only)):
    """List linked Jira issues."""
    repo = get_repo()
    jira = JiraClient(repo)
    issues = jira.list_issues(limit=limit)
    for issue in issues:
        ticket = repo.get("tickets", issue["ticket_id"])
        if ticket:
            issue["ticket_subject"] = ticket.get("subject")
            issue["ticket_status"] = ticket.get("status")
            issue["ticket_priority"] = ticket.get("priority")
            issue["ticket_severity"] = ticket.get("severity")
    return {"total": len(issues), "items": issues}


@router.get("/issues/{ticket_id}")
def get_jira_issue(ticket_id: str, user=Depends(staff_only)):
    """Get a ticket's linked Jira issue."""
    repo = get_repo()
    jira = JiraClient(repo)
    issue = jira.get_by_ticket(ticket_id)
    if not issue:
        raise HTTPException(404, f"No Jira issue found for ticket {ticket_id}")
    remote = jira.get_remote_issue(issue["jira_issue_key"]) if jira.mode == "real" else None
    return {"local": issue, "remote": remote}


@router.post("/issues/{ticket_id}/sync")
def sync_jira_issue(ticket_id: str, user=Depends(staff_only)):
    """Sync one linked issue."""
    repo = get_repo()
    jira = JiraClient(repo)
    issue = jira.get_by_ticket(ticket_id)
    if not issue:
        raise HTTPException(404, f"No Jira issue found for ticket {ticket_id}")
    updated = jira.sync_issue(issue["jira_id"])
    pipeline.log(repo, ticket_id, "jira_synced", "jira", {"key": issue["jira_issue_key"], "mode": jira.mode})
    return updated


@router.post("/sync-all")
def sync_all_issues(user=Depends(staff_only)):
    """Sync all linked issues."""
    repo = get_repo()
    jira = JiraClient(repo)
    results = jira.sync_all()
    return {"synced": len(results), "issues": results}


@router.post("/assign")
def assign_jira_issue(body: JiraAssignRequest, user=Depends(staff_only)):
    """Assign or unassign a linked issue."""
    repo = get_repo()
    jira = JiraClient(repo)
    if jira.mode == "real" and not body.assignee_account_id and body.assignee_display not in (None, "Unassigned"):
        raise HTTPException(422, "Jira Cloud assignments require a Jira account ID.")
    result = jira.assign_issue(body.ticket_id, body.assignee_account_id, body.assignee_display)
    if not result:
        raise HTTPException(404, f"No Jira issue found for ticket {body.ticket_id}")
    pipeline.log(repo, body.ticket_id, "jira_assigned", f"{user['name']}",
                 {"assignee": body.assignee_display or body.assignee_account_id})
    return result


@router.post("/comment")
def add_jira_comment(body: JiraCommentRequest, user=Depends(staff_only)):
    """Add a comment to a linked issue."""
    repo = get_repo()
    jira = JiraClient(repo)
    result = jira.add_comment(body.ticket_id, f"[{user['name']}] {body.comment}")
    if not result:
        raise HTTPException(404, f"No Jira issue found for ticket {body.ticket_id}")
    pipeline.log(repo, body.ticket_id, "jira_comment", user["name"], {"comment": body.comment[:200]})
    return result


@router.post("/priority")
def update_jira_priority(body: JiraPriorityRequest, user=Depends(staff_only)):
    """Update a linked issue's priority."""
    repo = get_repo()
    jira = JiraClient(repo)
    result = jira.update_priority(body.ticket_id, body.priority)
    if not result:
        raise HTTPException(404, f"No Jira issue found for ticket {body.ticket_id}")
    pipeline.log(repo, body.ticket_id, "jira_priority_updated", user["name"], {"priority": body.priority})
    return result


@router.post("/status")
def update_jira_status(body: JiraStatusRequest, user=Depends(staff_only)):
    """Update a linked issue's status."""
    repo = get_repo()
    jira = JiraClient(repo)
    result = jira.update_status(body.ticket_id, body.status, body.comment, reflect_to_ticket=True)
    if not result:
        raise HTTPException(404, f"No Jira issue found for ticket {body.ticket_id}")
    pipeline.log(repo, body.ticket_id, "jira_status_updated", user["name"],
                 {"status": body.status, "comment": body.comment})
    return result


def jira_webhook(payload: dict[str, Any]):
    """Process an authenticated Jira webhook."""
    repo = get_repo()
    jira = JiraClient(repo)
    result = jira.handle_webhook(payload)
    if result.get("synced") and result.get("ticket_id"):
        pipeline.log(repo, result["ticket_id"], "jira_webhook", "jira",
                     {"event": result.get("event"), "key": result.get("jira_key")})
    return result


@router.post("/webhook")
async def receive_jira_webhook(request: Request):
    """Verify and process a Jira webhook."""
    jira = JiraClient(get_repo())
    if jira.mode == "real" and not settings.jira_webhook_secret:
        raise HTTPException(503, "Set JIRA_WEBHOOK_SECRET and configure the same secret on the Jira webhook.")
    raw_body = await request.body()
    if not jira.verify_webhook_signature(raw_body, request.headers.get("X-Hub-Signature")):
        raise HTTPException(401, "Invalid Jira webhook signature.")
    try:
        payload = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(400, "Webhook body must be valid JSON.") from None
    if not isinstance(payload, dict):
        raise HTTPException(400, "Webhook body must be a JSON object.")
    return jira_webhook(payload)
