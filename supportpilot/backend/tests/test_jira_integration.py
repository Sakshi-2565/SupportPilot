"""Jira integration tests."""
import pytest

from app.config import settings
from app.db.repo import SQLiteRepository, set_repo, new_id, now_iso
from app.integrations.jira import JiraClient, PRIORITY_MAP, PRIORITY_REVERSE


@pytest.fixture(autouse=True)
def mock_jira_mode(monkeypatch, services):
    monkeypatch.setattr(settings, "jira_mode", "mock")


@pytest.fixture()
def repo():
    r = SQLiteRepository(":memory:")
    set_repo(r)
    yield r
    set_repo(None)


@pytest.fixture()
def jira(repo):
    return JiraClient(repo)


@pytest.fixture()
def sample_ticket(repo):
    """Insert a test ticket."""
    ticket = {
        "ticket_id": "TKT-TEST-001",
        "user_id": "USR-TEST",
        "subject": "VPN keeps disconnecting",
        "description": "The VPN drops every ten minutes when working from home.",
        "ticket_text": "VPN keeps disconnecting. The VPN drops every ten minutes when working from home.",
        "category": "Network",
        "category_confidence": 0.92,
        "priority": "High",
        "severity": "High",
        "status": "Processing",
        "source": "portal",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    return repo.insert("tickets", ticket)

class TestCreateIssue:
    def test_creates_issue_in_mock_mode(self, jira, sample_ticket):
        issue = jira.create_issue(sample_ticket)
        assert issue["ticket_id"] == "TKT-TEST-001"
        assert issue["jira_issue_key"].startswith("SUP-")
        assert issue["jira_status"] == "To Do"
        assert issue["jira_url"].startswith("https://mock-jira.local/browse/")
        assert issue["mode"] == "mock"
        assert issue["sync_enabled"] is True or issue["sync_enabled"] == 1
        assert issue["last_synced"] is not None

    def test_creates_issue_with_correct_priority(self, jira, sample_ticket):
        issue = jira.create_issue(sample_ticket)
        assert issue["jira_priority"] == "High"

    def test_sequential_issue_keys(self, jira, repo):
        for i in range(3):
            ticket = {"ticket_id": f"TKT-SEQ-{i}", "subject": f"Issue {i}", "description": f"Desc {i}",
                      "category": "Software", "priority": "Medium", "severity": "Medium",
                      "status": "Processing", "created_at": now_iso(), "updated_at": now_iso()}
            repo.insert("tickets", ticket)
            jira.create_issue(ticket)
        issues = repo.list("jira_tickets", order_by="last_updated")
        keys = [i["jira_issue_key"] for i in issues]
        assert len(set(keys)) == 3  # all unique

class TestUpdateStatus:
    def test_updates_status(self, jira, sample_ticket):
        jira.create_issue(sample_ticket)
        result = jira.update_status("TKT-TEST-001", "In Progress", "Starting work")
        assert result["jira_status"] == "In Progress"

    def test_outbound_transition_preserves_escalated_ticket_status(self, jira, sample_ticket, repo):
        issue = jira.create_issue(sample_ticket)
        repo.update("tickets", sample_ticket["ticket_id"], {"status": "Escalated"})

        jira.update_status(sample_ticket["ticket_id"], "In Progress")

        assert repo.get("jira_tickets", issue["jira_id"])["jira_status"] == "In Progress"
        assert repo.get("tickets", sample_ticket["ticket_id"])["status"] == "Escalated"

    def test_updates_to_done(self, jira, sample_ticket):
        jira.create_issue(sample_ticket)
        result = jira.update_status("TKT-TEST-001", "Done", "Auto-resolved")
        assert result["jira_status"] == "Done"

    def test_returns_none_for_unknown_ticket(self, jira):
        assert jira.update_status("TKT-NOPE-999", "Done") is None

class TestUpdatePriority:
    def test_updates_priority(self, jira, sample_ticket):
        jira.create_issue(sample_ticket)
        result = jira.update_priority("TKT-TEST-001", "Critical")
        assert result["jira_priority"] == "Highest"

    def test_returns_none_for_unknown_ticket(self, jira):
        assert jira.update_priority("TKT-NOPE-999", "High") is None

class TestAssignIssue:
    def test_assigns_issue(self, jira, sample_ticket):
        jira.create_issue(sample_ticket)
        result = jira.assign_issue("TKT-TEST-001", "acct-123", "John Doe")
        assert result["jira_assignee"] == "John Doe"

    def test_unassign_with_none(self, jira, sample_ticket):
        jira.create_issue(sample_ticket)
        jira.assign_issue("TKT-TEST-001", "acct-123", "John")
        result = jira.assign_issue("TKT-TEST-001", None, "Unassigned")
        assert result["jira_assignee"] == "Unassigned"

    def test_returns_none_for_unknown_ticket(self, jira):
        assert jira.assign_issue("TKT-NOPE-999", "acct-123") is None

class TestAddComment:
    def test_adds_comment(self, jira, sample_ticket):
        jira.create_issue(sample_ticket)
        result = jira.add_comment("TKT-TEST-001", "Investigating the VPN issue")
        assert result is not None

    def test_returns_none_for_unknown_ticket(self, jira):
        assert jira.add_comment("TKT-NOPE-999", "Hello") is None

class TestQueryHelpers:
    def test_get_by_ticket(self, jira, sample_ticket):
        jira.create_issue(sample_ticket)
        result = jira.get_by_ticket("TKT-TEST-001")
        assert result["ticket_id"] == "TKT-TEST-001"

    def test_get_by_ticket_missing(self, jira):
        assert jira.get_by_ticket("TKT-NOPE") is None

    def test_list_issues(self, jira, sample_ticket, repo):
        for i in range(5):
            t = {**sample_ticket, "ticket_id": f"TKT-LIST-{i}"}
            repo.insert("tickets", t)
            jira.create_issue(t)
        issues = jira.list_issues(limit=3)
        assert len(issues) == 3

    def test_sync_summary(self, jira, sample_ticket):
        jira.create_issue(sample_ticket)
        summary = jira.get_sync_summary()
        assert summary["mode"] == "mock"
        assert summary["project_key"] == "SUP"
        assert summary["total_issues"] == 1

class TestSync:
    def test_sync_issue_updates_timestamp(self, jira, sample_ticket):
        issue = jira.create_issue(sample_ticket)
        old_synced = issue["last_synced"]
        import time; time.sleep(0.01)
        updated = jira.sync_issue(issue["jira_id"])
        assert updated["last_synced"] >= old_synced

    def test_sync_all(self, jira, sample_ticket, repo):
        for i in range(3):
            t = {**sample_ticket, "ticket_id": f"TKT-SYNC-{i}"}
            repo.insert("tickets", t)
            jira.create_issue(t)
        results = jira.sync_all()
        assert len(results) == 3

    def test_sync_respects_disabled(self, jira, sample_ticket, repo):
        issue = jira.create_issue(sample_ticket)
        repo.update("jira_tickets", issue["jira_id"], {"sync_enabled": 0})
        results = jira.sync_all()
        assert len(results) == 0

class TestWebhook:
    def test_webhook_updates_status(self, jira, sample_ticket, repo):
        issue = jira.create_issue(sample_ticket)
        payload = {
            "webhookEvent": "jira:issue_updated",
            "issue": {
                "key": issue["jira_issue_key"],
                "fields": {
                    "status": {"name": "Done", "statusCategory": {"key": "done"}},
                    "priority": {"name": "High"},
                    "assignee": {"displayName": "Jane Smith", "accountId": "acct-456"},
                },
            },
        }
        result = jira.handle_webhook(payload)
        assert result["synced"] is True
        assert result["ticket_id"] == "TKT-TEST-001"
        updated = repo.get("jira_tickets", issue["jira_id"])
        assert updated["jira_status"] == "Done"
        assert updated["jira_assignee"] == "Jane Smith"

    def test_webhook_reflects_status_to_ticket(self, jira, sample_ticket, repo):
        issue = jira.create_issue(sample_ticket)
        payload = {
            "webhookEvent": "jira:issue_updated",
            "issue": {
                "key": issue["jira_issue_key"],
                "fields": {
                    "status": {"name": "Done"},
                    "priority": {"name": "High"},
                    "assignee": None,
                },
            },
        }
        jira.handle_webhook(payload)
        ticket = repo.get("tickets", "TKT-TEST-001")
        assert ticket["status"] == "Resolved"

    def test_webhook_reflects_priority_to_ticket(self, jira, sample_ticket, repo):
        issue = jira.create_issue(sample_ticket)
        payload = {
            "webhookEvent": "jira:issue_updated",
            "issue": {
                "key": issue["jira_issue_key"],
                "fields": {
                    "status": {"name": "In Progress"},
                    "priority": {"name": "Highest"},
                    "assignee": None,
                },
            },
        }
        jira.handle_webhook(payload)
        ticket = repo.get("tickets", "TKT-TEST-001")
        assert ticket["priority"] == "Critical"

    def test_webhook_missing_issue_key(self, jira):
        result = jira.handle_webhook({"webhookEvent": "jira:issue_updated", "issue": {}})
        assert result["synced"] is False

    def test_webhook_untracked_issue(self, jira):
        result = jira.handle_webhook({
            "webhookEvent": "jira:issue_updated",
            "issue": {"key": "NOPE-999", "fields": {"status": {"name": "Done"}, "priority": {"name": "High"}, "assignee": None}},
        })
        assert result["synced"] is False

class TestPriorityMaps:
    def test_forward_map_covers_all(self):
        for sp in ("Critical", "High", "Medium", "Low"):
            assert sp in PRIORITY_MAP

    def test_reverse_map_roundtrip(self):
        for sp, jira in PRIORITY_MAP.items():
            assert PRIORITY_REVERSE[jira] == sp

class TestJiraRouter:
    """Test Jira routes."""

    @pytest.fixture(autouse=True)
    def _setup(self, repo):
        repo.insert("users", {"user_id": "USR-ENG", "name": "Support Eng", "email": "eng@test.com",
                               "role": "support_engineer", "created_at": now_iso()})
        repo.insert("tickets", {
            "ticket_id": "TKT-RTR-001", "user_id": "USR-ENG", "subject": "Printer offline",
            "description": "Floor 3 printer shows offline.", "ticket_text": "Printer offline. Floor 3.",
            "category": "Hardware", "priority": "Medium", "severity": "Medium",
            "status": "Open", "created_at": now_iso(), "updated_at": now_iso(),
        })
        jira = JiraClient(repo)
        jira.create_issue({"ticket_id": "TKT-RTR-001", "subject": "Printer offline",
                           "description": "Floor 3 printer shows offline.", "category": "Hardware",
                           "priority": "Medium", "severity": "Medium"})
        self.user = {"user_id": "USR-ENG", "name": "Support Eng", "email": "eng@test.com", "role": "support_engineer"}

    def test_summary_endpoint(self, repo):
        from app.routers.jira import jira_summary
        result = jira_summary(user=self.user)
        assert result["mode"] == "mock"
        assert result["total_issues"] == 1

    def test_list_issues_endpoint(self, repo):
        from app.routers.jira import list_jira_issues
        result = list_jira_issues(limit=50, user=self.user)
        assert result["total"] == 1
        assert result["items"][0]["ticket_subject"] == "Printer offline"

    def test_get_issue_endpoint(self, repo):
        from app.routers.jira import get_jira_issue
        result = get_jira_issue("TKT-RTR-001", user=self.user)
        assert result["local"]["ticket_id"] == "TKT-RTR-001"

    def test_get_issue_not_found(self, repo):
        from app.routers.jira import get_jira_issue
        with pytest.raises(Exception) as exc:
            get_jira_issue("TKT-NOPE", user=self.user)
        assert getattr(exc.value, "status_code", None) == 404

    def test_sync_endpoint(self, repo):
        from app.routers.jira import sync_jira_issue
        result = sync_jira_issue("TKT-RTR-001", user=self.user)
        assert result["last_synced"] is not None

    def test_sync_all_endpoint(self, repo):
        from app.routers.jira import sync_all_issues
        result = sync_all_issues(user=self.user)
        assert result["synced"] == 1

    def test_assign_endpoint(self, repo):
        from app.routers.jira import assign_jira_issue, JiraAssignRequest
        body = JiraAssignRequest(ticket_id="TKT-RTR-001", assignee_display="Alice")
        result = assign_jira_issue(body, user=self.user)
        assert result["jira_assignee"] == "Alice"

    def test_comment_endpoint(self, repo):
        from app.routers.jira import add_jira_comment, JiraCommentRequest
        body = JiraCommentRequest(ticket_id="TKT-RTR-001", comment="Checking the printer now")
        result = add_jira_comment(body, user=self.user)
        assert result is not None

    def test_priority_endpoint(self, repo):
        from app.routers.jira import update_jira_priority, JiraPriorityRequest
        body = JiraPriorityRequest(ticket_id="TKT-RTR-001", priority="High")
        result = update_jira_priority(body, user=self.user)
        assert result["jira_priority"] == "High"

    def test_status_endpoint(self, repo):
        from app.routers.jira import update_jira_status, JiraStatusRequest
        body = JiraStatusRequest(ticket_id="TKT-RTR-001", status="In Progress")
        result = update_jira_status(body, user=self.user)
        assert result["jira_status"] == "In Progress"

    def test_webhook_endpoint(self, repo):
        from app.routers.jira import jira_webhook
        issue = repo.list("jira_tickets", limit=1)[0]
        payload = {
            "webhookEvent": "jira:issue_updated",
            "issue": {
                "key": issue["jira_issue_key"],
                "fields": {"status": {"name": "Done"}, "priority": {"name": "Medium"}, "assignee": None},
            },
        }
        result = jira_webhook(payload)
        assert result["synced"] is True

class TestPipelineIntegration:
    """Test Jira issue creation from the ticket pipeline."""

    @pytest.fixture(autouse=True)
    def _offline_llm(self):
        import os
        os.environ["LLM_PROVIDER"] = "offline"

    @pytest.fixture(autouse=True)
    def _fast_hash(self, monkeypatch):
        from app import auth
        monkeypatch.setattr(auth, "PBKDF2_ITERS", 1000)
        auth._FAILS.clear()

    def test_ticket_creates_jira_issue(self, repo):
        from app.routers import auth as auth_router
        from app.routers import tickets
        from app.schemas import SignupRequest, TicketCreate

        res = auth_router.signup(SignupRequest(name="Jira Test User", email="jiratest@acme.com",
                                               password="Passw0rd!x", role="employee"))
        user = {k: v for k, v in repo.get("users", res["user"]["user_id"]).items() if k != "password_hash"}

        detail = tickets.create_ticket(
            TicketCreate(subject="Printer on floor 3 is offline",
                        description="The network printer on the third floor shows as offline in the print queue."),
            user=user,
        )
        tid = detail["ticket"]["ticket_id"]

        jira_rows = repo.list("jira_tickets", where={"ticket_id": tid})
        assert len(jira_rows) == 1
        jira = jira_rows[0]
        assert jira["jira_issue_key"].startswith("SUP-")
        assert jira["mode"] == "mock"
        assert jira["jira_priority"] is not None
        assert jira["sync_enabled"] is True or jira["sync_enabled"] == 1

        assert detail["jira"] is not None
        assert detail["jira"]["jira_issue_key"] == jira["jira_issue_key"]
