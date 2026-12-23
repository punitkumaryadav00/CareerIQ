# CareerIQ Deployment Guide

## 1. Database — MongoDB Atlas

1. Create a free M0 (or dedicated) cluster at [MongoDB Atlas](https://www.mongodb.com/cloud/atlas).
2. Create a database user with strong credentials and allow network access from your backend host.
3. Copy your SRV connection string:
   ```text
   mongodb+srv://<user>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
   ```
4. Set `MONGODB_URI` and `MONGODB_DB_NAME=careeriq`. Indexes are created automatically on FastAPI startup.

## 2. Backend — Render (or Docker)

1. Connect your GitHub repository to Render and select `backend/` (or deploy `backend/render.yaml` as a Blueprint).
2. Set production environment variables:
   - `APP_ENV=production`
   - `DEBUG=false`
   - `ALLOW_LOCAL_MONGO_FALLBACK=false`
   - `SEED_DEMO_DATA=false`
   - `JWT_SECRET_KEY` (32+ random characters)
   - `MONGODB_URI` (Atlas SRV URI)
   - `CORS_ORIGINS=https://your-frontend.vercel.app`
   - `EMBEDDING_PROVIDER=auto` (or install `requirements-ml.txt` on a 2GB+ RAM plan for `sentence-transformers`)
   - Optional: `GEMINI_API_KEY` or `OPENAI_API_KEY` and `LLM_PROVIDER=gemini|openai`
3. Verify `GET https://your-api.onrender.com/api/health`.

## 3. Frontend — Vercel (or Cloudflare Pages)

1. Import the GitHub repository in Vercel and set **Root Directory** to `frontend`.
2. Build command: `npm run build` | Output directory: `dist`.
3. Set environment variable:
   - `VITE_API_BASE_URL=https://your-api.onrender.com/api`
4. `frontend/vercel.json` is preconfigured with SPA rewrites and security headers.

## 4. Production Checklist

- Confirm `.env` is ignored by Git (`.gitignore` already excludes it).
- Rotate `JWT_SECRET_KEY` if ever exposed.
- Set `ALLOW_LOCAL_MONGO_FALLBACK=false` and `SEED_DEMO_DATA=false`.
- Configure authorized job ingestion keys (`ADZUNA_APP_ID` / `ADZUNA_APP_KEY`) if using Adzuna.
- Enable HTTPS everywhere and restrict `CORS_ORIGINS` strictly to your frontend origin(s).
