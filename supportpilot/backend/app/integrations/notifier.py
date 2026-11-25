from __future__ import annotations

import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from typing import Any, Optional

from ..config import settings
from ..db.repo import Repository, new_id, now_iso
from .errors import IntegrationError


def _deliver(recipient: str, subject: str, body: str) -> None:
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = settings.sender_address, recipient, subject
    msg["Date"], msg["Message-ID"] = formatdate(localtime=False), make_msgid(domain=(settings.sender_address.split("@")[-1] or None))
    msg["Auto-Submitted"] = "auto-generated"  # so other auto-responders (and our own inbox) never answer it
    msg["X-Auto-Response-Suppress"] = "All"
    msg.set_content(body)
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


class Notifier:
    def __init__(self, repo: Repository):
        self.repo = repo

    @property
    def configured(self) -> bool:
        return settings.smtp_configured

    def send(self, ticket_id: Optional[str], recipient: str, subject: str, body: str) -> Optional[dict[str, Any]]:
        if not self.configured:
            return None
        try:
            _deliver(recipient, subject, body)
            status = "sent"
        except IntegrationError as exc:
            status = f"failed: {exc}"[:240]
        return self.repo.insert("notifications", {
            "notification_id": new_id("NTF"), "ticket_id": ticket_id, "recipient": recipient,
            "subject": subject, "body": body, "channel": "email", "status": status, "created_at": now_iso()})

    def retry_failed(self, limit: int = 50) -> dict[str, int]:
        sent = failed = 0
        if not self.configured:
            return {"sent": 0, "failed": 0}
        for n in self.repo.list("notifications", order_by="created_at", limit=500):
            if not str(n.get("status", "")).startswith("failed") or sent + failed >= limit:
                continue
            try:
                _deliver(n["recipient"], n["subject"], n["body"])
                self.repo.update("notifications", n["notification_id"], {"status": "sent"})
                sent += 1
            except IntegrationError as exc:
                self.repo.update("notifications", n["notification_id"], {"status": f"failed: {exc}"[:240]})
                failed += 1
        return {"sent": sent, "failed": failed}

    def check(self) -> dict[str, Any]:
        if not self.configured:
            return {"ok": False, "message": "Not configured. Set SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD and EMAIL_FROM."}
        security = settings.smtp_security or ("ssl" if settings.smtp_port == 465 else "starttls")
        try:
            smtp = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=15) if security == "ssl" else smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15)
            with smtp as s:
                if security == "starttls":
                    s.starttls(context=ssl.create_default_context())
                if settings.smtp_user:
                    s.login(settings.smtp_user, settings.smtp_password)
            return {"ok": True, "message": f"Connected to {settings.smtp_host} as {settings.smtp_user or 'anonymous'}."}
        except smtplib.SMTPAuthenticationError:
            return {"ok": False, "message": "Login refused. Check SMTP_USER and SMTP_PASSWORD (Gmail needs an app password)."}
        except (smtplib.SMTPException, OSError) as exc:
            return {"ok": False, "message": f"{type(exc).__name__}: {exc}"[:200]}

    def role_requested(self, to: str, requester: dict[str, Any], role: str):
        label = role.replace("_", " ")
        return self.send(None, to, f"Role request: {requester['name']} wants {label} access",
                         f"Hi,\n\n{requester['name']} ({requester['email']}) signed up and asked for the {label} role.\n"
                         f"They are an employee until you decide. Open SupportPilot > Approvals to approve or reject.\n\n- SupportPilot")

    def role_decided(self, to: str, role: str, approved: bool):
        label = role.replace("_", " ")
        body = (f"Your request for the {label} role was approved. Sign out and back in if you were already signed in."
                if approved else f"Your request for the {label} role was not approved. Your account stays an employee account.")
        return self.send(None, to, f"Your {label} role request was {'approved' if approved else 'declined'}", f"Hi,\n\n{body}\n\n- SupportPilot")

    def verify_email(self, to: str, name: str, link: str):
        return self.send(None, to, "Confirm your SupportPilot email", f"Hi {name},\n\nConfirm that this is your email address:\n{link}\n\nThe link works once and expires soon. If you did not sign up, ignore this email.\n\n- SupportPilot")

    def password_reset(self, to: str, name: str, link: str, minutes: int):
        return self.send(None, to, "Reset your SupportPilot password", f"Hi {name},\n\nSomeone asked to reset the password for this account. If it was you, choose a new password here:\n{link}\n\nThe link works once and expires in {minutes} minutes. If it was not you, ignore this email: your password has not changed.\n\n- SupportPilot")

    def ticket_received(self, t: dict[str, Any], to: str):
        return self.send(t["ticket_id"], to, f"[{t['ticket_id']}] We received your request: {t['subject']}",
                         f"Hi,\n\nYour ticket {t['ticket_id']} was received and classified as {t.get('category')} "
                         f"({t.get('priority')} priority, {t.get('severity')} severity). SupportPilot is investigating.\n\n- SupportPilot")

    def resolved(self, t: dict[str, Any], to: str, steps: list[str], sources: list[str]):
        numbered = "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1))
        return self.send(t["ticket_id"], to, f"[{t['ticket_id']}] Suggested fix: {t['subject']}",
                         f"Hi,\n\nHere are the steps that should resolve your issue:\n\n{numbered}\n\nSources: {', '.join(sources) or 'knowledge base'}\n\n"
                         f"If this does not fix it, reply to this email and a support engineer will take over.\n\n- SupportPilot")

    def escalated(self, t: dict[str, Any], to: str, team: str, reason: str, sla: dict[str, Any] | None = None):
        sla_line = f"\nExpected first response: {sla.get('response_time')}." if sla else ""
        return self.send(t["ticket_id"], to, f"[{t['ticket_id']}] Escalated to {team}",
                         f"Hi,\n\nYour ticket {t['ticket_id']} has been escalated to {team}.\nReason: {reason}{sla_line}\n\n- SupportPilot")
