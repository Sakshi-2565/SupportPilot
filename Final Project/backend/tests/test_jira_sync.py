import pytest

from app import tracking
from app.integrations.errors import IntegrationError
from app.integrations.jira import JiraClient, _doc
from app.integrations.jira_sync import compare, reconcile
from .test_integrations import ticket


def test_round_trip(repo, services, make_user, monkeypatch):
    admin = make_user("admin")
    engineer = make_user("support_engineer", email="it@gmail.com")
    client = JiraClient(repo)
    tid = ticket(repo)["ticket"]["ticket_id"]
    jira = services.jira
    issue = jira.issues["SUP-1"]
    issue["status"] = "In Progress"
    assert compare(client)[0]["remote"] == "In Progress"
    before = len(jira.comments)
    reconcile(client, tid, "pull-status", admin)
    assert repo.get("tickets", tid)["status"] == "In Progress"
    assert len(jira.comments) == before
    person = dict(accountId="abc", emailAddress=engineer["email"], displayName="IT")
    monkeypatch.setattr(jira, "people", [person], raising=False)
    tracking.assign(repo, tid, engineer, admin)
    assert issue["fields"]["assignee"] == person
    tracking.assign(repo, tid, None, admin)
    assert issue["fields"]["assignee"] is None
    issue["fields"]["assignee"] = person
    reconcile(client, tid, "pull-owner", admin)
    assert repo.get("tickets", tid)["assigned_to"] == engineer["user_id"]
    with pytest.raises(IntegrationError, match="assignable"):
        client.set_assignee(tid, admin)
    tracking.add_comment(repo, tid, admin, "Private", internal=True)
    tracking.add_comment(repo, tid, admin, "Public")
    assert "Private" not in str(jira.comments)
    assert "Public" in str(jira.comments)
    assert "Sent 0" in reconcile(client, tid, "push-replies", admin)
    jira.comments.pop()
    assert "Sent 1" in reconcile(client, tid, "push-replies", admin)
    jira.comments.append(("SUP-1", _doc("From Jira")))
    assert "Imported 1" in reconcile(client, tid, "pull-notes", admin)
    assert "Imported 0" in reconcile(client, tid, "pull-notes", admin)
    assert repo.list("ticket_comments", {"via": "jira"})[0]["is_internal"]


def test_missing_link_and_duplicates(repo, services):
    client = JiraClient(repo)
    ticket(repo)
    repo._conn.execute("DELETE FROM jira_tickets")
    services.jira.issues["SUP-2"] = services.jira.issues["SUP-1"]
    assert client.sync_missing()["failed"] == 1
    assert not repo.count("jira_tickets")
    del services.jira.issues["SUP-2"]
    assert client.sync_missing()["relinked"] == 1
    assert len(services.jira.issues) == 1


def test_recover_transition(repo, services):
    services.jira.custom_workflow = {"To Do": ["In Progress"]}
    ticket(repo)
    services.jira.custom_workflow = None
    assert JiraClient(repo).sync_missing()["updated"] == 1
    assert services.jira.issues["SUP-1"]["status"] == "Done"
