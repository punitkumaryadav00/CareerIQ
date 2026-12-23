# CareerIQ API Reference

Base URL: `/api` (Interactive OpenAPI docs available at `/docs` when running the server.)

All responses follow a standardized envelope:
```json
{ "success": true, "message": "...", "data": { ... } }
```
Errors return:
```json
{ "success": false, "error": { "code": "ERROR_CODE", "message": "...", "details": {} } }
```

## Health
- `GET /api/health` — Service status, DB mode, embedding backend, LLM status, password hasher.

## Authentication
- `POST /api/auth/register` — Create user account (`full_name`, `email`, `password`, `user_category`).
- `POST /api/auth/login` — Authenticate and receive JWT access + refresh tokens.
- `POST /api/auth/refresh` — Rotate refresh token and issue a fresh token pair.
- `POST /api/auth/logout` — Revoke refresh token(s).
- `POST /api/auth/forgot-password` — Generate SHA-256-hashed password reset token.
- `POST /api/auth/reset-password` — Update password and revoke active sessions.
- `POST /api/auth/verify-email` — Confirm email verification token.
- `GET /api/auth/me` — Fetch authenticated user with live `profile_completion`.

## Profile & Notifications
- `GET /api/profile` / `PATCH /api/profile`
- `GET /api/notifications` / `PATCH /api/notifications/{id}/read` / `PATCH /api/notifications/read-all`

## Resume & ATS
- `POST /api/resume/upload` — Multipart upload (`.pdf`, `.docx`, `.txt`, max 5 MB). Auto-parses and scores.
- `GET /api/resume` / `GET /api/resume/{id}` / `DELETE /api/resume/{id}`
- `POST /api/resume/{id}/analyze` — Re-analyze against any target role.
- `POST /api/resume/compare` — Compare two resume versions (score delta, added/removed skills).
- `POST /api/ats/analyze` / `GET /api/ats/history`

## Jobs & Semantic Matching
- `GET /api/jobs` — Search & filter (`q`, `role`, `location`, `work_mode`, `job_type`, `category`, `technology`, `company`, `min_salary`, `max_experience`, `remote_only`, `page`, `page_size`).
- `GET /api/jobs/recommended` — Personalized semantic ranking using cached embeddings.
- `GET /api/jobs/saved` / `GET /api/jobs/{id}` / `POST /api/jobs/{id}/save`
- `POST /api/matching/analyze` — Custom-weighted matching for one job or all active jobs.
- `GET /api/matching/recommendations`

## Career Development
- `GET /api/skills/roles` / `POST /api/skills/gap-analysis` / `GET /api/skills/history`
- `POST /api/roadmap/generate` / `GET /api/roadmap` / `PATCH /api/roadmap/{id}/progress` / `DELETE /api/roadmap/{id}`
- `POST /api/interview/start` / `POST /api/interview/answer` / `GET /api/interview/history`

## Application Tracker & Dashboard
- `POST /api/applications` / `GET /api/applications` / `PATCH /api/applications/{id}` / `DELETE /api/applications/{id}`
- `GET /api/dashboard/overview` / `GET /api/dashboard/analytics`

## Admin (RBAC Protected: `role == "admin"`)
- `GET /api/admin/analytics`
- `GET /api/admin/users` / `PATCH /api/admin/users/{id}`
- `GET /api/admin/jobs` / `POST /api/admin/jobs` / `PATCH /api/admin/jobs/{id}` / `DELETE /api/admin/jobs/{id}`
- `GET /api/admin/companies` / `POST /api/admin/companies`
- `GET /api/admin/categories` / `POST /api/admin/categories`
- `GET /api/admin/ingestion-runs` / `POST /api/admin/jobs/sync`
- `GET /api/admin/reports` / `PATCH /api/admin/reports/{id}/resolve`
