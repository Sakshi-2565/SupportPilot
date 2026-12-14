# SupportPilot | Milestone 4

A standalone local dashboard and integrated workflow for the four-person milestone. The package starts with an empty SQLite database. All data displayed comes from requests submitted to this instance. The original application, repository ZIP and earlier milestone folders stay separate.

| Owner | Responsibility | Deliverable |
|---|---|---|
| [Person 1](person_1_dashboard/README.md) | Dashboard and analytics | Live statistics, ticket queue, ticket detail and feedback form |
| [Person 2](person_2_workflow/README.md) | Workflow integration | FastAPI, prediction, four agents, escalation, SQLite and human resolution |
| [Person 3](person_3_optimization/README.md) | Response optimization | Warmed MiniLM, persistent ChromaDB, bounded retrieval cache and performance metrics |
| [Person 4](person_4_evaluation/README.md) | Testing and evaluation | End-to-end tests, 104 scenarios, timing, accuracy and satisfaction reports |

## Run on Windows

Use Python 3.11. Open PowerShell in the extracted SupportPilot-Milestone-4 folder. The first installation includes PyTorch and a one-time MiniLM model download unless cached. The classifiers, 112 document chunks and precomputed knowledge vectors are included. Load only trusted joblib models.

~~~powershell
py -3.11 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements.txt
$env:LLM_PROVIDER = 'offline'
$env:OMP_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '1'
& $py -m uvicorn main:create_app --factory --host 127.0.0.1 --port 8000
~~~

Wait for startup to finish. Open [Dashboard](http://127.0.0.1:8000/) or [API documentation](http://127.0.0.1:8000/docs). No Node server or managed database is required. If port 8000 is busy, use 8004 and adjust the links. If the encoder is already downloaded, setting HF_HUB_OFFLINE=1 before launch allows fully disconnected use.

## Demonstrate the workflow

1. Open two dashboard tabs. In the first select New ticket. Use subject “Account locked” and description “My account is locked after too many password attempts.” Leave the optional context at Infer.
2. Inspect the category, priority, severity, agent timings, numbered guidance and source DOC011. Check the second tab for the updated totals.
3. Open another request using “Phishing email received” and “I clicked a link in a fake invoice email, what should I do?” The workflow should route it to InfoSec without automated steps.
4. Open an escalated ticket to record a human resolution. Invite the requester to rate it after trying the procedure. An unsuccessful fix returns to the support queue.

For practice, set M4_DATABASE to a separate file such as practice.sqlite3 before starting the API. Switch to a clean file for an actual user study. Never include rehearsal responses in satisfaction reporting.

## Verification

From another window in the same folder run:

~~~powershell
$py = '.\.venv\Scripts\python.exe'
& $py -m pytest person_4_evaluation -q
& $py -m person_4_evaluation.evaluate
& $py -m person_4_evaluation.feedback_report
~~~

The [evaluation report](person_4_evaluation/REPORT.md) explains the measured results. Automated evaluation uses temporary databases. Only the feedback report reads the local dashboard database. Set the same M4_DATABASE in both windows when overriding the default.

## Scope

The package reuses the trained category and priority models and severity logic from Milestone 1, the Milestone 2 knowledge runtime, and the agent coordination from Milestone 3. The current scope ends at local escalation, engineer resolution and feedback. It does not send mail, change Jira, load production tickets or replace the deployed UI. Run on loopback for a supervised demonstration. The dashboard has no role authentication and stores local data in plain SQLite. Do not expose this teaching instance to the public internet.
