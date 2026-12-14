import base64
import hmac
import json
from unittest.mock import Mock

import pytest
import requests

from app.config import settings
from app.integrations.notifier import Notifier


@pytest.fixture
def relay(monkeypatch):
    monkeypatch.setattr(settings, "email_provider", "apps_script")
    monkeypatch.setattr(settings, "apps_script_url", "https://script.google.com/macros/s/example/exec")
    monkeypatch.setattr(settings, "apps_script_secret", "private-test-only" * 3)
    post, get = Mock(), Mock()
    monkeypatch.setattr(requests, "post", post)
    monkeypatch.setattr(requests, "get", get)
    post.return_value.status_code = 302
    post.return_value.headers = {"Location": "https://script.googleusercontent.com/macros/echo?example"}
    get.return_value.status_code = 200
    return post, get


def test_signed_solution(repo, relay, services):
    post, get = relay
    get.return_value.json.return_value = {"ok": True, "sent": True}
    row = Notifier(repo).resolved({"ticket_id": "TKT-123", "subject": "Wi-Fi"}, "person@example.com",
                                  ["Reconnect", "Check the network"], ["Network guide"])
    assert row["status"] == "sent" and not services.smtp.messages
    envelope = post.call_args.kwargs["json"]
    payload = envelope["payload"]
    assert settings.apps_script_secret not in str(envelope)
    assert base64.b64decode(envelope["signature"]) == hmac.digest(settings.apps_script_secret.encode(), payload.encode(), "sha256")
    mail = json.loads(payload)
    assert mail["action"] == "send" and "2. Check the network" in mail["text"]
    assert "Reconnect" in mail["html"] and mail["to"] == "person@example.com"


def test_check_and_quota(repo, relay):
    post, get = relay
    client = Notifier(repo)
    get.return_value.json.return_value = {"ok": True, "remaining": 91}
    assert "91" in client.check()["message"]
    assert json.loads(post.call_args.kwargs["json"]["payload"])["action"] == "check"
    get.return_value.json.return_value = {"error": "quota"}
    assert client.send(None, "person@example.com", "Hello", "Body")["status"].startswith("failed")
    post.return_value.headers = {"Location": "https://accounts.google.com/"}
    assert client.check()["ok"] is False
    assert get.call_count == 2


def test_no_smtp_fallback_when_incomplete(repo, relay, monkeypatch, services):
    monkeypatch.setattr(settings, "apps_script_secret", "")
    assert not settings.email_configured
    assert Notifier(repo).send(None, "person@example.com", "Subject", "Body") is None
    assert not services.smtp.messages and not relay[0].called
