# SupportPilot | Milestone 2

An independently runnable knowledge retrieval and troubleshooting pipeline. It accepts plain text or the JSON returned by the Milestone 1 submission API. It does not modify that ticket, call Jira or send mail.

## Team handoff

| Owner | Task | Output |
|---|---|---|
| [Person 1](person_1_knowledge/README.md) | Prepare knowledge documents | 90 guides, 112 chunks and metadata |
| [Person 2](person_2_search/README.md) | Embed and rank passages | MiniLM vectors and local ChromaDB search |
| [Person 3](person_3_rag/README.md) | Connect retrieval to the model | LangChain prompt, Gemini and Workers AI adapters, evidence checks |
| [Person 4](person_4_resolution/README.md) | Format and evaluate answers | Cited instructions, tests and [evaluation report](person_4_resolution/REPORT.md) |

## Run on Windows

From this folder in PowerShell, use Python 3.11 and a new environment. The initial dependency installation includes PyTorch. MiniLM downloads from Hugging Face on first use unless already cached. Internet access is needed for those downloads. The included document vectors do not replace the query encoder.

~~~powershell
py -3.11 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements.txt
$env:LLM_PROVIDER = 'offline'
& $py -m person_4_resolution.answer --query "My account is locked after too many password attempts."
~~~

Expect a numbered procedure from Account Locked Out with document ID DOC011. Try a second request with "How do I apply for annual leave?" and expect human review. Once the encoder is cached, set HF_HUB_OFFLINE=1 for disconnected use. A cold start may take tens of seconds. Reuse a Search instance when serving multiple requests.

## Use a Milestone 1 ticket

With the local Milestone 1 server running, execute the following from this directory. Replace the ID with a real local practice ticket. Use an ordinary noncritical case for a self-service demonstration.

~~~powershell
$id = 'TKT-YYYYMMDD-XXXXXX'
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/tickets/$id" |
    ConvertTo-Json -Depth 10 | Set-Content -Encoding utf8 ticket.json
& $py -m person_4_resolution.answer --ticket ticket.json --json
~~~

## Rebuild and test

~~~powershell
& $py -m person_1_knowledge.prepare
& $py -m person_2_search.search
& $py -m pytest -q
& $py -m person_4_resolution.evaluate
~~~

The first two commands regenerate the prepared chunks and vectors. Normal use imports the portable vectors into a local ChromaDB directory automatically. Machine-specific database files, virtual environments, API keys and practice ticket data are excluded from version control. The evaluator writes results.json using the local extractive path even when cloud credentials are present.

The source guides, test prompts, access policy and hosted model clients are adapted from the current SupportPilot backend. This standalone milestone makes stricter checks on generated output. It leaves changes to the deployed app and future milestones separate.
