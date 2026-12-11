# Runbook — local demo

## Prerequisites
- Python 3.11+ (3.14 works for hash-embedding extractive demo)
- Node 20+
- Optional: Docker for Postgres/pgvector stack
- Optional: Ollama for local generative answers

## Quick start (no Docker)
```bash
cd AI_agent
cp .env.example .env
python3 -m pip install -r backend/requirements.txt
python3 scripts/seed.py
python3 scripts/ingest.py
cd backend && python3 -m uvicorn app.main:app --reload --port 8000
# other terminal
cd frontend && npm install && npm run dev
```

Open http://localhost:5173 — login `analyst` / `AnalystDemo!234`.

## Docker path
```bash
cp .env.example .env
# set DATABASE_URL to postgres in .env for host tools; compose overrides for containers
make up
# then exec seed/ingest in backend container or run against published DB
```

## Reset
`make reset && make seed && make ingest`

## Troubleshooting
- **Login fails:** re-run `scripts/seed.py` to recreate users
- **Empty answers:** run ingest; confirm `/documents` shows READY
- **Ollama errors:** app falls back to labeled extractive output; set `LLM_PROVIDER=extractive`
- **sentence-transformers on Python 3.14:** may be unavailable; keep `EMBEDDING_PROVIDER=hash`
