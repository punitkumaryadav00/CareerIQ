# CareerIQ System Architecture

```text
┌─────────────────────────────────────────────────────────────────┐
│                    React 18 + Vite + TypeScript                 │
│  Tailwind v4 • Framer Motion • TanStack Query • Zustand • RHF  │
└───────────────────────────────┬─────────────────────────────────┘
                                │ HTTPS / REST JSON + Bearer JWT
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                         FastAPI Backend                         │
│  CORS • Rate Limiting • Security Headers • Error Standardization│
│                                                                 │
│  Routes: auth | profile | resume | ats | jobs | matching        │
│          skills | roadmap | interview | applications | admin    │
└───────┬──────────────────────────┬──────────────────────────────┘
        │                          │
        ▼                          ▼
┌──────────────────────┐  ┌───────────────────────────────────────┐
│   MongoDB / Atlas    │  │           AI / NLP Services           │
│  21 collections +    │  │  • Resume Parser (PyMuPDF/docx XML)   │
│  unique/query idx    │  │  • Transparent Rubric & ATS Scorers   │
│  (dev local store    │  │  • Embedding Engine:                  │
│   fallback optional) │  │     - sentence-transformers (MiniLM)  │
│                      │  │     - deterministic local semantic    │
│  Cached vectors:     │  │  • Weighted Cosine Similarity Matcher │
│  • job_embeddings    │  │  • Skill Gap & Roadmap Generators     │
│  • user_embeddings   │  │  • LLM Interface (consent-gated)      │
└──────────────────────┘  └───────────────────────────────────────┘
```

## Database Collections

- `users` (unique index on `email`, role/active index)
- `auth_tokens` (hashed refresh, password reset, and email verification tokens; rotated on refresh)
- `resumes` & `resume_analyses` (multi-version uploads owned by `user_id`)
- `ats_analyses` (historical ATS comparison runs)
- `jobs`, `companies`, `job_categories`, `ingestion_runs` (provider-independent ingestion)
- `job_embeddings`, `user_embeddings` (content-hash-cached vectors keyed by `(entity_id, model_name)`)
- `job_matches` (precomputed per-user semantic match breakdowns)
- `skill_gaps`, `learning_roadmaps` (persisted gaps and lesson completion state)
- `interview_sessions`, `interview_questions` (simulation mode history and rubric evaluations)
- `applications`, `saved_jobs`, `notifications`, `reports`, `admin_logs`

## Security Architecture

- Passwords hashed with **Argon2id** (`argon2-cffi`), falling back to memory-hard **scrypt** if Argon2 C bindings are absent.
- Short-lived JWT access tokens (`30 min`) + rotating refresh tokens (`7 days`) stored as SHA-256 hashes server-side.
- File uploads validated by extension whitelist, size limit, magic-byte signatures (`%PDF-`, `PK\x03\x04`), sanitized filename, UUID storage key, and path-traversal guards.
- Strict ownership checks (`user_id` filter) on all private resources so users can never read or delete another user's resumes, applications, roadmaps, or interviews.
- Sliding-window per-IP rate limiting middleware and strict security response headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
- External LLM calls require BOTH server configuration AND explicit user opt-in consent (`external_ai_consent`).
