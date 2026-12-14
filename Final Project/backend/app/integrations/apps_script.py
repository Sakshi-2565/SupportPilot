"""Send signed mail requests to the owner's Google Apps Script deployment."""
import base64
import hmac
import json
import secrets
import time
from urllib.parse import urlsplit

import requests

from ..config import settings
from .errors import IntegrationError


def call_script(action: str, **fields) -> dict:
    if settings.email_provider != "apps_script" or not settings.email_configured:
        raise IntegrationError("Set APPS_SCRIPT_URL (/exec), APPS_SCRIPT_SECRET and EMAIL_FROM.")
    payload = json.dumps(dict(fields, action=action, time=int(time.time() * 1000),
                              nonce=secrets.token_hex(16)), ensure_ascii=False)
    digest = hmac.digest(settings.apps_script_secret.encode(), payload.encode(), "sha256")
    envelope = {"payload": payload, "signature": base64.b64encode(digest).decode()}
    try:
        response = requests.post(settings.apps_script_url, json=envelope, timeout=(4, 25), allow_redirects=False)
        # Apps Script ContentService serves the result via a temporary Google URL.
        if response.status_code in (302, 303):
            url = response.headers.get("Location", "")
            parsed = urlsplit(url)
            if parsed.scheme != "https" or parsed.netloc != "script.googleusercontent.com":
                raise IntegrationError("Deploy the Apps Script web app with access set to Anyone.")
            response = requests.get(url, timeout=(4, 15), allow_redirects=False)
        if response.status_code != 200:
            raise IntegrationError(f"Apps Script HTTP {response.status_code}. Check deployment and access.")
        result = response.json()
    except (requests.RequestException, ValueError):
        raise IntegrationError("No valid Apps Script response. Check deployment and executions before retrying.") from None
    if not isinstance(result, dict) or result.get("ok") is not True:
        code = result.get("error") if isinstance(result, dict) else None
        raise IntegrationError({
            "auth": "Check APPS_SCRIPT_SECRET on Render and in Script Properties.",
            "quota": "Google mail recipient quota exhausted.",
            "expired": "Expired mail request. Check the server clock.",
            "duplicate": "Repeated mail request blocked.",
            "invalid": "Check the recipient and reply address.",
        }.get(code, "Apps Script failed. Run setup and check the deployment."))
    if action == "send" and result.get("sent") is not True:
        raise IntegrationError("Apps Script did not confirm sending.")
    return result
