import os
from types import SimpleNamespace


def read_settings():
    env = os.getenv
    provider = env("EMAIL_PROVIDER", "smtp")
    return SimpleNamespace(
        email_provider=provider, sender_address=env("EMAIL_FROM", ""),
        smtp_host=env("SMTP_HOST", ""), smtp_port=int(env("SMTP_PORT", "587")),
        smtp_user=env("SMTP_USER", ""), smtp_password=env("SMTP_PASSWORD", ""),
        smtp_security=env("SMTP_SECURITY", "starttls"),
        brevo_api_key=env("BREVO_API_KEY", ""),
        apps_script_url=env("APPS_SCRIPT_URL", ""), apps_script_secret=env("APPS_SCRIPT_SECRET", ""),
        email_configured=bool(env("APPS_SCRIPT_URL") and env("APPS_SCRIPT_SECRET")),
        imap_configured=bool(env("REPLY_TO")), imap_user=env("REPLY_TO", ""),
        app_url=env("APP_URL", "").rstrip("/"))


settings = read_settings()
