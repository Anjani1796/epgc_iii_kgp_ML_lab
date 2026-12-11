# AcmeTel Enterprise Knowledge Assistant (local demo)

Portfolio implementation of the [Enterprise RAG Cursor Build Spec](ref_docs/Enterprise_RAG_Cursor_Build_Spec.md). **All telecom data is synthetic.** Default answers are **extractive** (not generative) so the demo runs without paid APIs.

## What you get

- Chat UI with citations, evidence, and feedback
- Document upload + processing status + ACL-filtered library
- LangGraph router: knowledge RAG · analytics · eligibility
- Seeded PDF/DOCX/HTML docs and 100+ customers / 500 purchases / 1000 events
- Admin evaluation summary endpoint
- Optional Docker Compose (Postgres + pgvector) and optional Ollama

## Five-minute demo

1. `cp .env.example .env && make venv` (creates `.venv` and installs deps)
2. `make seed && make ingest`
3. Start API: `make backend-dev`
4. Start UI: `make frontend-dev` → http://localhost:5173
5. Login as **analyst** / `AnalystDemo!234` and ask:
   - *What is the EU roaming allowance for the Premium plan sold in Germany?* → **25 GB** + citations
   - *How many roaming packages were sold last month?* → **180** (computed metric)
   - *Is synthetic customer C101 eligible for roaming?* → eligible (active Premium)
   - *What is the company's annual profit?* → abstain / insufficient evidence
6. Switch to **employee** to show restricted admin policy is hidden; **admin** can see evaluation page after `make eval`.

## Make targets

| Target | Purpose |
|---|---|
| `make seed` | Synthetic docs + CSVs + DB load |
| `make ingest` | Parse/chunk/embed seed corpus |
| `make test` | pytest |
| `make eval` | Golden questions → `reports/evaluation.json` |
| `make backend-dev` / `make frontend-dev` | Dev servers |
| `make up` / `make down` | Docker Compose (requires Docker) |
| `make reset` | Clear local SQLite + bronze storage |

## Configuration

See `.env.example`. Important knobs:

- `LLM_PROVIDER=extractive` (default) or `ollama`
- `EMBEDDING_PROVIDER=hash` (default, offline) or `sentence-transformers`
- `DATABASE_URL=sqlite:///...` (default) or Postgres URL

## Sample accounts

| User | Password | Access |
|---|---|---|
| admin | `AdminDemo!234` | public + admin docs, evals |
| analyst | `AnalystDemo!234` | public docs, metrics, upload |
| employee | `EmployeeDemo!234` | public docs only |

Production would use enterprise OIDC — not implemented here.

## Tests & evaluation

```bash
python3 scripts/seed.py && python3 scripts/ingest.py
cd backend && python3 -m pytest -q
python3 scripts/evaluate.py
```

Recorded results land in `reports/evaluation.json`. Do not treat hash-embedding Recall@5 as neural retrieval quality.

## Known limitations

- No Docker on some demo hosts → SQLite + in-process vectors used instead of pgvector HNSW
- Hash embeddings are deterministic/offline, not semantic neural quality
- Extractive mode concatenates evidence; it is **labeled not generative**
- Databricks notebooks are stubs only (**unverified**, no workspace used)
- CI workflow assumes this folder is the Git root (adjust paths if nested)

## Docs

- [**Project explanation**](docs/project_explanation.md) — what / why / how (portfolio & demo narrative)
- [**Validation & tests**](docs/validation_tests.md) — pytest, golden eval, manual checklist, recorded results
- [Architecture](docs/architecture.md)
- [Runbook](docs/runbook.md)
- [Security](docs/security.md)
- [Build status](docs/build_status.md)
- [Databricks stub](databricks/README.md)
