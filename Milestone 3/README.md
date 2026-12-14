# SupportPilot | Milestone 3

A standalone Python workflow for the four-person multi-agent and integration milestone. It reads a Milestone 1 ticket, uses the Milestone 2 retrieval runtime and tracks decisions, Jira updates and notification outcomes in its own SQLite database. It does not write back to the separate Milestone 1 database or the hosted application.

| Owner | Module | Deliverable |
|---|---|---|
| Person 1 | [Agent architecture](person_1_agents/README.md) | Diagnosis, shared context, routing, escalation and timing |
| Person 2 | [Retrieval and resolution](person_2_resolution/README.md) | ChromaDB search, LangChain prompt, source validation and handoff |
| Person 3 | [Jira integration](person_3_jira/README.md) | REST v3 issue creation, field sync, comparison and history |
| Person 4 | [Email automation](person_4_email/README.md) | Receipt, status and resolution messages, HTML previews and delivery |

## First run in PowerShell

Use Python 3.11 and run every command from this directory. The initial installation includes PyTorch. The MiniLM query encoder downloads from Hugging Face on first use unless it is already cached. A previously installed Milestone 2 environment can also run this package.

~~~powershell
py -3.11 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements.txt
$env:LLM_PROVIDER = 'offline'
$env:M3_ENABLE_JIRA = '0'
$env:M3_ENABLE_EMAIL = '0'
& $py main.py submit example.json --to requester@example.com
$id = 'TKT-20261214-ABC123'
& $py main.py show $id
& $py main.py history $id
& $py -m pytest -q
~~~

The included JSON is a synthetic input file. No tickets are preloaded. The first command records the request, previews receipt, runs four agents, records the Jira-disabled event and previews the verified steps for Account Locked Out. History contains plain text and HTML when email is disabled. Read the agent runs in show. The live switches are independent and default to off. Configuration comes from process environment variables. No .env file is loaded.

## Connect a Milestone 1 submission

Export the API response to ticket.json or run the following against the local Milestone 1 API with an existing practice ticket ID. Supply the requester email separately because that milestone does not require one.

~~~powershell
$id = 'TKT-YYYYMMDD-XXXXXX'
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/tickets/$id" |
    ConvertTo-Json -Depth 10 | Set-Content -Encoding utf8 ticket.json
& $py main.py submit ticket.json --to requester@example.com
& $py main.py update $id --status "In Progress" --priority High
& $py main.py history $id
~~~

Use a new ID for a new case. An existing ID returns the saved ticket without replaying notifications or issue creation. To demonstrate escalation, change the ID and set severity to Critical in a practice copy. The workflow should record Escalated without supplying automated steps.

## Sequence

1. workflow.py validates the ticket envelope and saves a receipt before inference.
2. Diagnosis identifies the category, scope, error codes and search query. Restricted cases skip resolution generation.
3. Retrieval finds matching guides. Resolution checks the selected article and every step. Escalation chooses AI Resolved or a human team.
4. With Jira enabled, the workflow recovers or creates the issue and records its observed state. The requester receives a resolution or escalation event independently of Jira success.
5. Local status changes and imported status changes produce a status event. See the Jira guide for controls and the email guide for live provider setup.

## Boundaries

This is a local, single-operator teaching workflow. SQLite stores requester text, addresses and history unencrypted. Keep the database private. Use only trusted ticket exports and environment settings. There is no public API, inbound webhook, background worker or automatic replay of failed sends. A crash between external and local writes requires manual reconciliation. An explicit compare or pull reads incoming Jira changes.

The runtime modules are adapted from the latest SupportPilot agent, Jira, notification and email layout code and the prepared Milestone 2 runtime. Project training scripts, UI, unrelated milestones, local databases and secrets are excluded.
