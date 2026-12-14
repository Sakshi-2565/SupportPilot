"""All fixtures use temporary databases. No test responses count toward real CSAT."""
import pytest
from fastapi.testclient import TestClient
from main import make_app
from person_2_workflow.service import Service

URL = "/api/v1/tickets"
DASH = "/api/v1/dashboard"
LOCKED = dict(subject="Account locked", description="My account is locked after too many password attempts.")
RISK = dict(subject="Phishing email received", description="I clicked a link in a fake invoice email, what should I do?")


@pytest.fixture(scope="session")
def service(tmp_path_factory):
    return Service(tmp_path_factory.mktemp("index"), offline=True)


@pytest.fixture
def client(tmp_path, service):
    with TestClient(make_app(tmp_path / "test.db", service)) as c:
        yield c


def submit(c, payload=LOCKED):
    response = c.post(URL,json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_dashboard_empty(client):
    data=client.get(DASH).json()
    assert data["csat"] is None and data["mean_ms"] is None and data["total"]==0


def test_integrated(client):
    item=submit(client)
    assert item["category"]=="Access" and item["status"]=="AI Resolved"
    assert item["priority"] and item["severity"]
    assert item["resolution"]["source"]["document_id"]=="DOC011"
    assert len(item["agent_runs"])==4
    assert client.get(URL+"/"+item["id"]).json()==item
    data=client.get(DASH).json()
    assert data["ai"]==1 and data["mean_ms"]==item["elapsed_ms"]


def test_cache_policy(client):
    before=client.get(DASH).json()["cache"]["hits"]
    first=submit(client)
    second=submit(client)
    assert first["id"]!=second["id"]
    assert client.get(DASH).json()["cache"]["hits"]>before
    forced=submit(client,dict(LOCKED,business_impact="critical",affected_users=250,service_criticality="tier_1"))
    assert forced["severity"]==forced["priority"]=="Critical"
    assert forced["status"]=="Escalated" and not forced["resolution"]["steps"]


@pytest.mark.parametrize("payload",[RISK,dict(subject="Office supplies",description="Need stationery for the team"),
    dict(subject="Access request",description="Grant me access to the shared folder")])
def test_escalate(client,payload):
    item=submit(client,payload)
    assert item["status"]=="Escalated" and item["team"]
    assert item["resolution"]["source"] is None
    assert client.get(DASH).json()["mean_ms"] is None


@pytest.mark.parametrize("patch",[{"subject":"     "},{"description":"short"},{"affected_users":0},{"business_impact":"invalid"}])
def test_validation(client,patch):
    assert client.post(URL,json={**LOCKED,**patch}).status_code==422
    assert client.get(DASH).json()["total"]==0


def test_human_resolution(client):
    path=URL+"/"+submit(client,RISK)["id"]
    vote={"rating":5,"solved":True}
    assert client.post(path+"/feedback",json=vote).status_code==409
    assert client.post(path+"/resolve",json={"solution":"Checked with the security team."}).json()["status"]=="Resolved"
    assert client.post(path+"/feedback",json=vote).json()["status"]=="Closed"
    data=client.get(DASH).json()
    assert data["csat"]==100 and data["ai_rated"]==0


def test_feedback_integrity(client):
    path=URL+"/"+submit(client)["id"]
    for rating in [0,6,True]:
        assert client.post(path+"/feedback",json={"rating":rating,"solved":True}).status_code==422
    vote={"rating":2,"solved":False,"comment":"Still locked"}
    assert client.post(path+"/feedback",json=vote).json()["status"]=="Escalated"
    assert client.post(path+"/feedback",json=vote).status_code==409
    assert client.post(path+"/resolve",json={"solution":"Verified with the user."}).json()["status"]=="Closed"
    path=URL+"/"+submit(client)["id"]
    assert client.post(path+"/feedback",json={"rating":4,"solved":True}).status_code==200
    d=client.get(DASH).json()
    assert (d["ratings"],d["csat"],d["ai_fixed"],d["ai_rated"])==(2,50,1,2)
    assert client.get(URL+"/missing").status_code==404


def test_filter_paging(client):
    for i in range(21):
        submit(client,RISK)
    submit(client)
    assert client.get(DASH+"?status=Escalated").json()["more"]
    assert len(client.get(DASH+"?status=Escalated&offset=20").json()["tickets"])==1
    data=client.get(DASH+"?q=locked").json()
    assert len(data["tickets"])==1 and data["total"]==22
