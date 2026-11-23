# Setting up SupportPilot on your computer

Follow the steps in order. Commands are for **Windows PowerShell** (the Antigravity terminal). Mac / Linux differences are noted.

Time needed: about 30 minutes, mostly downloads. Disk: about 3 GB.

---

## 0. Install these first

| Tool | Version | Check it with |
|---|---|---|
| Python | **3.11** | `python --version` |
| Node.js | 18 or newer (20 is fine) | `node --version` |
| Git | any | `git --version` |

Tip: during the Python install, tick **Add Python to PATH**.

---

## 1. Get the code

```powershell
git clone https://github.com/YOUR-USERNAME/YOUR-REPO.git
cd YOUR-REPO
```

Never work directly on `main`. Make your own branch:

```powershell
git checkout -b feature/your-name-what-you-do
```

---

## 2. Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
```
Mac / Linux: `source .venv/bin/activate`. Your prompt should now start with `(.venv)`. Do this every time you open a new terminal.

```powershell
pip install -r requirements.txt
pip install langchain-groq
```
The first install is slow (it downloads PyTorch). If it stops with an error, run the same command again.

### 2.1 Create your `.env`

```powershell
copy .env.example .env
```
(Mac / Linux: `cp .env.example .env`.)

Make a secret and paste it as `AUTH_SECRET` in `.env`:
```powershell
python -c "import secrets;print(secrets.token_urlsafe(48))"
```

### 2.2 Choose how you want to run

**Option A: local only (easiest, use this to start).** Change nothing else. The app uses a local SQLite file, offline answers, and no Jira or email. Your data stays on your machine.

**Option B: shared team database (Supabase).** Everyone sees the same tickets and users. Ask the team lead for the values, **through a private chat, never GitHub**, and set both in `.env`:
```
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_SERVICE_ROLE_KEY=eyJ...
```
Both must be filled in. If either is empty, the app silently uses the local SQLite file instead. Only the team lead runs the migrations once (see section 6).

**Optional extras in `.env`** (ask the lead for the keys, each person can use their own):
```
LLM_PROVIDER=groq
GROQ_API_KEY=...
APP_URL=http://localhost:5173
```
Jira and email settings are only needed by the person testing those parts (see the README, "Configuration").

### 2.3 Build the search index (once)

```powershell
python -m scripts.build_index
```
The first run downloads the embedding model, so it needs internet. The category model file is already in the repository, so you do **not** need to train it.

Optional demo tickets for the dashboard (SQLite only is safest):
```powershell
python -m scripts.seed_demo 40
```

### 2.4 Start the backend

```powershell
python -m uvicorn app.main:app --reload --port 8000
```
Leave this terminal open. It is working when you see `Uvicorn running on http://127.0.0.1:8000` and no red error.

Check it: open http://localhost:8000/docs or run in a **second** terminal:
```powershell
Invoke-RestMethod http://localhost:8000/api/v1/health
```
`status` should be `ok` and `category_model_loaded` should be `True`.

---

## 3. Frontend (second terminal)

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```
Open **http://localhost:5173**. The `.env` already points to `http://localhost:8000`.

---

## 4. First login and admin account

1. On the website click **Sign up** and create your account with a real-looking email and a password of at least 8 characters.
2. Everyone starts as an **Employee**. To become admin, run this in the backend terminal (with `(.venv)` active), using your email:
```powershell
python -m scripts.make_admin you@example.com
```
3. Sign out and in again. You now see Reports, Audit log, Users and Approvals.

Tip for testing roles: open a second browser profile or a private window and sign up another account to act as the employee.

---

## 5. Check that everything works

```powershell
cd backend
python -m pytest -q
```
You should see all tests pass (about 177). This needs no keys and no internet.

Quick manual check: as an employee create a ticket "VPN keeps disconnecting". You should see a category, a cited answer and a progress bar.

---

## 6. Team lead only: shared Supabase

1. Create a Supabase project and copy the project URL and the **service role** key (Project Settings, API). Do not use the anon key.
2. Get the **direct database connection string** (Project Settings, Database) and set it in the lead's `.env` as `SUPABASE_DB_URL`.
3. Create all tables once:
```powershell
cd backend
python -m scripts.migrate_supabase
python -m scripts.migrate_supabase --status
```
`--status` lists which migrations are applied. To apply only a new one, use `--only 007`.
4. Share the URL and service-role key with teammates privately.

---

## 7. Daily workflow with Git

```powershell
git checkout main
git pull
git checkout -b feature/short-description     # new work
# ... change files ...
git status                                     # look at the list before adding
git add .
git commit -m "Short clear message"
git push -u origin feature/short-description
```
Then open a Pull Request on GitHub. Do not push straight to `main`.

**Never commit:** `.env`, `.venv`, `node_modules`, database files, or any key. `.gitignore` covers these, but always read the `git status` list.

After pulling new code:
- backend: `pip install -r requirements.txt`
- frontend: `npm install`
- if a new file appeared in `supabase/migrations/`, the team lead runs it on Supabase.

---

## 8. Common problems

| What you see | Fix |
|---|---|
| `No module named 'supabase'` | `pip install supabase` (check `(.venv)` is active) |
| `groq was selected, but its LangChain SDK is unavailable` | `pip install langchain-groq`, or set `LLM_PROVIDER=offline` |
| `No module named 'sentence_transformers'` | `pip install -r requirements.txt` again, let it finish |
| `An account with this email already exists`, but not in Supabase | You are on SQLite. Both Supabase values must be set. Restart the backend |
| Page loads but every action fails | The backend is not running, or the port differs from `VITE_API_URL` |
| `Address already in use` (port 8000 or 5173) | Close the old terminal, or use another port, for example `--port 8001` and set `VITE_API_URL` to match |
| `Activate.ps1 cannot be loaded` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again |
| Sign in says too many attempts | Wait 15 minutes, or restart the backend |
| Search returns nothing | Run `python -m scripts.build_index` again |
| Email tickets never appear | The sender needs a SupportPilot account; see README, "Email in" |

If you are stuck, send the **full red error text** (not a screenshot of part of it) and say which step you were on.
