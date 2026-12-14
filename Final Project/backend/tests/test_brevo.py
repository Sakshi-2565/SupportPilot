from unittest.mock import Mock

import pytest
import requests

from app.config import settings
from app.integrations.notifier import Notifier


@pytest.fixture
def brevo(monkeypatch):
    monkeypatch.setattr(settings, "email_provider", "brevo")
    monkeypatch.setattr(settings, "brevo_api_key", "mock-secret")
    monkeypatch.setattr(settings, "smtp_host", "")
    request = Mock()
    request.return_value.status_code = 201
    request.return_value.json.return_value = {"messageId": "test-id"}
    monkeypatch.setattr(requests, "request", request)
    return request


def test_solution(repo, brevo, services):
    row = Notifier(repo).resolved({"ticket_id": "TKT-TEST", "subject": "Printer offline"},
                                  "employee@example.org", ["Check power", "Reconnect"], ["Printer guide"])
    assert row["status"] == "sent" and not services.smtp.messages
    assert brevo.call_args.args == ("POST", "https://api.brevo.com/v3/smtp/email")
    assert brevo.call_args.kwargs["headers"]["api-key"] == "mock-secret"
    data = brevo.call_args.kwargs["json"]
    assert data["sender"]["email"] == settings.email_from
    assert "2. Reconnect" in data["textContent"] and "Reconnect" in data["htmlContent"]
    assert "mock-secret" not in str(row)


def test_sender_check(repo, brevo, monkeypatch):
    monkeypatch.setattr(settings, "require_email_verification", True)
    assert settings.verification_enforced
    brevo.return_value.status_code = 200
    for active in [False, True]:
        brevo.return_value.json.return_value = {"senders": [{"email": settings.email_from, "active": active}]}
        assert Notifier(repo).check()["ok"] is active
        assert brevo.call_args.args == ("GET", "https://api.brevo.com/v3/senders")
    monkeypatch.setattr(settings, "brevo_api_key", "")
    assert not settings.verification_enforced and not Notifier(repo).configured


def test_failure_and_retry(repo, brevo):
    client = Notifier(repo)
    brevo.return_value.status_code = 401
    row = client.send(None, "user@example.org", "Subject", "Body")
    assert row["status"].startswith("failed: Brevo HTTP 401")
    brevo.return_value.status_code = 201
    assert client.retry_failed() == {"sent": 1, "failed": 0}
    brevo.return_value.json.return_value = {}
    assert client.send(None, "user@example.org", "Check", "Text")["status"].startswith("failed")
    brevo.side_effect = requests.Timeout("mock-secret")
    assert "mock-secret" not in str(client.check())
