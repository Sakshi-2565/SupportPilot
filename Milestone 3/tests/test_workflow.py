import json
from pathlib import Path
import pytest
from person_3_jira.client import Jira
from person_4_email.config import settings
from workflow import Workflow
from .fakes import FakeJira, FakeSMTP, JIRA_USER, JIRA_TOKEN


TICKET = json.loads((Path(__file__).parents[1] / "example.json").read_text())
ID = TICKET["ticket_id"]
TO = "requester@example.com"


class Search:
    def search(self, query, k):
        assert k == 3
        return [dict(title="Account Locked Out", category="Access", score=.82, source="faq",
                     document_id="DOC011", chunk_ids=["DOC011_CHUNK001"],
                     text="1. Wait 15 minutes.\n2. Use the self-service portal.")]


@pytest.fixture(scope="module")
def servers():
    jira, smtp = FakeJira(), FakeSMTP()
    yield jira, smtp
    for server in (jira.server, smtp.server):
        server.shutdown()
        server.server_close()


@pytest.fixture
def setup(servers, tmp_path, monkeypatch):
    jira, smtp = servers
    jira.reset()
    smtp.reset()
    jira.people = [{"accountId":"user-1"}, {"accountId":"user-2"}]
    for key,value in dict(smtp_host="127.0.0.1", smtp_port=smtp.port, smtp_user="", smtp_security="none",
                          email_provider="smtp", sender_address="desk@example.com", app_url="", imap_configured=False).items():
        monkeypatch.setattr(settings, key, value)
    flow = Workflow(tmp_path / "history.sqlite3", Search(), jira=Jira(jira.url,JIRA_USER,JIRA_TOKEN,"SUP"), mail=True)
    return flow, jira, smtp


def test_lifecycle(setup):
    flow, jira, smtp = setup
    ticket = flow.submit(dict(TICKET, assignee="user-1"), TO)
    assert [r["agent"] for r in ticket["runs"]] == ["DiagnosisAgent", "KnowledgeRetrievalAgent",
                                                    "ResolutionAgent", "EscalationAgent"]
    assert ticket["status"] == "AI Resolved"
    assert ticket["remote"]["status"] == "Done"
    assert ticket["remote"]["assignee"] == "user-1"
    assert len(smtp.messages) == 2
    assert "Ticket received" in smtp.messages[0]["Subject"]
    assert "DOC011" in smtp.messages[1].get_body(preferencelist=("plain",)).get_content()
    assert "Wait 15 minutes" in smtp.messages[1].get_body(preferencelist=("html",)).get_content()
    assert flow.submit(TICKET, TO) == ticket
    assert len(jira.issues) == 1 and len(smtp.messages) == 2
    saved = flow.update(ID, {"status":"In Progress", "priority":"Critical", "assignee":"user-2"})
    assert saved["remote"]["priority"] == "Highest"
    assert saved["remote"]["status"] == "In Progress"
    assert saved["remote"]["assignee"] == "user-2"
    assert len(smtp.messages) == 3
    issue = jira.issues["SUP-1"]
    issue["status"] = "Done"
    issue["fields"].update(priority={"name":"Low"},assignee=None)
    compared = flow.sync(ID, "compare")
    assert compared["status"] == "In Progress" and compared["remote"]["status"] == "Done"
    flow.sync(ID,"pull",["priority"])
    assert flow.get(ID)["status"] == "In Progress"
    pulled = flow.sync(ID,"pull")
    assert (pulled["status"],pulled["priority"],pulled["assignee"]) == ("Resolved","Low",None)
    assert Workflow(flow.db).get(ID) == pulled
    flow.sync(ID,"pull")
    assert len(smtp.messages) == 4
    assert flow.history(ID)[-1]["details"]["imported"] == {}


@pytest.mark.parametrize("changes", [{"category":"Security"}, {"severity":"Critical"},
                                    {"description":"Please grant access to a shared folder"}])
def test_restricted(setup, changes):
    flow,jira,smtp = setup
    ticket = flow.submit({**TICKET, **changes}, TO)
    assert ticket["status"] == "Escalated"
    assert ticket["resolution"]["steps"] == []
    assert ticket["runs"][2]["status"] == "skipped"
    assert jira.issues["SUP-1"]["status"] == "In Progress"
    assert "Escalated" in smtp.messages[-1].get_body(preferencelist=("plain",)).get_content()


def test_outages(setup):
    flow,jira,smtp = setup
    jira.fail_create = 500
    smtp.refuse = True
    t = flow.submit(TICKET, TO)
    assert t["jira_error"] and t["status"] == "AI Resolved"
    assert flow.history(ID)[-1]["details"]["state"] == "failed"
    jira.fail_create = None
    assert flow.sync(ID,"link")["remote"]["status"] == "Done"
    assert not smtp.messages


def test_recover_link(setup):
    flow,jira,smtp = setup
    flow.jira.ensure_issue(TICKET)
    jira.issues["SUP-1"]["fields"]["labels"] = ["supportpilot"]
    ticket = flow.submit(TICKET, TO)
    assert len(jira.issues)==1 and ticket["remote"]["status"] == "To Do"
    assert flow.sync(ID,"push",["status"])["remote"]["status"] == "Done"


def test_duplicate_issues_require_review(setup):
    flow,jira,smtp = setup
    flow.jira.ensure_issue(TICKET)
    jira.issues["SUP-2"] = jira.issues["SUP-1"]
    assert "Multiple" in flow.submit(TICKET, TO)["jira_error"]
    assert len(jira.issues) == 2


def test_bad_transition(setup):
    flow,jira,smtp = setup
    jira.custom_workflow = {"To Do":["In Progress"]}
    assert "No transition" in flow.submit(TICKET,TO)["jira_error"]
    assert len(jira.issues)==1


def test_agent_failure(setup):
    flow, jira, smtp = setup
    flow.agents.agents[1].search = object()
    ticket = flow.submit(TICKET, TO)
    assert ticket["runs"][1]["status"] == "failed" and ticket["status"] == "Escalated"


def test_untrusted_output(setup):
    flow, jira, smtp = setup
    class Bad:
        def generate(self, *args):
            return '{"document_id":"DOC011","steps":["Made up advice"]}'
    flow.agents.agents[2].provider = Bad()
    assert flow.submit(TICKET, TO)["status"] == "Escalated"
    assert "Made up advice" not in str(smtp.messages[-1])


def test_invalid(setup):
    flow,jira,smtp = setup
    with pytest.raises(ValueError):
        flow.submit(TICKET,"invalid")
    assert not jira.issues and not smtp.messages


def test_real_knowledge(setup, tmp_path):
    from person_2_resolution.rag.search import Search as Real
    flow,jira,smtp = setup
    flow.agents.agents[1].search = Real(tmp_path/"index")
    t = flow.submit(TICKET,TO)
    assert t["resolution"]["source"]["document_id"] == "DOC011"
    assert t["remote"]["status"] == "Done"
    assert "DOC011" in str(smtp.messages[-1].get_body(preferencelist=("plain",)).get_content())


def test_preview(tmp_path):
    flow = Workflow(tmp_path / "data.db", Search())
    t = flow.submit(dict(TICKET, affected_users=240, subject="Network error 502"), TO)
    assert t["diagnosis"]["scope"] == "company-wide"
    assert t["diagnosis"]["error_codes"] == ["error 502"]
    assert "jira_key" not in t
    assert flow.history(ID)[-1]["details"]["state"] == "preview"
