import re
from .config import settings
from .email_layout import render_email
from .transport import deliver
from .errors import IntegrationError


def compose(ticket, event):
    tid = ticket["ticket_id"]
    header = f"[{tid}] "
    info = (f"Category: {ticket['category']}\nPriority: {ticket['priority']}\n"
            f"Severity: {ticket['severity']}\nStatus: {ticket['status']}")
    if event == "received":
        title = "Ticket received"
        text = "Your request is recorded. Keep this ticket ID for follow-up."
    elif event == "resolution":
        answer = ticket["resolution"]
        source = answer["source"]
        title = "Suggested resolution"
        text = ("Try the following steps and tell support if the issue continues.\n\n"
                + "\n".join(answer["steps"]) + "\n\nSources: " + source["title"]
                + " (" + source["document_id"] + ")")
    else:
        title = "Ticket update"
        text = "Your ticket is now " + ticket["status"] + "."
        if ticket["status"] == "Escalated":
            text += " A member of " + (ticket.get("team") or "IT support") + " will review it."
    return header + title + ": " + ticket["subject"], text + "\n\n" + info


def send(ticket, event, live=False):
    subject, body = compose(ticket, event)
    tid = ticket["ticket_id"]
    if not live:
        return {"state": "preview", "subject": subject, "text": body,
                "html": render_email(subject, body, tid)}
    if settings.email_provider not in {"smtp", "brevo", "apps_script"}:
        raise IntegrationError("Unknown mail provider")
    if settings.email_provider != "apps_script" and not re.fullmatch(r"[^\s@<>]+@[^\s@<>]+", settings.sender_address):
        raise IntegrationError("Set EMAIL_FROM")
    if settings.email_provider == "smtp":
        if not settings.smtp_host or (settings.smtp_security not in ("ssl", "starttls") and
                                      settings.smtp_host != "127.0.0.1"):
            raise IntegrationError("Configure SMTP with SSL or STARTTLS")
    if settings.email_provider == "brevo" and not settings.brevo_api_key:
        raise IntegrationError("Missing Brevo key")
    if settings.email_provider == "apps_script" and not settings.apps_script_url.startswith("https://script.google.com/macros/s/"):
        raise IntegrationError("Expected a Google Apps Script web app URL")
    deliver(ticket["recipient"], subject, body, tid)
    return {"state": "accepted", "subject": subject}
