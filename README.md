# Curiosity

**Curiosity — Discover something worth knowing.**

Curiosity is an AI-powered personal knowledge discovery platform built to compete with entertainment-focused scrolling platforms for leisure time. It pairs personalized ML recommendations, fast Groq inference (`openai/gpt-oss-120b` & `qwen/qwen3.8-27b` with a 5-attempt alternating tryback loop), and a topic-driven editorial design engine.

## Architecture Overview

- **Frontend (`frontend/`):** Next.js App Router, TypeScript, Tailwind CSS, Zustand, IndexedDB, KaTeX, native SVG charts/diagrams, Zod.
- **Backend (`backend/`):** Python 3.12, FastAPI, Pydantic v2, PyMongo, HTTPX, NumPy (plus optional offline Scikit-learn trainer in `backend/ml/train_ranker.py`).
- **Database & Vector Index:** MongoDB Atlas (`users`, `preferences`, `concepts`, `carousels`, `interactions`, `user_profiles`, `recommendations`, `generation_cache`, `generation_jobs`, `api_usage`, `model_versions`, plus `$vectorSearch` on `concepts.embedding`).
- **Generative AI:** Groq Chat Completions API (`https://api.groq.com/openai/v1`).
- **Deployment:** Unified single-repository Vercel Services (`vercel.json`).

For detailed specifications see:
- [PRODUCT_SPEC.md](PRODUCT_SPEC.md)
- [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md)
- [ARCHITECTURE.md](ARCHITECTURE.md)
- [EVALUATION.md](EVALUATION.md)

## Required Environment Variables

Configure these variables in your root `.env` (for local development) and in **Vercel Project Settings -> Environment Variables** (for production):

```env
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
MONGODB_DB=curiosity

GROQ_API_KEY=<your-groq-api-key>
GROQ_MODELS=openai/gpt-oss-120b,qwen/qwen3.8-27b
GROQ_BASE_URL=https://api.groq.com/openai/v1

SESSION_SECRET=<32+ bytes random hex secret>
APP_ORIGIN=https://your-app.vercel.app
ENVIRONMENT=production
```

For local development set `APP_ORIGIN=http://localhost:3000`, `ENVIRONMENT=development`, and `BACKEND_URL=http://127.0.0.1:8001` (or `8000`).

> **Security note:** `GROQ_API_KEY`, `MONGODB_URI`, and `SESSION_SECRET` are strictly backend-only environment variables and are never exposed to the browser or committed to Git.

## Local Development

### 1. Backend (Python + FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\uvicorn.exe main:app --host 127.0.0.1 --port 8001
```

### 2. Initialize MongoDB Atlas Indexes & Vector Search Index

```powershell
.\backend\.venv\Scripts\python.exe .\scripts\init_db.py
```

### 3. Frontend (Next.js)

```powershell
cd frontend
npm install
$env:BACKEND_URL='http://127.0.0.1:8001'
npm run build
npm run start -- -p 3000
```

Visit `http://localhost:3000`.

## Automated Testing & Verification

### Backend Tests (Pytest — mocked AI & in-memory repository)
```powershell
cd backend
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\pytest.exe -v
```

### Frontend Unit Tests, Typecheck, Lint & Production Build
```powershell
cd frontend
npm run typecheck
npm run lint
npm run test
npm run build
```

### End-to-End Tests (Playwright)
```powershell
cd frontend
npx playwright test
```

### Offline Scikit-learn Ranker Training
Once real interaction data has accumulated in MongoDB `interactions`:
```powershell
.\backend\.venv\Scripts\python.exe .\backend\ml\train_ranker.py
```

## Vercel Deployment

Curiosity deploys as a single unified project using **Vercel Services** ([vercel.json](vercel.json)):
- `frontend/` builds with Next.js (`framework: "nextjs"`).
- `backend/` deploys as Python FastAPI (`entrypoint: "main:app"`).
- `/api/:path*` routes internally to the Python `backend` service; all other routes fall through to `frontend`.
- Offline ML packages (`scikit-learn` / `scipy`) are excluded from `backend/requirements.txt` so the Vercel Python serverless package remains lightweight.

Set the production environment variables in Vercel Project Settings and deploy:

```bash
vercel --prod
```
