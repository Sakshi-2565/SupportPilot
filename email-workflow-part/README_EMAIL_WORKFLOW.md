# Email automation and workflow integration

This part connects SupportPilot to the outside world: **email in and out** (SMTP and IMAP) and **Jira** (the ticket workflow).

## What it does
- **Email out (`notifier.py`).** Sends plain-text emails over SMTP: ticket received, resolved (with steps and sources), escalated (with team and SLA), and role approval mails. Every email is stored in the `notifications` table with its status. If SMTP is not set up, nothing is sent and nothing is faked. Failed emails can be retried (`retry_failed`).
- **Email in (`inbox.py`).** Reads the support mailbox over IMAP every `INBOX_POLL_SECONDS`.
  - New mail becomes a ticket (`source = email`).
  - A reply that carries a ticket ID is added to that ticket.
  - It reads only UNSEEN mail and does not mark it read (`BODY.PEEK`).
  - It ignores duplicates by Message-ID (`inbound_emails` table) and skips auto-replies and mail that failed SPF/DKIM.
- **Jira (`jira.py`).** Jira Cloud REST v3 with an API token:
  - Creates an issue for each real ticket.
  - Moves it through statuses and adds comments as the ticket changes.
  - `sync_missing` catches up tickets created while Jira was down.
  - A Jira outage never breaks ticket handling; the error is logged.
- **Integrations page (`Integrations.jsx`).** Shows whether Jira, sending email and incoming email are connected, the last poll, and the last error.

## Files in this part
| File | Purpose |
|---|---|
| `backend/app/integrations/errors.py` | One error type for all integrations |
| `backend/app/integrations/jira.py` | Jira client |
| `backend/app/integrations/notifier.py` | SMTP sender |
| `backend/app/integrations/inbox.py` | IMAP poller |
| `backend/tests/fakes.py`, `conftest.py` | Fake Jira, SMTP and IMAP servers for tests |
| `backend/tests/test_integrations.py` | Tests for all of the above |
| `supabase/migrations/004_inbound_emails.sql` | De-duplication table |
| `frontend/src/pages/Integrations.jsx` | Status page |

## Where it plugs into the shared code (these files are NOT copied here)
- `backend/app/config.py`: the `JIRA_*`, `SMTP_*`, `EMAIL_FROM`, `IMAP_*` and `INBOX_*` settings, plus `jira_configured`, `smtp_configured`, `imap_configured`.
- `backend/app/pipeline.py`: `sync_jira()` and the calls to `Notifier` and `JiraClient` while a ticket is processed. Demo tickets skip both.
- `backend/app/main.py`: starts `inbox.start_background()`.
- `backend/app/routers/ops.py`: the `/integrations` status and test endpoints.
- `backend/app/tracking.py`: sends status emails and Jira updates; the inbox hands replies to it.
- `backend/.env.example`: the Jira, SMTP and IMAP lines.

This folder uses the same paths as the full project, so copy it over the project root, or commit these files into your repo on a branch. It will not run on its own, because it imports `config.py`, `db/repo.py` and `tracking.py` from the main project.

## Settings (`backend/.env`)
```
JIRA_BASE_URL=https://yourname.atlassian.net
JIRA_EMAIL=you@gmail.com
JIRA_API_TOKEN=...            # id.atlassian.com > Security > API tokens
JIRA_PROJECT_KEY=SUP
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=you@gmail.com
SMTP_PASSWORD=...             # Gmail App Password
EMAIL_FROM=you@gmail.com
IMAP_HOST=imap.gmail.com
IMAP_USER=you@gmail.com
IMAP_PASSWORD=...             # same App Password
```

## How to test
```
cd backend
python -m pytest tests/test_integrations.py -q
```
The tests use small fake Jira, SMTP and IMAP servers. They prove the behaviour, but they are not a real Jira or Gmail. For the real thing, follow sections E and F of `docs/TEST_PLAN.md`.

## Be ready to explain
- SMTP sends, IMAP reads; why a Gmail **App Password** is needed.
- De-duplication by Message-ID, and why `BODY.PEEK` and UNSEEN are used.
- SPF/DKIM check and why auto-replies are skipped (no mail loops).
- Jira issue creation, status transitions and comments; what happens when Jira is down.
- Why demo tickets never reach real Jira or real people.
- Why the tests use fake servers instead of mocks.

## Known limits
- Polling, not push. Expect up to a minute of delay.
- Not run against a real Jira or SMTP by me; the tests use fakes.
- On Render's free tier the polling stops while the service sleeps.
