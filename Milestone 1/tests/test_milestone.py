import re
import sqlite3
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from person_1_data.prepare import OUT, clean
from person_2_classification.classifier import get_classifier
from person_4_api import main


def test_clean():
    df = pd.DataFrame({"subject": [" Foo ", "foo", "", "blank", None], "body": [
        "Bar", "bar", None, "test", "Body only"], "type": ["A", "A", "A", None, "B"]})
    result, stats = clean(df, ["subject", "body"], ["type"])
    assert result.ticket_text.tolist() == ["Foo Bar", "Body only"]
    assert stats["duplicates_removed"] == 1


@pytest.mark.parametrize("target", ["priority", "category"])
def test_split(target):
    rows = pd.read_csv(OUT / (target + ".csv"))
    assert not rows.isna().any().any()
    assert rows.ticket_text.str.casefold().is_unique
    train, test = rows[rows.split == "train"], rows[rows.split == "test"]
    assert set(train[target]) == set(test[target]) and len(test)
    if target == "category":
        assert set(train.scenario_id).isdisjoint(test.scenario_id)


@pytest.mark.parametrize("text,label", [
    ("WiFi network keeps disconnecting from the internet", "Network"),
    ("Excel application crashes opening a spreadsheet", "Software"),
    ("Laptop keyboard is broken and keys do not work", "Hardware"),
    ("Account locked after too many password attempts", "Access"),
    ("Suspicious phishing email in my inbox", "Security")])
def test_classifier(text, label):
    assert get_classifier().ready
    assert get_classifier().predict(text)["category"] == label


@pytest.mark.parametrize("impact,users,tier,level", [
    ("low", 1, "tier_4", "Low"), ("medium", 1, "tier_3", "Medium"),
    ("high", 20, "tier_2", "High"), ("critical", 220, "tier_1", "Critical"),
    ("low", 200, "tier_2", "Critical")])
def test_triage(impact, users, tier, level):
    result = main.triage.evaluate_ticket("Office network issue", impact, users, tier)
    assert result["severity"]["level"] == level
    assert result["priority"]["model_source"] == "ml_model"
    if level == "Critical":
        assert result["priority"]["predicted_priority"] == level


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "DB", tmp_path / "tickets.db")
    return TestClient(main.app)


URL = "/api/v1/tickets"
SAMPLE = {"subject": "Office network outage", "description": "WiFi network keeps disconnecting from the internet",
          "business_impact": "critical", "affected_users": 250, "service_criticality": "tier_1"}


def test_workflow(client, monkeypatch):
    ids = iter(["aaaaaa", "aaaaaa", "bbbbbb"])
    monkeypatch.setattr(main.secrets, "token_hex", lambda _: next(ids))
    for _ in range(2):
        response = client.post(URL, json=SAMPLE)
        assert response.status_code == 201
        body = response.json()
        assert re.fullmatch(r"TKT-\d{8}-[A-F0-9]{6}", body["ticket_id"])
        assert body["category"] == "Network"
        assert body["priority"] == body["severity"] == "Critical"
        assert client.get(URL + "/" + body["ticket_id"]).json() == body
    with sqlite3.connect(main.DB) as db:
        assert db.execute("SELECT COUNT(DISTINCT ticket_id) FROM tickets").fetchone() == (2,)
    assert client.get(URL + "/unknown").status_code == 404


def test_body_alias(client):
    response = client.post(URL, json={"subject": "Account locked", "body": "Too many password attempts."})
    assert response.status_code == 201
    assert response.json()["triage"]["severity"]["inputs"]["affected_users"] >= 1


@pytest.mark.parametrize("bad", [{"subject": "      "}, {"description": "short"},
                                 {"affected_users": 0}, {"service_criticality": "invalid"}])
def test_invalid(client, bad):
    assert client.post(URL, json={**SAMPLE, **bad}).status_code == 422
    assert not main.DB.exists()
