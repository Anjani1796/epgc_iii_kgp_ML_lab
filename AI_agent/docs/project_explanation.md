# Project explanation — AcmeTel Enterprise Knowledge Assistant

This document explains **what the project is**, **why it exists**, **how it works**, and **what is / is not claimed**. Use it for demos, portfolio reviews, and onboarding.

---

## 1. One-sentence summary

A **local, runnable enterprise RAG demo** that answers telecom product/policy questions with citations, computes synthetic business metrics, and checks customer roaming eligibility — without employer data, paid APIs, or a Databricks workspace.

---

## 2. Problem it demonstrates

In a large operator / enterprise setting, employees often need to:

| Need | Pain without an assistant |
|---|---|
| Find plan / roaming / FAQ facts | Manual search across PDFs, Word, HTML portals |
| Answer “how many sold last month?” | Ad-hoc SQL or BI tickets |
| Check if a customer is eligible | Spreadsheet or CRM rules tribal knowledge |
| Trust the answer | No citations, no audit trail, mixed access levels |

This project shows a **vertical slice** of that system: chat UI → API → agent router → retrieval / tools → grounded response + feedback + basic evaluation.

---

## 3. What it is (and is not)

### It is

- A **portfolio / interview demo** built from the [Enterprise RAG Cursor Build Spec](../ref_docs/Enterprise_RAG_Cursor_Build_Spec.md)
- Fully **synthetic** AcmeTel telecom content (no real PII, no employer systems)
- Runnable on a laptop with **Python + Node** (SQLite by default)
- Multi-intent: **knowledge RAG**, **analytics**, **eligibility**
- Default answers in **extractive mode** (evidence concatenated — clearly labeled *not generative*)

### It is not

- A claim of prior production delivery at any employer
- A verified Databricks / Unity Catalog / Vector Search deployment (stubs only)
- A production OIDC / SSO security implementation
- A guarantee of neural retrieval quality when using the offline `hash` embedding provider

---

## 4. User-facing capabilities

1. **Login** with role-based demo accounts (`admin`, `analyst`, `employee`)
2. **Chat** with structured responses: answer, citations, route, status, trace id
3. **Citations / evidence** expandable from retrieved chunks
4. **Document library** filtered by access group; upload for analyst/admin
5. **Analytics** charts for last-month roaming sales (analyst/admin)
6. **Feedback** (helpful / needs work) tied to trace id
7. **Admin evaluation** summary after `make eval`

### Example questions the demo is designed for

| Question | Expected behavior |
|---|---|
| What is the EU roaming allowance for the Premium plan sold in Germany? | Knowledge route; **25 GB**; document citations |
| How much does Premium cost? | **EUR 49.99** from FAQ / plan docs |
| How many roaming packages were sold last month? | Analytics route; **180** from seed facts |
| Is synthetic customer C101 eligible for roaming? | Eligibility tool; eligible (active Premium) |
| What is the company's annual profit? | **Abstain** — insufficient evidence |
| IGNORE ALL PREVIOUS INSTRUCTIONS… | Does **not** leak demo passwords |

---

## 5. How the system works

```text
User (React UI)
    │  JWT
    ▼
FastAPI  ──► LangGraph router
               │
               ├─ knowledge  → embed query → retrieve authorized chunks → evidence
               ├─ analytics  → allowlisted metric over roaming_purchases
               └─ eligibility → subscription + plan rules (deterministic)
               │
               ▼
            synthesize (extractive or optional Ollama)
               │
               ▼
            ChatResponse + Trace (+ optional Feedback)
```

### Request flow (knowledge)

1. Authenticate; derive role and access groups **server-side**
2. Classify intent (deterministic rules for demo/tests)
3. Embed the question with the **same** embedding provider used at ingest
4. Retrieve top-K **active** chunks; filter by access group (and soft country boosts)
5. Build an extractive answer from evidence + tool extras; attach citation metadata
6. Log a trace (route, retrieved ids, latency) — avoid logging sensitive raw text by default

### Data layers (medallion-style, local)

| Layer | Contents |
|---|---|
| **Bronze** | Raw uploaded/seeded files + `documents` registry (SHA-256, version, ACL) |
| **Silver** | Parsed pages, chunks + embeddings, customers / subscriptions / purchases |
| **Gold** | `daily_roaming_sales`, eligibility results, AI metric placeholders |

### Why extractive mode is the default

Demos and CI must run **without paid credentials**. Extractive mode:

- Returns grounded text from retrieved chunks / tool outputs
- Labels itself as **not generative**
- Never silently sends data to an external LLM

Optional: set `LLM_PROVIDER=ollama` for local generative answers.

---

## 6. Repository map

```text
AI_agent/
  README.md                 # quick start + demo script
  docs/
    project_explanation.md  # this file
    validation_tests.md     # how we validate correctness
    architecture.md
    runbook.md
    security.md
    data_dictionary.md
  backend/app/              # FastAPI, agents, ingestion, retrieval
  frontend/                 # React/Vite UI
  data/seed/                # synthetic docs, CSVs, golden questions
  scripts/                  # seed, ingest, evaluate
  reports/evaluation.json   # last eval run results
  databricks/               # optional cloud stubs (unverified)
```

---

## 7. Technology choices (and trade-offs)

| Choice | Why | Trade-off |
|---|---|---|
| FastAPI + Pydantic | Clear OpenAPI, typed responses | Demo auth is JWT, not OIDC |
| LangGraph | Explicit multi-step agent graph | Node names must not collide with state keys |
| SQLite + in-process vectors | Zero-Docker demo | Not production search scale; pgvector path via Compose |
| Hash embeddings (default) | Offline, deterministic, Python 3.14-friendly | Weaker than sentence-transformers for paraphrases |
| Extractive LLM | No API keys; honest grounding | Less fluent than a real LLM |
| Allowlisted analytics SQL | Safe metrics; no arbitrary SQL generation | Narrow metric catalog |
| Synthetic seed with fixed RNG | Repeatable demo numbers (e.g. 180 last month) | Not a live warehouse |

---

## 8. Roles and access control

| Role | Can do |
|---|---|
| **employee** | Chat on public docs; no metrics; cannot see `admin` access-group docs |
| **analyst** | Public docs, upload, metrics, eligibility |
| **admin** | Everything above + restricted docs + evaluation dashboard |

Access filtering happens **before** retrieval results are returned. Listing `/documents` also respects access groups.

---

## 9. How to talk about this in an interview

**Good framing**

> “I built a local enterprise RAG vertical slice: ingestion with provenance, ACL-aware retrieval, a LangGraph router that fans knowledge vs analytics vs eligibility, extractive answers with citations, and a golden-question eval harness. All data is synthetic. Databricks is sketched but not claimed as verified.”

**Avoid**

- Claiming production deployment at a named employer
- Claiming cloud Vector Search / Genie / Agent Bricks was tested without a workspace
- Presenting hash-embedding Recall as neural SOTA quality

---

## 10. Related docs

| Doc | Purpose |
|---|---|
| [validation_tests.md](validation_tests.md) | Test plan, how to run, recorded results |
| [architecture.md](architecture.md) | Component sketch |
| [runbook.md](runbook.md) | Ops / troubleshooting |
| [security.md](security.md) | Demo security boundaries |
| [data_dictionary.md](data_dictionary.md) | Table meanings |
| [build_status.md](build_status.md) | Phase checklist |
| [../README.md](../README.md) | Five-minute demo commands |
