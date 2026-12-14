"""Admin-initiated reconciliation. Never infer ownership from a display name."""
from collections import Counter
from threading import Lock

from .. import tracking
from ..db.repo import now_iso
from .errors import IntegrationError
from .jira import JIRA_STATUS, account_map, plain, reply_text

_comment_lock = Lock()


def compare(client):
    issues = client.project_issues()
    refs = Counter(item["ref"] for item in issues.values())
    rows = []
    linked = set()
    for ticket, link in client.tickets():
        tid = ticket["ticket_id"]
        key = link["jira_issue_key"] if link else None
        linked.add(key)
        remote = issues.get(key, {})
        warning = ""
        if refs[tid] > 1:
            warning = "Duplicate references"
        elif not key:
            warning = "Link recoverable" if refs[tid] else "Missing link"
        elif not remote or remote["ref"] != tid:
            warning = "Check label, permissions and ticket reference"
        elif ticket["status"] not in JIRA_STATUS:
            warning = "Ticket processing"
        rows.append(dict(ticket=tid, key=key, local=ticket["status"], target=JIRA_STATUS.get(ticket["status"]),
                         owner=ticket.get("assigned_name"), remote=remote.get("status"),
                         assignee=(remote.get("assignee") or {}).get("displayName"), warning=warning))
    for key, item in issues.items():
        if key not in linked:
            rows.append(dict(key=key, ticket=item["ref"], remote=item["status"],
                             warning="Duplicate reference" if refs[item["ref"]] > 1 and item["ref"] else "No active link"))
    return rows


def local_assignee(repo, person):
    if person is None:
        return None
    mapping = account_map()
    matches = []
    for user in tracking.staff_users(repo):
        email = user["email"].strip().casefold()
        if email in mapping:
            matched = mapping[email] == person.get("accountId")
        else:
            matched = email and email == (person.get("emailAddress") or "").casefold()
        if matched:
            matches.append(user)
    if len(matches) != 1:
        raise IntegrationError("No unique SupportPilot staff match. Check JIRA_ACCOUNT_MAP.")
    return matches[0]


def reconcile(client, tid, action, actor):
    repo = client.repo
    ticket = repo.get("tickets", tid)
    links = repo.list("jira_tickets", {"ticket_id": tid}, limit=2)
    if not ticket or ticket.get("source") == "demo" or len(links) != 1:
        raise IntegrationError("Expected one linked ticket.")
    link = links[0]
    key = link["jira_issue_key"]
    issues = client.project_issues()
    if [k for k, item in issues.items() if item["ref"] == tid] != [key]:
        raise IntegrationError("Check for duplicate, missing or incorrect Jira references.")
    fields = client._call("GET", f"/rest/api/3/issue/{key}", params={"fields": "status,assignee"}).json()["fields"]
    status = fields["status"]["name"]
    target = JIRA_STATUS.get(ticket["status"])
    if not target:
        raise IntegrationError("Wait for ticket processing to finish.")
    if action == "pull-status":
        new = {"Done": "Resolved", "In Progress": "In Progress", "To Do": "Open"}.get(status)
        if not new:
            raise IntegrationError("Unmapped Jira workflow status.")
        if status != target:
            tracking.set_status(repo, tid, new, actor, mirror=False)
        repo.update("jira_tickets", link["jira_id"], {"jira_status": status, "last_updated": now_iso()})
    elif action == "push-status":
        client.update_status(tid, target)
    elif action == "pull-owner":
        if "assignee" not in fields:
            raise IntegrationError("Cannot read the Jira assignee.")
        tracking.assign(repo, tid, local_assignee(repo, fields["assignee"]), actor, mirror=False)
    elif action == "push-owner":
        owner = repo.get("users", ticket["assigned_to"]) if ticket.get("assigned_to") else None
        if ticket.get("assigned_to") and not owner:
            raise IntegrationError("Choose an existing staff member first.")
        client.set_assignee(tid, owner)
    elif action in ("pull-notes", "push-replies"):
        with _comment_lock:
            return sync_comments(client, tid, key, action)
    else:
        raise IntegrationError("Unknown Jira action.")
    return f"{key} updated in " + ("Jira." if action.startswith("push") else "SupportPilot.")


def sync_comments(client, tid, key, action):
    repo = client.repo
    remote = [(c, plain(c["body"]).strip()) for c in client.comments(key)]
    count = 0
    if action == "pull-notes":
        for comment, text in remote:
            if not text or comment.get("visibility") or text.endswith("[SupportPilot]") or text.startswith((
                "Resolved automatically by SupportPilot.", "Escalated to ", "Internal note by ",
                "Reply to requester by ", "Reply from requester ", "Reopened by ", "Requester confirmed the fix",
                "Closed automatically:", "Requester replied")):
                continue
            cid = f"JIRA-{key}-{comment['id']}"
            if repo.get("ticket_comments", cid):
                continue
            repo.insert("ticket_comments", dict(comment_id=cid, ticket_id=tid, author_id=None,
                        author_name="Jira / " + (comment.get("author") or {}).get("displayName", "User"),
                        author_role="support_engineer", body=text[:5000], is_internal=True, via="jira",
                        created_at=comment.get("created") or now_iso()))
            count += 1
        return f"Imported {count} staff-only notes."
    texts = {text for _, text in remote}
    for c in repo.list("ticket_comments", {"ticket_id": tid}, "created_at", desc=False):
        if c["is_internal"] or c.get("via") == "jira":
            continue
        text = reply_text(c)
        legacy, marker = text.rsplit("\n", 1)
        if any(t.endswith(marker + "\n[SupportPilot]") for t in texts) or legacy in texts:
            continue
        client.add_comment(tid, text)
        count += 1
    return f"Sent {count} public replies."
