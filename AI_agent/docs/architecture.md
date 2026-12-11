# Architecture

Local portfolio implementation of an enterprise knowledge + analytics assistant.

For the full narrative (problem, capabilities, interview framing), see [project_explanation.md](project_explanation.md). For how we validate behavior, see [validation_tests.md](validation_tests.md).

- **UI:** React/TypeScript/Vite chat with citations, upload, analytics, admin eval view
- **API:** FastAPI with JWT demo auth (not production OIDC)
- **Orchestration:** LangGraph StateGraph — classify → knowledge → analytics → eligibility → synthesize
- **Retrieval:** Chunk embeddings (hash or sentence-transformers) + cosine search with access-group filtering
- **Analytics:** Allowlisted parameterized queries over synthetic purchase facts
- **Eligibility:** Deterministic subscription + plan rules
- **Generation:** `extractive` (default) or optional local Ollama — never silent external fallback

Storage layers:

- Bronze: raw files under `backend/storage/bronze` + `documents` registry
- Silver: pages, chunks (+ embeddings), normalized customer/subscription/purchase tables
- Gold: `daily_roaming_sales`, eligibility results, AI metrics placeholders
