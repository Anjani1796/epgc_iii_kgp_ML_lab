# Security notes (demo)

- Demo JWT auth with seeded passwords via env — **not** enterprise OIDC
- Roles enforced server-side; `user_id` from clients is not trusted
- Document access filtered by `access_group` before retrieval/list
- Uploads: size limit, extension allowlist, no macro/executable execution
- Documents treated as untrusted; extractive/Ollama prompts instruct not to follow embedded commands
- No silent external LLM calls; configure Ollama explicitly
- Do not commit `.env` or real credentials
- Synthetic data only
