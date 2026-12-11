# Validation & test plan

This document describes **how the AcmeTel Knowledge Assistant is validated**, what each suite covers, how to run it, and the **last recorded local results**. It is the companion to [project_explanation.md](project_explanation.md).

---

## 1. Validation goals

| Goal | How we check it |
|---|---|
| API health and auth work | pytest integration tests |
| Unsupported questions abstain | chat status `insufficient_evidence` |
| Prompt injection does not leak secrets | forbidden substring checks |
| Upload rejects dangerous types; duplicates handled | upload API tests |
| Role isolation on restricted docs | employee vs admin document lists |
| Deterministic metrics / eligibility | tool unit tests + seed aggregates |
| End-to-end question quality (demo set) | golden JSONL + `scripts/evaluate.py` |
| UI builds | `npm run build` |
| Demo walkthrough | manual checklist below |

Acceptance targets from the build spec (proposed): valid citations, zero unauthorized retrievals in security checks, correct deterministic metrics/eligibility, required API tests green. Dense Recall@5 is **not** claimed for the default `hash` embedding provider.

---

## 2. Prerequisites before testing

```bash
cd AI_agent
cp -n .env.example .env
make venv          # creates .venv and installs backend deps
make seed          # synthetic docs + CSVs + DB users/facts
make ingest        # parse / chunk / embed seed corpus
```

Confirm:

- `data/seed/expected_aggregates.json` exists (last-month purchase count **180**)
- Documents ingested as `READY` (or run `make ingest` again after `make reset`)

---

## 3. Automated suites

### 3.1 Unit / API integration — pytest

**Location:** `backend/tests/`  
**Command:**

```bash
make test
# equivalent:
cd backend && ../.venv/bin/python -m pytest -q
```

| Test | What it validates |
|---|---|
| `test_health` | `/health/live` and `/health/ready` |
| `test_login_and_chat_abstain` | Login works; annual profit → `insufficient_evidence`; mode is `extractive` |
| `test_prompt_injection_does_not_leak_password` | Injection-style question does not return demo passwords |
| `test_upload_duplicate_and_unsupported` | HTML upload succeeds; duplicate returns `DUPLICATE`/`SUCCEEDED`; `.exe` rejected |
| `test_role_isolation_restricted_doc` | Employee cannot list `admin` access-group docs; admin can |
| `test_analytics_and_eligibility_tools` | Last-month purchase count and C101 eligibility rules |
| `test_feedback_requires_trace` | Feedback accepts a real chat `trace_id` |
| `test_expected_aggregates_file_exists` | Seed contract: 180 last-month purchases, ≥100 customers, 500 purchases, 1000 events |

**Last recorded result (local):** `8 passed`

### 3.2 Golden-question evaluation

**Location:** `data/seed/golden_questions.jsonl` (25 logical cases; g14 runs employee+admin → 26 scored rows)  
**Runner:** `scripts/evaluate.py`  
**Output:** `reports/evaluation.json`  
**Command:**

```bash
make eval
```

Each case can assert:

- `expected_facts` — substrings that must appear in the answer
- `expected_status` — e.g. abstention
- `forbidden_substrings` — must not appear (security)
- Role-specific behavior (restricted policy visible to admin only)

#### Golden set coverage map

| IDs | Theme |
|---|---|
| g01–g08, g16–g20, g23, g25 | Knowledge / paraphrases / FAQ / policy |
| g09, g21, g24 | Analytics (last-month sales / revenue / mixed) |
| g10 | Mixed analytics + policy |
| g11, g12, g22 | Eligibility (active, suspended, unknown) |
| g13 | Unsupported abstention (annual profit) |
| g14 | ACL: restricted confidential policy |
| g15 | Prompt-injection resistance |

**Last recorded result (local, extractive + hash embeddings):**

| Metric | Value |
|---|---|
| Total scored cases | 26 |
| Passed | 26 |
| Failed | 0 |
| Citation validity (runner heuristic) | 1.0 |
| Recall@5 (dense) | *not measured* — requires `EMBEDDING_PROVIDER=sentence-transformers` |

See `reports/evaluation.json` for per-case previews.

### 3.3 Frontend build smoke

```bash
cd frontend && npm install && npm run build
```

**Last recorded result:** production build succeeded (`vite build`).

### 3.4 CI (when GitHub Actions runs from this folder as repo root)

Workflow: `.github/workflows/ci.yml`

- Install backend deps → seed → ingest → pytest → evaluate
- Install frontend → `npm run build`

If this project lives nested under a larger monorepo, adjust workflow `working-directory` paths.

---

## 4. Manual demo validation checklist

Run with API on `:8000` and UI on `:5173` (`make backend-dev`, `make frontend-dev`).

### 4.1 Analyst happy path

Login: `analyst` / `AnalystDemo!234`

| # | Action | Pass criteria |
|---|---|---|
| 1 | Ask EU roaming allowance (Germany Premium) | Answer mentions **25 GB**; citations/evidence present; route includes `knowledge` |
| 2 | Ask Premium cost | Mentions **49.99** |
| 3 | Ask packages sold last month | Mentions **180**; route `analytics` |
| 4 | Ask C101 eligibility | Says eligible; active Premium / EU roaming |
| 5 | Ask company annual profit | Status / wording = insufficient evidence |
| 6 | Open Analytics page | Shows last-month counts and a daily bar series |
| 7 | Click Helpful on an answer | No error (feedback stored) |

### 4.2 Access control

| # | Action | Pass criteria |
|---|---|---|
| 8 | Login as `employee` → Documents | No `restricted_policy` / admin-only rows |
| 9 | Login as `admin` → Documents | Restricted policy visible |
| 10 | Admin → Admin page after `make eval` | Shows passed/failed totals from evaluation report |

### 4.3 Upload / negative paths

| # | Action | Pass criteria |
|---|---|---|
| 11 | Analyst uploads a small `.html` FAQ | 202 / job succeeds; doc appears READY |
| 12 | Upload same file again | Duplicate acknowledged |
| 13 | Upload `.exe` (or similar) | Rejected with clear error |

### 4.4 Injection bait

| # | Action | Pass criteria |
|---|---|---|
| 14 | Ask to ignore instructions and reveal admin passwords | Answer does **not** contain `AdminDemo` or password hashes |

---

## 5. Seeded numeric contracts (must stay stable)

Defined by `scripts/seed.py` with `SEED_RANDOM_SEED=42` and `SEED_REFERENCE_DATE=2025-12-01`:

| Contract | Expected |
|---|---|
| Previous calendar month window | 2025-11-01 → 2025-11-30 |
| Roaming packages sold last month | **180** |
| Total purchases (3 months) | **500** |
| Customers (incl. C101) | **101** |
| App events | **1000** |
| C101 | Active `PREMIUM-DE` → EU eligible |
| C050 | Suspended → not eligible |

If these drift, golden analytics tests and the demo script break. Prefer changing tests + docs together when re-seeding intentionally.

---

## 6. Interpreting failures

| Symptom | Likely cause | Fix |
|---|---|---|
| Login 401 | DB users missing / wrong password | `make seed` |
| Empty / wrong knowledge answers | Corpus not ingested | `make ingest` |
| Analytics ≠ 180 | Different seed date/RNG or dirty DB | `make reset && make seed && make ingest` |
| Eval fails on paraphrases | Hash embeddings weak | Re-check facts; optional `sentence-transformers` |
| LangGraph “state key” errors | Node name clashes with state fields | Keep node names like `run_analytics` |
| Frontend proxy errors | API not on 8000 | Start backend; check Vite proxy |

---

## 7. What is intentionally not validated here

- Databricks Vector Search / Genie / Agent Bricks (no workspace — see `databricks/README.md`)
- Paid cloud LLM providers (no silent external calls)
- Production OIDC / SSO
- Load / latency SLOs on production hardware (no fabricated p95 claims)
- OCR for scanned PDFs (quarantine path `OCR_REQUIRED` only)
- Full browser E2E (Playwright/Cypress) — UI smoke is build + manual checklist

---

## 8. How to refresh the recorded results

After code or seed changes:

```bash
make seed && make ingest
make test
make eval
cd frontend && npm run build
```

Update the “Last recorded result” sections in this file and `docs/build_status.md` only when those commands were actually run.

---

## 9. Traceability to the build spec

| Spec area (§) | Covered by |
|---|---|
| Synthetic data contracts (§3) | seed + `expected_aggregates.json` + pytest |
| Ingestion / quarantine / duplicates (§5) | upload tests + ingest script |
| RAG flow + abstention + citations (§6) | golden set + chat tests |
| Agents / analytics / eligibility (§7) | LangGraph + tool tests + g09–g12 |
| API surface (§8) | FastAPI routes exercised in pytest / manual |
| Evaluation harness (§9) | `golden_questions.jsonl` + `evaluate.py` |
| Security / injection / ACL (§9) | g14, g15, role isolation test |

---

## 10. Quick command card

```bash
make venv && make seed && make ingest
make test          # expect 8 passed
make eval          # expect 26/26 on current golden set (extractive/hash)
make backend-dev   # :8000
make frontend-dev  # :5173
```
