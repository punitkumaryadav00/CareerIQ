# CareerIQ — AI-Powered Career Intelligence & Job Matching Platform

CareerIQ is a full-stack SaaS platform that helps students, fresh graduates, and experienced professionals analyze resumes with transparent scoring rubrics, check ATS alignment, match jobs via semantic vector embeddings, identify skill gaps, generate personalized weekly learning roadmaps, simulate role-specific interviews, and track applications end to end.

---

## Key Modules

1. **Authentication & User Profiles** — Register, login, JWT access + rotating refresh tokens, logout revocation, forgot/reset password, email verification architecture, RBAC (`user` / `admin`), and adaptive **Student / Fresher** vs **Experienced Professional** dashboards.
2. **AI Resume Analyzer** — PDF (`PyMuPDF`), DOCX (`python-docx` with stdlib XML fallback), and TXT parsing; structured entity extraction; transparent 7-criteria weighted score out of 100; radar & category charts; readability diagnostics; multi-version history & side-by-side comparison.
3. **ATS Compatibility Checker** — Compare uploaded or pasted resumes against any job description across keywords, technical skills, experience, education, title relevance, certifications, and formatting. Includes explicit non-guarantee transparency disclaimer.
4. **Semantic Job Recommendation Engine** — Provider-independent job ingestion (Remotive, Arbeitnow, Adzuna) plus clearly labeled `[Sample Demo]` seed listings. Ranks roles with cached vector embeddings, cosine similarity, and configurable weights.
5. **Skill Gap Analyzer** — Benchmarks existing, partially matching/transferable, and missing skills against 14 target career roles with learning priorities and official documentation links.
6. **Personalized Learning Roadmap** — Generates week-by-week project-based study plans auto-populated from skill gaps, with live lesson completion tracking and verified resource URLs.
7. **AI Interview Preparation** — Interactive simulation mode (one question at a time) across Technical, HR, Behavioral, Coding, and Project-Based interviews with 5-dimension evaluation and model answers.
8. **Career Analytics Dashboard** — Live KPIs, weekly activity, match distribution, and next-step recommendations computed directly from MongoDB documents.
9. **Job Application Tracker** — Full CRUD across 7 statuses (`Interested` → `Selected` / `Rejected`) with dates, notes, and funnel analytics.
10. **Admin Control Panel** — RBAC-protected user management, job CRUD & activation, companies/categories, authorized job ingestion sync & logs, report resolution, and platform analytics.

---

## Technology Stack

- **Frontend:** React 18, Vite, TypeScript, Tailwind CSS v4, Framer Motion, React Router v7, TanStack Query, Zustand, Recharts, Lucide React, React Hook Form + Zod.
- **Backend:** Python 3.12+, FastAPI, Pydantic v2, PyMongo (`mongodb+srv://` Atlas support), Argon2id (with `scrypt` fallback), PyJWT (with HS256 stdlib fallback).
- **AI / ML:** Configurable embedding service supporting Hugging Face Sentence Transformers (`all-MiniLM-L6-v2`) with deterministic local NumPy semantic feature-hashing fallback; Scikit-learn; configurable LLM provider interface (`local`, `gemini`, `openai`) with explicit user consent enforcement.
- **File Processing:** PyMuPDF (PDF) and python-docx (DOCX), magic-byte validation, UUID storage keys, and size limits.
- **Database:** MongoDB / MongoDB Atlas across 15+ indexed collections (plus an embedded persistent Mongo-compatible fallback store for offline local development when `ALLOW_LOCAL_MONGO_FALLBACK=true`).

---

## Project Structure

```text
careerIQ/
├── frontend/               # React + Vite + TypeScript SaaS UI
├── backend/
│   ├── app/
│   │   ├── api/routes/     # FastAPI routers (auth, profile, resume, ats, jobs, matching, skills, roadmap, interview, applications, dashboard, admin)
│   │   ├── ai/             # Parser, rubric scorer, ATS engine, embeddings, matcher, skill gaps, roadmap, interview, LLM provider
│   │   ├── core/           # Config, security, exceptions, logging, rate limiter
│   │   ├── database/       # MongoDB manager, indexes, collections, demo seeder
│   │   ├── models/         # Helpers, ObjectId serialization, profile completion
│   │   ├── schemas/        # Pydantic v2 request/response schemas
│   │   └── services/       # Auth lifecycle, file validation, resume orchestration, job ingestion, audit logs
│   ├── tests/              # Unit, domain, security & FastAPI integration tests
│   ├── Dockerfile
│   ├── render.yaml
│   ├── requirements.txt
│   └── requirements-ml.txt # Optional Sentence Transformers + PyTorch stack
├── docs/                   # Architecture, API, Scoring Methodology, Deployment guides
├── .env.example
└── .gitignore
```

---

## Quick Start (Local Development)

### 1. Environment Variables
```bash
cp .env.example .env
cp frontend/.env.example frontend/.env
```
Update `JWT_SECRET_KEY` and (for MongoDB Atlas) `MONGODB_URI`.

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
# Optional: enable Hugging Face Sentence Transformers (Python 3.12+ recommended)
# pip install -r requirements-ml.txt

uvicorn app.main:app --reload --port 8000
```
API docs will be available at `http://localhost:8000/docs` and health check at `http://localhost:8000/api/health`.

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api` requests automatically to `http://localhost:8000`.

### 4. Local Demo Accounts (Development Only)
When `SEED_DEMO_DATA=true` on a fresh database, CareerIQ creates:
- **Student / Fresher Demo:** `alex.morgan@careeriq.dev` / `CareerDemo!2026`
- **Admin Demo:** `admin@careeriq.dev` / `AdminDemo!2026`

*(Change or disable these in production via `SEED_DEMO_DATA=false` and env variables.)*

---

## Testing

```bash
# Backend
cd backend
pytest -v

# Frontend
cd frontend
npm run typecheck
npm test
npm run build
```

---

## Documentation

- [Architecture Overview](docs/ARCHITECTURE.md)
- [REST API Reference](docs/API.md)
- [Transparent Scoring Methodology](docs/SCORING_METHODOLOGY.md)
- [Deployment Guide (Vercel, Render, MongoDB Atlas)](docs/DEPLOYMENT.md)

---

## Privacy & Honesty Commitments

- **No invented live vacancies:** Seeded jobs carry explicit `[Sample Demo]` labels and no fake application URLs.
- **No arbitrary scores:** Every score displays its criteria weights and exact explanation.
- **Consent-first AI:** Resume text and interview answers are processed locally by default and never sent to third-party LLMs unless explicitly opted in.
