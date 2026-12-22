# Mini Claims CRM

A small CRM for analysts who work denied hospital claims. It shows which claims to work
first, keeps a history of every claim, and reports the money recovered.

Built with React, FastAPI and SQLite for the ERISA Recovery developer challenge.
The original task is in [CHALLENGE.md](CHALLENGE.md).

**Live demo:** https://erisa-dev-challenge-main.onrender.com (the first load can take about a minute). Sign-in details are sent with my application.

## What you need

- Python 3.11 or newer
- Node.js 22 or newer
- An AI server that speaks the OpenAI Chat Completions API (for example Ollama or LM Studio).
  The app works without one, except for the two AI buttons.

## Run it

Start in the project folder.

### 1. Settings

Copy `.env.example` to `.env`, then set your AI server there.

```bash
cp .env.example .env          # Windows PowerShell: Copy-Item .env.example .env
```

| Setting | Meaning |
|---|---|
| `LLM_BASE_URL` | Address of the AI server |
| `LLM_MODEL` | Model name |
| `LLM_API_KEY` | Key, if the server needs one |
| `SECRET_KEY` | A long random text used to sign logins |

To make a `SECRET_KEY`: `python -c "import secrets; print(secrets.token_hex(32))"`

### 2. Backend (first terminal)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate     # Windows PowerShell: .venv\Scripts\activate
python -m pip install -r requirements.txt
python load_sample_data.py    # creates the database and loads the sample files
python create_user.py         # asks for a username and password
python -m uvicorn main:app --port 8001
```

### 3. Frontend (second terminal)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 and sign in. The API documentation is at http://127.0.0.1:8001/docs.

## Using the app

| Screen | What it does |
|---|---|
| Today's work | Open claims, most urgent first |
| Find a claim | Search all claims, including paid and denied ones |
| Claim page | History, payments, log work, correct an entry, change status, AI summary |
| Upload files | Import new hospital CSV files. Uploading a file twice is safe |
| Money recovered | This month, by month, by hospital and by payer, plus an AI report |

## Tests

```bash
cd backend
python -m pytest
```

## Project layout

```
backend/    FastAPI app, one file per feature
frontend/   React app, one file per screen
data/       sample hospital files
```