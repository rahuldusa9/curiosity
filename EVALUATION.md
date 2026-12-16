# Curiosity — Evaluation Framework

Curiosity evaluates system performance across four dimensions without using user-facing quizzes or fabricated benchmarks.

## 1. Content Quality
- **Schema & Structural Integrity:** Verified programmatically by `backend/ai/validation.py` (`GeneratedDiscoverPayload`, `GeneratedCarouselPayload`) and frontend Zod schemas (`frontend/schemas/content.ts`).
- **Safety & Determinism:** Rejects active script patterns, non-finite chart points, mismatched table dimensions, invalid diagram node references, duplicate carousel page titles, and shallow explanations (< 35 words on Discover, < 25 words per Knowledge page).

## 2. Recommendation Quality
Implemented in `backend/ml/evaluation.py`:
- Compares three strategies on controlled scenarios:
  1. `non_personalized_baseline`: Unranked taxonomy ordering.
  2. `explicit_interest`: Explicit subject weights without behavioural vectors.
  3. `behaviour_adaptive_semantic`: Full short-term (`alpha=0.35`) and long-term (`alpha=0.10`) adaptive embedding vectors + MMR cross-subject diversity.
- Tracks **Relevant@K**, **Subject Diversity**, and **Repetition Rate**.
- Offline Scikit-learn ranker (`backend/ml/train_ranker.py`) evaluates `LogisticRegression` vs. `HistGradientBoostingClassifier` using a strict temporal train/validation split (`ROC-AUC`) on real recorded interactions only.

## 3. System Efficiency
- Internal token usage (`prompt_tokens`, `completion_tokens`, `total_tokens`) and generation `latency_ms` are logged to MongoDB `api_usage` for every OpenRouter call.
- Separation of concern: recommendation ranking runs purely on NumPy + MongoDB Vector Search without invoking the LLM on scroll events.
- Frontend caches validated cards and carousels in IndexedDB (`curiosity_cache_v1`).

## 4. User Experience
Verified via Playwright across Desktop (`Desktop Chrome`) and Mobile (`Pixel 7`) viewports:
- Native CSS vertical scroll-snap in Discover (`100dvh`) and horizontal scroll-snap in Knowledge.
- Nested overflow scrolling without losing snap alignment.
- Fullscreen distraction-free toggle and reading position preservation across navigation transitions.
