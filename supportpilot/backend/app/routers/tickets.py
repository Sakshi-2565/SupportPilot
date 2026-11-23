from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from .. import attachments, audit, drafts, pipeline, similar, tracking
from ..auth import current_user, staff_only
from ..db.repo import get_repo
from ..schemas import (AnalyzeRequest, AssignRequest, AttachmentUpload, SimilarRequest, CommentCreate, FeedbackRequest, ReopenRequest, StatusUpdate,
                       SuggestionReview, TicketCreate)

router = APIRouter(prefix="/api/v1/tickets", tags=["tickets"])
NOT_FOUND = HTTPException(404, "Ticket not found")


@router.post("", status_code=201)
def create_ticket(body: TicketCreate, user=Depends(current_user)):
    """Accept a ticket from the signed-in user, classify it, score priority/severity, run the agents."""
    data = body.model_dump()
    data["department"] = data.get("department") or user.get("department")
    repo = get_repo()
    return tracking.present(repo, pipeline.process_ticket(repo, requester_name=user["name"], requester_email=user["email"], **data), user)


@router.post("/similar")
def similar_tickets(body: SimilarRequest, user=Depends(current_user)):
    return similar.find(get_repo(), body.subject, body.description, user)


@router.post("/analyze")
def analyze_ticket(body: AnalyzeRequest, user=Depends(current_user)):
    if len((body.subject + body.description).strip()) < 5:
        raise HTTPException(422, "Provide at least a few words of ticket text.")
    return pipeline.analyze(body.subject, body.description, business_impact=body.business_impact,
                            affected_users=body.affected_users, service_criticality=body.service_criticality)


@router.get("")
def list_tickets(status: Optional[str] = None, category: Optional[str] = None, priority: Optional[str] = None,
                 severity: Optional[str] = None, q: Optional[str] = None,
                 assigned: Optional[str] = Query(None, description="me | unassigned | <user id>"),
                 sla: Optional[str] = Query(None, description="breached | at_risk"),
                 limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0), user=Depends(current_user)):
    repo = get_repo()
    where = {k: v for k, v in {"status": status, "category": category, "priority": priority, "severity": severity}.items() if v}
    if user["role"] == "employee":
        where["user_id"] = user["user_id"]
    rows = repo.list("tickets", where or None, "created_at", True)
    if user["role"] != "employee":
        if assigned == "me":
            rows = [r for r in rows if r.get("assigned_to") == user["user_id"]]
        elif assigned == "unassigned":
            rows = [r for r in rows if not r.get("assigned_to") and r["status"] in tracking.OPEN_STATES]
        elif assigned:
            rows = [r for r in rows if r.get("assigned_to") == assigned]
    for r in rows:
        r["sla_state"] = tracking.sla_view(r)["state"] if r["status"] in tracking.OPEN_STATES or r["status"] in tracking.DONE_STATES else "none"
    if sla:
        rows = [r for r in rows if r["sla_state"] == sla and r["status"] in tracking.OPEN_STATES]
    if q:
        ql = q.lower()
        rows = [r for r in rows if ql in (r["subject"] + " " + r["ticket_id"]).lower()]
    total = len(rows)
    page = rows[offset: offset + limit]
    users = {u["user_id"]: u for u in repo.list("users")}
    jira = {j["ticket_id"]: j for j in repo.list("jira_tickets")}
    for r in page:
        u = users.get(r.get("user_id")) or {}
        r["requester_name"], r["requester_email"] = u.get("name"), u.get("email")
        r["jira_key"] = (jira.get(r["ticket_id"]) or {}).get("jira_issue_key")
    return {"total": total, "items": page}


def _load(ticket_id: str, user: dict) -> dict:
    t = get_repo().get("tickets", ticket_id)
    if not t or (user["role"] == "employee" and t["user_id"] != user["user_id"]):
        raise NOT_FOUND
    return t


def _run(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except tracking.TrackingError as exc:
        raise HTTPException(exc.status, str(exc)) from exc


def _detail(ticket_id: str, user: dict) -> dict:
    repo = get_repo()
    return tracking.present(repo, pipeline.get_ticket_detail(repo, ticket_id), user)


@router.get("/{ticket_id}")
def get_ticket(ticket_id: str, user=Depends(current_user)):
    _load(ticket_id, user)
    return _detail(ticket_id, user)


@router.patch("/{ticket_id}/status")
def update_status(ticket_id: str, body: StatusUpdate, user=Depends(staff_only)):
    _load(ticket_id, user)
    _run(tracking.set_status, get_repo(), ticket_id, body.status, user, body.note)
    return _detail(ticket_id, user)


@router.post("/{ticket_id}/comments", status_code=201)
def add_comment(ticket_id: str, body: CommentCreate, user=Depends(current_user)):
    _load(ticket_id, user)
    _run(tracking.add_comment, get_repo(), ticket_id, user, body.body, internal=body.internal,
         request_info=body.request_info and tracking.is_staff(user))
    return _detail(ticket_id, user)


@router.post("/{ticket_id}/assign")
def assign_ticket(ticket_id: str, body: AssignRequest, user=Depends(staff_only)):
    repo = get_repo()
    _load(ticket_id, user)
    target = None
    if body.assignee_id:
        target = user if body.assignee_id == "me" else repo.get("users", body.assignee_id)
        if not target:
            raise HTTPException(404, "That person does not exist.")
        if target["user_id"] != user["user_id"] and user["role"] != "admin":
            raise HTTPException(403, "Only an admin can assign a ticket to someone else. You can assign it to yourself.")
    elif repo.get("tickets", ticket_id).get("assigned_to") not in (None, user["user_id"]) and user["role"] != "admin":
        raise HTTPException(403, "Only an admin can take a ticket away from another engineer.")
    _run(tracking.assign, repo, ticket_id, target, user)
    return _detail(ticket_id, user)


@router.post("/{ticket_id}/feedback")
def feedback(ticket_id: str, body: FeedbackRequest, user=Depends(current_user)):
    _load(ticket_id, user)
    _run(tracking.submit_feedback, get_repo(), ticket_id, user, body.outcome, body.rating, body.comment)
    return _detail(ticket_id, user)


@router.post("/{ticket_id}/reopen")
def reopen_ticket(ticket_id: str, body: ReopenRequest, user=Depends(current_user)):
    _load(ticket_id, user)
    _run(tracking.reopen, get_repo(), ticket_id, user, body.reason)
    return _detail(ticket_id, user)


@router.post("/{ticket_id}/suggestion/review")
def review_suggestion(ticket_id: str, body: SuggestionReview, user=Depends(staff_only)):
    _load(ticket_id, user)
    _run(tracking.review_suggestion, get_repo(), ticket_id, user, body.decision)
    return _detail(ticket_id, user)


def _attach_run(fn, *args):
    try:
        return fn(*args)
    except attachments.AttachmentError as exc:
        raise HTTPException(exc.status, str(exc)) from exc


@router.post("/{ticket_id}/attachments", status_code=201)
def upload_attachment(ticket_id: str, body: AttachmentUpload, user=Depends(current_user)):
    repo = get_repo()
    t = _load(ticket_id, user)
    meta = _attach_run(attachments.add, repo, t, user, body.filename, body.data_b64)
    tracking.log(repo, ticket_id, "attachment_added", tracking.actor_label(user), {"filename": meta["filename"], "size": meta["size"]})
    audit.record(repo, user, "attachment_added", "ticket", ticket_id, {"file": meta["filename"], "size": meta["size"]})
    if not tracking.is_staff(user):
        tracking.notify_owner_side(repo, t, "attachment", f"New file on {ticket_id}", f"{user['name']} attached {meta['filename']} to \"{t['subject']}\".", exclude=user["user_id"])
    return {"attachment": meta, "attachments": attachments.list_for(repo, ticket_id)}


@router.get("/{ticket_id}/attachments/{attachment_id}")
def download_attachment(ticket_id: str, attachment_id: str, user=Depends(current_user)):
    _load(ticket_id, user)
    return _attach_run(attachments.fetch, get_repo(), ticket_id, attachment_id)


@router.delete("/{ticket_id}/attachments/{attachment_id}")
def delete_attachment(ticket_id: str, attachment_id: str, user=Depends(current_user)):
    repo = get_repo()
    _load(ticket_id, user)
    _attach_run(attachments.remove, repo, ticket_id, attachment_id, user)
    audit.record(repo, user, "attachment_removed", "ticket", ticket_id, {"attachment": attachment_id})
    return {"attachments": attachments.list_for(repo, ticket_id)}


@router.post("/{ticket_id}/draft-reply")
def draft_reply(ticket_id: str, user=Depends(staff_only)):
    repo = get_repo()
    t = _load(ticket_id, user)
    audit.record(repo, user, "ai_reply_drafted", "ticket", ticket_id)
    return drafts.draft_reply(repo, t, user)


@router.post("/{ticket_id}/article-draft")
def article_draft(ticket_id: str, user=Depends(staff_only)):
    repo = get_repo()
    t = _load(ticket_id, user)
    if t["status"] not in drafts.SOLVED:
        raise HTTPException(409, "Only a solved ticket can be turned into an article. Mark it Resolved first.")
    tracking.log(repo, ticket_id, "article_drafted", tracking.actor_label(user), {})
    return drafts.draft_article(repo, t)
