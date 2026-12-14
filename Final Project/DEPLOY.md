# SupportPilot on Vercel and Render

Vercel serves the website. Render runs the Python API and calls Cloudflare Workers AI over HTTPS. Supabase stores accounts and tickets. Keep private keys on the backend. Never commit a real .env file.

## 1. Choose one provider

### Gemini

Get a key at [Google AI Studio](https://aistudio.google.com/apikey). For local development, change the existing provider in backend/.env and fill in these variables. In Render, set the same variables under Environment. When using the blueprint for Gemini only, replace the Cloudflare credential entries in render.yaml with GEMINI_API_KEY (sync false) and GEMINI_MODEL_NAME, and set the provider to gemini.

    LLM_PROVIDER=gemini
    GEMINI_API_KEY=replace_with_your_key
    GEMINI_MODEL_NAME=gemini-3.1-flash-lite
    LLM_ALLOW_OFFLINE_FALLBACK=true

Restart the backend. From the backend folder run the following to verify the key.

    .\.venv\Scripts\python.exe -m scripts.check_gemini

The health endpoint should show gemini when configured. Skip the Cloudflare instructions and connection test below. Use synthetic tickets on the Gemini free tier. Read [Google's data terms](https://ai.google.dev/gemini-api/terms) before processing user data.

### Cloudflare Workers AI (default)

Follow the [Workers AI setup instructions](https://developers.cloudflare.com/workers-ai/get-started/rest-api/) to copy your account ID and create a Workers AI token scoped to that account. Choose Workers Free for the [daily allowance](https://developers.cloudflare.com/workers-ai/platform/pricing/).

Set these values in Render and in backend/.env for local use. Replace both placeholders and restart the backend.

    LLM_PROVIDER=cloudflare
    CLOUDFLARE_ACCOUNT_ID=your_32_character_account_id
    CLOUDFLARE_API_TOKEN=your_workers_ai_token
    LLM_ALLOW_OFFLINE_FALLBACK=true

The model is @cf/meta/llama-3.3-70b-instruct-fp8-fast. Missing credentials select local knowledge search and commands. Failed calls pause cloud requests for one minute per process, then the next request can retry. Local fallback cannot generate new answers to undocumented problems. The model receives relevant ticket text and retrieved excerpts. Use synthetic tickets for testing and check organizational approval before processing internal data.

## 2. Deploy the API

Push the extracted project to a private repository with render.yaml at its root. Select New > Blueprint on Render and connect the repository. The blueprint creates only the API, generates AUTH_SECRET and sets Python 3.11.9. For manual setup use a Python web service with the following settings.

| Setting | Value |
| --- | --- |
| Root directory | backend |
| Build | pip install -r requirements-render.txt |
| Start | uvicorn app.main:app --host 0.0.0.0 --port $PORT |
| Health check | /api/v1/health |

Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY from your existing backend configuration. Keep your migrated database. For manual setup also set a persistent random AUTH_SECRET. Set APP_URL and CORS_ORIGINS to the exact Vercel production origin including https, without a trailing slash. If you do not have that address yet, use http://localhost:5173 temporarily and replace both after step 3. Copy required Jira settings into Render separately.

Render Free has [sleep, storage and SMTP limits](https://render.com/docs/free). SQLite files on Render are temporary. Background mailbox checks and timers pause while asleep. Standard outgoing SMTP ports are blocked. Hosted email requires a reachable SMTP port or an HTTPS mail integration. Keep REQUIRE_EMAIL_VERIFICATION=false until delivery is tested.

### Google Apps Script email on Render Free

1. At https://script.google.com create a private project with your sending Gmail account. Replace Code.gs with the contents of docs/SupportPilot.gs and save.
2. Select setup in the function dropdown and click Run. Authorize your script to send email. The setup function creates a secret and checks quota without sending mail. Never run doPost manually.
3. Under Project Settings > Script Properties, copy APPS_SCRIPT_SECRET privately. Do not share it or commit it.
4. Click Deploy > New deployment > Web app. Select Execute as Me and Who has access Anyone. Deploy and copy the Web app URL ending in /exec. If your organization disallows anonymous access, ask its administrator about permitted alternatives.
5. In Render > API service > Environment, set EMAIL_PROVIDER=apps_script, APPS_SCRIPT_URL to that URL, APPS_SCRIPT_SECRET to the generated value, EMAIL_FROM to the deploying Gmail address, and APP_URL to your Vercel production URL. Keep REQUIRE_EMAIL_VERIFICATION=false until tested. Save and deploy.
6. In SupportPilot as admin, open Integrations > Check connections. Look for remaining recipients. Test delivery using Forgot password with your own registered address. Check spam and Apps Script > Executions if needed. Check delivery before retrying any timed-out sends.
7. For script updates use Deploy > Manage deployments > Edit > New version. If the signing secret is exposed, replace it in Script Properties and Render. Anyone can call the public endpoint, but mail needs a valid signed request. Keep project editing private.

Consumer accounts usually have a 100-recipient daily Apps Script quota, shared with other scripts. One ticket may generate multiple notifications. MailApp sends from the deploying account. Incoming replies require separate IMAP configuration.

### Alternative outgoing email with Brevo

1. In Brevo, open Settings > Senders, Domains, IPs > Senders. Add SupportPilot and verify the sender address. Authenticate your domain if you own one.
2. In Settings > SMTP & API > API Keys & MCP, generate a standard API key. Keep it private.
3. In Render, open the API service > Environment. Set EMAIL_PROVIDER=brevo, BREVO_API_KEY to your API key and EMAIL_FROM to the exact verified address. Set APP_URL to your Vercel HTTPS origin. Save and deploy. Leave Gmail SMTP settings local.
4. As an administrator open Integrations > Check connections. This checks the sender without sending mail. Use Forgot password with your own registered email address for a delivery test. Check Brevo's transactional logs and your inbox before enforcing email verification.

The API handles outgoing mail. Reading replies requires a separate inbox configuration.

## 3. Deploy the website

Import the same repository into [Vercel](https://vercel.com/docs/frameworks/frontend/vite). Choose frontend as Root Directory, Vite as the preset, npm run build as the build command and dist as output. Set VITE_API_URL to the HTTPS origin Render assigned, without /api/v1 or a trailing slash. Deploy. The included vercel.json handles direct links. Redeploy Vercel after any VITE_API_URL change.

## 4. Verify

Open the Render URL followed by /api/v1/health. Expect database = supabase and llm_provider = cloudflare. This checks configuration only. To test an actual model call without sending ticket data, run the following in the backend directory with the credentials configured.

    .\.venv\Scripts\python.exe -m scripts.check_workers_ai

Sign in on the Vercel site and check ticket search and chat. Creating tickets may trigger real email or Jira actions if enabled.

## Jira synchronization

Use Admin > Integrations > Compare Jira to review both systems. Keep the supportpilot label and the generated ticket reference in each issue description. Retry Jira only handles missing links, new issues and pending status changes without retrying mail. Review recovered links before choosing which status to keep. Resolve duplicate references manually. No issues are deleted.

SupportPilot sends new assignments, status changes and public replies to linked issues. For a missed assignment or reply use the matching row action. Jira changes are imported on demand. Pulling a status or owner can trigger normal notifications. An empty owner clears the destination. Reopen closed tickets in SupportPilot first. Imported Jira comments are internal text notes. Restricted comments are skipped. Comment edits, deletions and attachments are not mirrored.

Give each engineer access to the Jira project and permission to be assigned issues. If Jira hides email addresses or login emails differ, set the optional backend variable JIRA_ACCOUNT_MAP to a JSON object such as `{"it@example.com":"jira-account-id"}` and restart the backend. Never put Jira credentials in Vercel frontend variables.
