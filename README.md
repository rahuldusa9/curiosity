# Curiosity

**Curiosity — Discover something worth knowing.**

Curiosity is an AI-powered personal knowledge discovery platform built to replace passive social scrolling with meaningful, bite-sized and deep-dive learning tailored to each user's evolving interests.

Instead of serving static pre-written feeds or acting as a generic chatbot, Curiosity separates intelligence into three independent layers:

1. **Recommendation Engine (`backend/ml/`):** Uses behaviour tracking (active reading time normalized by estimated reading length, scroll depth, revisits, quick skips), short-term (`alpha=0.35`) and long-term (`alpha=0.10`) normalized interest vectors, MongoDB Atlas Vector Search / cosine retrieval, and diversity-aware ranking to decide *what* you should explore next.
2. **Generative AI Engine (`backend/ai/`):** Uses **Groq** (`openai/gpt-oss-120b` and `qwen/qwen3.8-27b` alternating per request with a 5-attempt tryback loop) to synthesize crisp explanations and structured 10-page topic sequences while keeping the last 20 Discover headings out of repeats.
3. **Dynamic Design Engine (`frontend/components/renderer/`):** Interprets AI-generated structured JSON through a safe, allowlisted editorial design system featuring **23 composable block primitives** (headings, comparisons, timelines, KaTeX equations, read-only code, tables, native SVG bar/line/scatter charts, flow/relationship/hierarchy diagrams) and topic-mapped high-contrast color palettes.

---

## Core Features

- **Discover (`/discover`):** Full-screen vertical CSS scroll-snap feed generating 5 concise, plain-English 130–150 word concepts at a time with distinct color palettes per topic, anti-repetition over the last 20 headings, IndexedDB caching, and zero persistent MongoDB storage of generated Discover cards.
- **Knowledge (`/knowledge`):** Independent topic explorer (*"What do you want to learn?"*) that builds an interconnected **10-page horizontal snap carousel** structured specifically to the subject.
- **Personalize (`/personalize`):** Manage explicit interests, set *More / Neutral / Less* subject weights, inspect real interaction-driven learned signals, change complexity/length/language, toggle tracking, or reset/delete stored data.
- **User Accounts & Session Isolation:** Anonymous HTTP-only signed sessions (`curiosity_sid`) plus email/password registration & login (`PBKDF2-HMAC-SHA256`) so every person keeps an isolated ML profile, preferences, and saved carousels.
- **Fullscreen Mode & PWA:** Distraction-free reading mode (Browser Fullscreen API with CSS viewport fallback) and installable PWA manifest + service worker.

---

## Tech Stack

- **Frontend:** Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS, Zustand, Zod, IndexedDB, KaTeX, native SVG visualizations.
- **Backend:** Python 3.12, FastAPI, Pydantic v2, PyMongo, HTTPX, NumPy (plus optional offline Scikit-learn training in `backend/ml/train_ranker.py`).
- **Database:** MongoDB Atlas + Vector Search (`concepts_vector_index`).
- **AI Inference:** Groq Chat Completions API (`https://api.groq.com/openai/v1`).
- **Deployment:** Unified Vercel Services configuration (`vercel.json`).

---

## Project Structure

```text
curiosity/
├── frontend/                  # Next.js App Router, dynamic 23-block renderer, PWA, Vitest & Playwright tests
├── backend/                   # FastAPI API, auth, Groq client, ML pipeline, Pytest suite
├── scripts/init_db.py         # MongoDB Atlas B-tree, TTL, and Vector Search index setup
├── vercel.json                # Unified Vercel Services deployment & /api/* routing
├── .env.example               # Environment variable template
├── PRODUCT_SPEC.md            # Product specification & wireframe flow
├── DESIGN_SYSTEM.md           # Editorial color palettes, typography & block tokens
├── ARCHITECTURE.md            # System architecture & security boundaries
└── EVALUATION.md              # Content, recommendation, latency & UX evaluation criteria
```

---

## How to Run Locally

### Prerequisites
- **Node.js** 20+ (tested on v22)
- **Python** 3.11+ (tested on 3.12)
- A **MongoDB Atlas** cluster URI
- A **Groq API key**

### 1. Clone and Configure Environment

```bash
git clone https://github.com/rahuldusa9/curiosity.git
cd curiosity
```

Copy `.env.example` to `.env` and fill in your credentials:

```env
MONGODB_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
MONGODB_DB=curiosity

GROQ_API_KEY=gsk_your_groq_api_key_here
GROQ_MODELS=openai/gpt-oss-120b,qwen/qwen3.8-27b
GROQ_BASE_URL=https://api.groq.com/openai/v1

SESSION_SECRET=replace-with-at-least-32-bytes-of-random-hex
APP_ORIGIN=http://localhost:3000
ENVIRONMENT=development
BACKEND_URL=http://127.0.0.1:8001
```

> **Security note:** Never expose `GROQ_API_KEY`, `MONGODB_URI`, or `SESSION_SECRET` to frontend environment variables or commit `.env` to Git.

### 2. Start the Python Backend (Terminal 1)

**Windows (PowerShell):**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\uvicorn.exe main:app --host 127.0.0.1 --port 8001
```

**macOS / Linux:**
```bash
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8001
```

### 3. Initialize MongoDB Atlas Indexes (One-time)

**Windows (PowerShell):**
```powershell
.\backend\.venv\Scripts\python.exe .\scripts\init_db.py
```

**macOS / Linux:**
```bash
backend/.venv/bin/python scripts/init_db.py
```

### 4. Build and Start the Next.js Frontend (Terminal 2)

> Note: Next.js evaluates `BACKEND_URL` during `npm run build` to bake local `/api/*` rewrites, so set `BACKEND_URL` for both build and start (or when running `npm run dev`).

**Windows (PowerShell):**
```powershell
cd frontend
npm install
$env:BACKEND_URL='http://127.0.0.1:8001'
npm run build
npm run start -- -p 3000
```

**macOS / Linux:**
```bash
cd frontend
npm install
BACKEND_URL=http://127.0.0.1:8001 npm run build
BACKEND_URL=http://127.0.0.1:8001 npm run start -- -p 3000
```

Open **http://localhost:3000** in your browser.

*(For hot-reloading frontend development instead of production start, run `$env:BACKEND_URL='http://127.0.0.1:8001'; npm run dev`.)*

---

## Running Tests & Offline ML Training

### Backend Tests (Pytest — mocked AI & in-memory repository)
```powershell
cd backend
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\pytest.exe -v
```

### Frontend Typecheck, Lint, Unit Tests & E2E (Playwright)
```powershell
cd frontend
npm run typecheck
npm run lint
npm run test
npx playwright test
```

### Offline Scikit-learn Ranker Training
Once real interaction data accumulates in MongoDB `interactions`:
```powershell
.\backend\.venv\Scripts\python.exe .\backend\ml\train_ranker.py
```

---

## Deploying to Vercel

Curiosity uses **Vercel Services** ([vercel.json](vercel.json)) to deploy both `frontend/` (Next.js) and `backend/` (Python FastAPI `main:app`) inside one project:

1. Import the repository in Vercel.
2. Add all production secrets (`MONGODB_URI`, `MONGODB_DB`, `GROQ_API_KEY`, `GROQ_MODELS`, `GROQ_BASE_URL`, `SESSION_SECRET`, `APP_ORIGIN`, `ENVIRONMENT=production`) in **Vercel Project Settings -> Environment Variables** (leave `BACKEND_URL` unset on Vercel since `vercel.json` handles `/api/:path*` routing).
3. Deploy with `vercel --prod`.
