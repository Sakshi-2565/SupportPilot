from __future__ import annotations

import smtplib
import ssl
import requests
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from typing import Any, Optional

from .config import settings

from .errors import IntegrationError
from .apps_script import call_script
from .email_layout import render_email


def _brevo(path: str, payload: Optional[dict] = None) -> dict:
    """Keep credentials and message contents out of errors and notification logs."""
    try:
        response = requests.request(
            "POST" if payload is not None else "GET", "https://api.brevo.com/v3/" + path,
            headers={"api-key": settings.brevo_api_key, "accept": "application/json"},
            json=payload, timeout=(4, 15), allow_redirects=False,
        )
    except requests.RequestException:
        raise IntegrationError("Could not confirm the Brevo request. Check Brevo logs before retrying.") from None
    if not 200 <= response.status_code < 300:
        hint = {401: "Check BREVO_API_KEY.", 403: "Check API permissions and authorized IPs.",
                400: "Check the sender and recipient addresses.", 429: "Rate limited. Retry later."}
        raise IntegrationError(f"Brevo HTTP {response.status_code}. " + hint.get(response.status_code, "Check Brevo logs."))
    try:
        result = response.json()
    except ValueError:
        raise IntegrationError("Invalid Brevo response. Check Brevo logs.") from None
    if not isinstance(result, dict):
        raise IntegrationError("Unexpected Brevo response.")
    return result


def deliver(recipient: str, subject: str, body: str, ticket_id: Optional[str] = None) -> None:
    if settings.email_provider == "apps_script":
        reply = settings.imap_user if ticket_id and settings.imap_configured and "@" in settings.imap_user else ""
        call_script("send", to=recipient, subject=subject, text=body,
                    html=render_email(subject, body, ticket_id), replyTo=reply)
        return
    if settings.email_provider == "brevo":
        payload = {
            "sender": {"name": "SupportPilot", "email": settings.sender_address},
            "to": [{"email": recipient}], "subject": subject,
            "textContent": body, "htmlContent": render_email(subject, body, ticket_id),
            "headers": {"Auto-Submitted": "auto-generated", "X-Auto-Response-Suppress": "All"},
        }
        if ticket_id and settings.imap_configured and "@" in settings.imap_user:
            payload["replyTo"] = {"email": settings.imap_user}
        if not _brevo("smtp/email", payload).get("messageId"):
            raise IntegrationError("Brevo did not confirm acceptance. Check Brevo logs before retrying.")
        return
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = settings.sender_address, recipient, subject
    msg["Date"], msg["Message-ID"] = formatdate(localtime=False), make_msgid(domain=(settings.sender_address.split("@")[-1] or None))
    msg["Auto-Submitted"] = "auto-generated"  # so other auto-responders (and our own inbox) never answer it
    msg["X-Auto-Response-Suppress"] = "All"
    msg.set_content(body)
    msg.add_alternative(render_email(subject, body, ticket_id), subtype="html")
    security = settings.smtp_security or ("ssl" if settings.smtp_port == 465 else "starttls")
    try:
        if security == "ssl":
            smtp = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=20, context=ssl.create_default_context())
        else:
            smtp = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20)
        with smtp as s:
            if security == "starttls":
                s.starttls(context=ssl.create_default_context())
            if settings.smtp_user:
                s.login(settings.smtp_user, settings.smtp_password)
            s.send_message(msg)
    except smtplib.SMTPAuthenticationError as exc:
        raise IntegrationError("SMTP login was refused. Check SMTP_USER and SMTP_PASSWORD (Gmail needs an app password).") from exc
    except (smtplib.SMTPException, OSError) as exc:
        raise IntegrationError(f"{type(exc).__name__}: {exc}"[:200]) from exc


