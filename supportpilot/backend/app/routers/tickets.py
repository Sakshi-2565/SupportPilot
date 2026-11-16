from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from .. import pipeline
from ..auth import current_user, staff_only
from ..db.repo import get_repo, now_iso
from ..integrations.jira import JiraClient
from ..schemas import AnalyzeRequest, StatusUpdate, TicketCreate

router = APIRouter(prefix="/api/v1/tickets", tags=["tickets"])


@router.post("", status_code=201)
def create_ticket(body: TicketCreate, user=Depends(current_user)):
    """Accept a ticket, classify it, score priority/severity, and run the agents."""
    data = body.model_dump()
    data["department"] = data.get("department") or user.get("department")

    return pipeline.process_ticket(
        get_repo(),
        requester_name=user["name"],
        requester_email=user["email"],
        **data
    )


@router.post("/analyze")
def analyze_ticket(body: AnalyzeRequest, user=Depends(current_user)):
    """Stateless live preview: category, priority, severity, SLA, and top articles."""
    if len((body.subject + body.description).strip()) < 5:
        raise HTTPException(
            status_code=422,
            detail="Provide at least a few words of ticket text."
        )

    return pipeline.analyze(
        body.subject,
        body.description,
        business_impact=body.business_impact,
        affected_users=body.affected_users,
        service_criticality=body.service_criticality
    )


@router.get("")
def list_tickets(
    status: Optional[str] = None,
    category: Optional[str] = None,
    priority: Optional[str] = None,
    severity: Optional[str] = None,
    q: Optional[str] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    user=Depends(current_user)
):
    """Employees see only their own tickets; support engineers and admins see all."""
    repo = get_repo()

    where = {
        key: value
        for key, value in {
            "status": status,
            "category": category,
            "priority": priority,
            "severity": severity
        }.items()
        if value
    }

    if user["role"] == "employee":
        where["user_id"] = user["user_id"]

    rows = repo.list(
        "tickets",
        where or None,
        "created_at",
        True
    )

    if q:
        search_text = q.lower()
        rows = [
            row for row in rows
            if search_text in (
                row["subject"] + " " + row["ticket_id"]
            ).lower()
        ]

    total = len(rows)
    page = rows[offset:offset + limit]

    users = {
        item["user_id"]: item
        for item in repo.list("users")
    }

    jira = {
        item["ticket_id"]: item
        for item in repo.list("jira_tickets")
    }

    for row in page:
        requester = users.get(row.get("user_id")) or {}

        row["requester_name"] = requester.get("name")
        row["requester_email"] = requester.get("email")
        row["jira_key"] = (
            jira.get(row["ticket_id"]) or {}
        ).get("jira_issue_key")

    return {
        "total": total,
        "items": page
    }


@router.get("/{ticket_id}")
def get_ticket(ticket_id: str, user=Depends(current_user)):
    detail = pipeline.get_ticket_detail(get_repo(), ticket_id)

    # Employees cannot access another user's ticket.
    if (
        not detail
        or (
            user["role"] == "employee"
            and detail["ticket"]["user_id"] != user["user_id"]
        )
    ):
        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    return detail


@router.patch("/{ticket_id}/status")
def update_status(
    ticket_id: str,
    body: StatusUpdate,
    user=Depends(staff_only)
):
    repo = get_repo()

    if not repo.get("tickets", ticket_id):
        raise HTTPException(
            status_code=404,
            detail="Ticket not found"
        )

    patch = {
        "status": body.status,
        "updated_at": now_iso()
    }

    if body.status in {"Resolved", "Closed"}:
        patch["resolved_at"] = now_iso()

    repo.update("tickets", ticket_id, patch)

    pipeline.log(
        repo,
        ticket_id,
        "status_changed",
        f"{user['name']} ({user['role']})",
        {
            "status": body.status,
            "note": body.note
        }
    )

    jira_status = {
        "Resolved": "Done",
        "Closed": "Done",
        "In Progress": "In Progress"
    }.get(body.status)

    if jira_status:
        JiraClient(repo).update_status(
            ticket_id,
            jira_status,
            body.note
        )

    for escalation in repo.list(
        "escalations",
        {"ticket_id": ticket_id}
    ):
        if body.status in {"Resolved", "Closed"}:
            repo.update(
                "escalations",
                escalation["escalation_id"],
                {"status": "Resolved"}
            )

        elif body.status == "In Progress":
            repo.update(
                "escalations",
                escalation["escalation_id"],
                {"status": "In Progress"}
            )

    return pipeline.get_ticket_detail(repo, ticket_id)