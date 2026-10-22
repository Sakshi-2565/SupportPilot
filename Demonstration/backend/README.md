# SupportPilot API

FastAPI handles account sign-in, ticket intake, model predictions, workspace routing, and SQLite storage. Ticket and account permissions are checked by the backend.

## Local setup

From the repository root in PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements-models.txt
Copy-Item backend\.env.example backend\.env
```

Create the first administrator. The command prompts for a password; it is not placed in shell history:

```powershell
python backend\create_admin.py --email test@gmail.com --name "Shreyas"
```

Start the API:

```powershell
python -m uvicorn app.main:app --app-dir backend --reload --host localhost --port 8000
```

In a second terminal, start the frontend:

```powershell
cd frontend
npm ci
npm run dev -- --port 3000
```

Open `http://localhost:3000/login`. Requesters can create accounts from the sign-in page. The first administrator signs in, then can create staff accounts through `POST /api/admin/users` in `http://localhost:8000/docs`. Staff accounts have role `support_agent` and a workspace scope of `IT Service Desk`, `Facilities Helpdesk`, or `all`. The same admin API can list accounts and deactivate accounts. Public registration always creates a requester; it cannot create staff or admin accounts.

Use the same host name (`localhost`) for the frontend and backend in local development so the browser sends the session cookie consistently. Set `VITE_API_URL` in `frontend/.env` only if the API uses a different origin, and add that exact frontend origin to `CORS_ORIGINS` in `backend/.env`.

## Authentication and access

- `POST /api/auth/register` creates a requester account and signs it in.
- `POST /api/auth/login` signs in an existing account.
- `GET /api/auth/me` returns the signed-in account.
- `POST /api/auth/logout` revokes the server-side session and clears the cookie.
- The browser session cookie is HttpOnly and SameSite Lax. Passwords are stored as scrypt hashes; session tokens are stored as hashes in SQLite.
- Requesters can create tickets and list or retrieve only tickets tied to their account. The backend replaces a requester-submitted email with their signed-in account email.
- Support accounts are limited to their configured workspace. Admins can access both workspaces and manage accounts.
- Set `APP_ENV=production` behind HTTPS to enable the Secure cookie flag. Configure `CORS_ORIGINS` to the exact trusted frontend origins before deployment.

## Ticket API

- `GET /health` reports whether both supplied models loaded.
- `POST /api/tickets` validates, classifies, scores, routes, assigns an ID, and stores a ticket. A signed-in requester or support user can submit a ticket in a workspace they are allowed to use.
- `GET /api/tickets` returns only the signed-in requester's tickets, or the tickets visible to the staff user's workspace scope. Supports `limit`, `offset`, and an optional `workspace` filter.
- `GET /api/tickets/{ticket_id}` applies the same ownership/workspace check and returns 404 when a requester asks for another user's ticket.
- `GET /api/support/agents` returns active support-agent names visible within the signed-in staff user's workspace scope. Requesters cannot access this list.
- `GET /docs` provides the interactive API page.

The ticket-type model predicts **Change, Incident, Problem, or Request** from the supplied `type` labels. The service area (such as VPN, Plumbing, or HVAC) is selected separately and used for routing. Facilities categories use explicit routing rules; matching safety reports are raised to Critical with a 15-minute response target.

Tickets shown in the application come from the SQLite database. The CSV datasets in `dataset/` and `severityANDpriority/` remain training/evaluation data and are not automatically inserted as live tickets. See `severityANDpriority/README.md` for the priority model report and severity/SLA matrix, and `severityANDpriority/severity_engine.py` for the scoring rules.

## Account administration

After signing in as an admin, create support accounts using `POST /api/admin/users` with JSON such as:

```json
{
  "email": "test@gmail.com",
  "display_name": "Srinidhi",
  "password": "REPLACE_WITH_A_LONG_UNIQUE_PASSWORD",
  "role": "support_agent",
  "workspace_scope": "IT Service Desk"
}
```

Supported roles are `requester`, `support_agent`, and `admin`. Only requesters can self-register. Admins can list accounts using `GET /api/admin/users` and activate/deactivate them using `PATCH /api/admin/users/{user_id}/active`.

## Prototype limitations

This milestone build does not include email verification, password reset, or login rate limiting. Use it for local demonstration and development; review the deployment configuration and add those account-recovery and abuse protections before opening registration to the public. Ticket assignment, comments, and status changes in the existing support interface are still demo-side interactions and are not persisted by this API.
