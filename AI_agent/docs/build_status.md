# Build status

| Phase | Status | Notes |
|---|---|---|
| 1 Scaffold, DB, seed, health | Done | SQLite local default; Postgres/pgvector via Docker Compose |
| 2 Parsers, chunking, embeddings, ingest | Done | Hash embeddings offline; optional sentence-transformers |
| 3 RAG API extractive + citations + ACL | Done | Extractive demo mode default |
| 4 LangGraph agents + analytics + eligibility | Done | Deterministic router for tests/demo |
| 5 Frontend + feedback | Done | React/Vite chat, docs, analytics, admin |
| 6 Evaluation, tests, CI, runbook | Done | Golden JSONL + pytest + workflow |
| 7 Databricks adapters | Stub only | Unverified — no workspace used |

Verified locally (2026-03-11): `pytest` 8 passed; golden eval **26/26** on extractive+hash embeddings; frontend `npm run build` ok. Docker/pgvector path not exercised on this host (Docker unavailable).

Documentation: [project_explanation.md](project_explanation.md), [validation_tests.md](validation_tests.md).
