# SupportPilot

**An AI-assisted IT help desk that turns a support request into a guided fix or a handoff to an engineer.**

An employee reports that their VPN disconnects during meetings. SupportPilot classifies the issue, estimates its impact and searches troubleshooting guides. When it finds enough evidence, it offers numbered steps with sources. If the fix fails, an engineer can pick up the same ticket and see what the employee already tried.

[Run locally](#run-locally) · [Explore the milestones](#project-milestones) · [Read the application guide](Final%20Project/README.md) · [Deploy](Final%20Project/DEPLOY.md)

> [!TIP]
> Start in **[Final Project](Final%20Project/)** for the integrated application. Its frontend and backend belong together. The other top-level folders contain milestone work and earlier component implementations.

## What you can do

| Role | Main workflows |
| --- | --- |
| Employee | Search the knowledge base, submit tickets by typing or speaking, attach files, track progress, reply, rate a fix and reopen eligible tickets. |
| Support engineer | Take ownership, review AI recommendations, request information, write internal notes, manage incidents and draft knowledge articles. |
| Administrator | Assign work to other staff, approve roles, manage accounts, publish guides, reconcile Jira issues, review audit logs and export reports. |

### Ticket handling

- **Live triage** previews category, priority and severity. Users can supply business impact, affected users and service criticality. Similar-ticket suggestions help prevent duplicate requests.
- **Support assistant** searches guides, lists tickets and checks status. Users review proposed ticket creation, replies and permitted status changes before applying them.
- **Resolution and escalation** use four agents. The system checks citations and confidence before offering a verified fix. Security incidents, critical issues and qualifying access changes require human review.
- **Service monitoring** tracks response and resolution deadlines, flags work at risk, routes unanswered requests and records requester feedback.
- **Jira and email** connect tickets to Jira Cloud issues and send notifications with verified or staff-approved steps. Admins can compare linked issues and import Jira updates. Optional IMAP polling processes incoming support mail.

## System design

```mermaid
flowchart TD
    A[Portal, assistant or support mailbox] --> B[FastAPI ticket intake]
    B --> C[Category, priority and severity]
    C --> D[Diagnosis Agent]
    D --> E[Knowledge Retrieval Agent]
    E --> F[Resolution Agent]
    F --> G{Escalation Agent}
    G -->|Verified and eligible| H[Show steps and sources]
    G -->|Restricted or uncertain| I[Route to an engineer]
    H --> J{Did the fix work?}
    J -->|Yes| K[Close and record feedback]
    J -->|No| I
    I --> L[Investigate and propose a fix]
    L --> J
    B --> M[(SQLite or Supabase)]
    G --> N[Optional Jira and email updates]
```

| Layer | Technology and purpose |
| --- | --- |
| [Frontend](Final%20Project/frontend/) | React, Vite and Tailwind CSS for the employee, support and admin interfaces |
| [Backend](Final%20Project/backend/app/) | Python 3.11 and FastAPI for access control, ticket handling, agent coordination and integrations |
| [Classification](Final%20Project/backend/ml/) | TF-IDF and logistic regression for category prediction |
| [Triage](Final%20Project/backend/severity_priority/) | Priority prediction and rules for severity, impact and service targets |
| [Knowledge and generation](Final%20Project/backend/rag_pipeline/) | Local TF-IDF search or optional Sentence Transformers and ChromaDB retrieval, with offline or hosted answer generation |
| [Persistence](Final%20Project/supabase/migrations/) | SQLite for local use or Supabase PostgreSQL for shared storage |

## Run locally

Install **Python 3.11**, **Node.js with npm** and **Git**. The commands below use Git Bash on Windows. Start both terminals at the repository root. A fresh offline setup uses SQLite and the bundled knowledge base without cloud credentials.

If you already have the repository, skip the clone step.

```bash
git clone https://github.com/Sakshi-2565/SupportPilot.git
cd SupportPilot
```

### 1. Start the backend

```bash
cd "Final Project/backend"
py -3.11 -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements-local.txt
export LLM_PROVIDER=offline
./.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Leave the terminal open. Check [API health](http://127.0.0.1:8000/api/v1/health) for the database, retrieval mode and model provider. The [interactive API documentation](http://127.0.0.1:8000/docs) lists the available endpoints.

### 2. Start the frontend

Open a second Git Bash terminal at the repository root.

```bash
cd "Final Project/frontend"
npm ci
npm run dev
```

Open [SupportPilot](http://localhost:5173) or use the URL printed by Vite. Register an employee account and sign in.

### 3. Create the first administrator

Register the intended administrator first. From a third terminal at the repository root, replace the example email with the registered address. Run this against the same database as the API.

```bash
cd "Final Project/backend"
./.venv/Scripts/python.exe -m scripts.make_admin admin@example.com
```

Sign in again and open **Approvals** to review staff access requests.

## Try two tickets

Leave category detection automatic and use the default business impact settings.

| Subject | Description | What to inspect |
| --- | --- | --- |
| Account locked | My account is locked after too many password attempts. | Look for the *Account Locked Out* guide, numbered steps and the confirmation controls. |
| Phishing email received | I clicked a link in a fake invoice email, what should I do? | Check the Security classification, escalation reason and assigned team. |

Open the support assistant and ask **Show my tickets**. Select a ticket, check its status and review a proposed reply. In the staff view, inspect agent activity and the ticket timeline.

## Project milestones

| Milestone | Team deliverables | Evidence |
| --- | --- | --- |
| [1 · Ticket processing](Milestone%201/) | Data cleaning, category classification, priority and severity scoring, FastAPI ingestion | [Classification metrics](Milestone%201/Classification/metrics.json) |
| [2 · Knowledge retrieval](Milestone%202/) | Guide preparation, embeddings, semantic search, retrieval-augmented generation and cited answers | [Retrieval evaluation](Milestone%202/Resolution/REPORT.md) |
| [3 · Agent workflows](Milestone%203/) | Multi-agent coordination, resolution validation, Jira synchronization and email automation | [Workflow tests](Milestone%203/tests/test_workflow.py) |
| [4 · Dashboard and optimization](Milestone%204/) | Ticket analytics, integrated processing, response-time optimization and feedback collection | [Performance evaluation](Milestone%204/Evaluation/REPORT.md) |

Some standalone milestone scripts still use their original Python package names after the folders were renamed. Use the integrated application instructions above for an end-to-end run.

### Evaluation highlights

In the Milestone 4 offline benchmark, 65 of 104 test requests received automated guidance. Of those 65 answers, 62 matched the expected guide title. All 20 off-topic requests went to review.

The mean processing time for answered cases was **40.54 ms** after startup. This local measurement excludes model loading, cloud inference and network latency. Guide-title matches measure source selection. Actual resolution success and the **85% satisfaction goal** require requester feedback.

## Configuration and deployment

Use the [backend environment template](Final%20Project/backend/.env.example) and [frontend environment template](Final%20Project/frontend/.env.example) as references. Keep real credentials in local environment files or hosting platform settings. Never commit secrets or expose them in frontend variables.

| Service | Configuration |
| --- | --- |
| AI provider | Choose offline, Gemini or Cloudflare Workers AI. If you exported the offline setting above, run `unset LLM_PROVIDER` before using a different provider from the backend environment file. |
| Vercel | Set the root directory to `Final Project/frontend`, build with `npm run build`, use `dist` as output and set `VITE_API_URL` to the backend origin. |
| Render | For a manual web service, set the root directory to `Final Project/backend`. Install `requirements-render.txt` and start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Set `APP_URL` and `CORS_ORIGINS` to the frontend origin. |
| Supabase | Configure the project URL and service-role key on the backend. Review the migrations and back up existing data before applying changes. |
| Jira and email | Configure Jira Cloud and one outgoing mail provider (SMTP, Brevo or Google Apps Script). Configure IMAP separately for inbound mail. |

The [deployment guide](Final%20Project/DEPLOY.md) and [Render blueprint](Final%20Project/render.yaml) use paths relative to the integrated project. When deploying from this repository, include the `Final Project/` prefix in repository-relative root directories.

## Testing

From the repository root, use the backend environment created during setup.

```bash
cd "Final Project/backend"
./.venv/Scripts/python.exe -m pip install pytest httpx
LLM_PROVIDER=offline PYTHON_DOTENV_DISABLED=1 ./.venv/Scripts/python.exe -m pytest tests -q
cd ../frontend
npm run build
```

See the [test plan](Final%20Project/docs/TEST_PLAN.md) for additional checks.

## License

This repository is distributed under the [MIT License](LICENSE).
