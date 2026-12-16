# Curiosity — System Architecture

## 1. Deployment & Runtime Topology

Curiosity deploys as a unified single-repository full-stack project on **Vercel Services**:
- **Frontend (`frontend/`):** Next.js App Router (TypeScript, Tailwind CSS, Zustand, IndexedDB, KaTeX, Zod).
- **Backend (`backend/`):** Python 3.12 + FastAPI (`main:app`), PyMongo, HTTPX, NumPy, Scikit-learn, Pydantic.
- **Database & Vector Index:** MongoDB Atlas (`curiosity` database + Atlas Vector Search index on `concepts.embedding`).
- **AI Inference & Embeddings:** OpenRouter (`POST /api/v1/chat/completions` with `response_format: json_schema` and `POST /api/v1/embeddings`).

```text
Browser (PWA / Mobile / Desktop)
   |  (HTTP-only Session Cookie: curiosity_sid)
   v
Vercel Edge Routing (vercel.json)
   |---> /api/:path*  ---> FastAPI Service (backend/main.py)
   |                          |---> Session & Abuse Protection (MongoDB)
   |                          |---> Multi-stage ML Recommender (NumPy + Vector Search)
   |                          |---> OpenRouter AI Engine (Generation + Embeddings)
   |                          '---> MongoDB Atlas (12 Collections)
   '---> /(.*)        ---> Next.js App Router (frontend/)
```

## 2. Backend Module Layout (`backend/`)

- `main.py`: FastAPI entrypoint, CORS/origin checks, lifespan/health, router registration.
- `config.py`: Typed environment configuration.
- `database/`: MongoDB Atlas connection pool reuse across serverless invocations, collection helpers, index setup (`scripts/init_db.py`).
- `schemas/`: Versioned Pydantic models for 23 content block primitives, design allowlists, Discover cards, 10-page Knowledge carousels, sessions, preferences, and batched interaction events.
- `security/`: HMAC-signed anonymous session cookies, origin validation, durable MongoDB sliding-window rate limiting, and bounded concurrent generation locks.
- `ai/`:
  - `openrouter.py`: Async HTTPX client with retry, usage logging, and strict `json_schema` support + safe fallback parsing.
  - `prompts.py`: Separate Discover and Knowledge system prompts treating user inputs strictly as untrusted data.
  - `validation.py`: Schema, depth, math/chart bounds, repetition/fingerprint, and untrusted-content sanitization.
  - `embeddings.py`: Cached concept embedding retrieval/generation with model version & dimension tracking.
  - `generation.py`: Rolling Discover batch generation and coherent 10-page Knowledge carousel generation.
- `ml/`:
  - `feature_extraction.py`: Length-normalized active reading time, skip/revisit signals, scroll depth, novelty, difficulty fit.
  - `user_modelling.py`: Short-term (`alpha=0.35`) and long-term (`alpha=0.10`) normalized interest vectors (`u_new = normalize((1 - alpha) * u_old + alpha * feedback * item_embedding)`), conservative negative handling, explicit exclusion filters, cold-start initialization.
  - `retrieval.py`: MongoDB Atlas `$vectorSearch` primary retrieval + bounded exact cosine similarity fallback for small/local datasets.
  - `ranking.py`: Transparent multi-objective ranker + optional Scikit-learn offline-trained model loader (`model_versions`).
  - `diversity.py`: Maximal Marginal Relevance (MMR) style topic diversity and controlled adjacent-concept exploration.
  - `evaluation.py`: Baseline vs. explicit vs. behaviour-adaptive offline evaluation harness.
  - `train_ranker.py`: Offline Scikit-learn training script (LogisticRegression & HistGradientBoostingClassifier comparison with temporal split).

## 3. MongoDB Collections (12)

1. `users`: Anonymous/authenticated identity records (`user_id`, `created_at`, `last_seen_at`).
2. `preferences`: Explicit interests, subject weights, complexity, length, language, personalization toggle.
3. `concepts`: Canonical concept graph (`concept_id`, `name`, `subject`, `description`, `related_concepts`, `difficulty`, `embedding`, `embedding_model`, `embedding_dims`).
4. `content`: Validated Discover posts (`content_id`, `concept_id`, `blocks`, `design`, `fingerprint`, `owner_user_id`, `reusable`).
5. `carousels`: Generated 10-page Knowledge carousels (`carousel_id`, `user_id`, `topic`, `pages[10]`, `created_at`).
6. `interactions`: Individual reading event documents (`event_id` unique for deduplication, `user_id`, `content_id`, `active_ms`, `scroll_depth`, `is_quick_skip`, `is_revisit`).
7. `user_profiles`: Short-term & long-term interest vectors, topic scores, exposure history.
8. `recommendations`: Impression & candidate ranking logs for offline evaluation.
9. `generation_cache`: Fingerprint/concept/preference-keyed reusable content cache.
10. `generation_jobs`: Durable generation & concurrency lock state.
11. `api_usage`: Internal OpenRouter token/latency/status records (never exposed to users).
12. `model_versions`: Trained Scikit-learn ranker artifacts & evaluation metrics.

## 4. Security & Privacy Boundaries

- OpenRouter API key exists exclusively in backend environment variables.
- No raw interaction histories are sent to OpenRouter—only compact preference descriptors (`complexity`, `length`, `language`) and target concept/topic.
- User-provided Knowledge topics and custom interests are sanitized and wrapped as untrusted data fields in prompts.
- Frontend renderer treats all JSON blocks as untrusted data: no `dangerouslySetInnerHTML` for HTML/JS/CSS, code rendered strictly as plain text, KaTeX HTML output sanitized/restricted (`trust: false`), and SVG chart/diagram element counts bounded.
