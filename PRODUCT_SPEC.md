# Curiosity — Product Specification

**Version:** 1.0  
**Tagline:** *Curiosity — Discover something worth knowing.*

## 1. Product Vision

Curiosity is an AI-powered personal knowledge discovery platform built to compete with entertainment-focused scrolling apps for users' leisure time. Rather than passive video feeds or shallow trivia, Curiosity recommends meaningful educational concepts and dynamically synthesizes both the explanation and its visual editorial layout.

Curiosity is **not** a chatbot, courseware LMS, social network, quiz app, or random-facts feed.

## 2. Core Architectural Pillars

1. **Recommendation Engine (Python + NumPy/Scikit-learn + MongoDB Vector Search):** Determines *what* concept the user is likely to find valuable next using explicit interests, adaptive short/long-term vectors, behavioural signals, and topic diversity.
2. **Generative AI Engine (OpenRouter):** Determines *how* to explain the concept or ten-page topic sequence in depth, adhering to strict versioned JSON schemas.
3. **Dynamic Design Engine (Frontend Renderer + Allowlisted Design Tokens):** Determines *how* to visually present the structured content blocks using editorial typography, curated palettes, and native SVG/KaTeX visualizations.

## 3. Application Structure

Curiosity has **exactly three primary sections** accessible from one minimal bottom navigation bar:

| Section | Route | Purpose |
|---|---|---|
| **Discover** | `/discover` | Personalized vertical snap-scrolling knowledge feed |
| **Knowledge** | `/knowledge` | Independent on-demand 10-page horizontal learning carousels |
| **Personalize** | `/personalize` | Transparent interest profile, learning preferences, and privacy controls |

### Reading Interface Chrome
- **Top bar:** Curiosity geometric mark + wordmark at top-left; fullscreen toggle icon at top-right.
- **Viewport:** Full-screen educational content area with dynamic viewport units (`100dvh`) and safe-area padding.
- **Bottom navigation:** Minimal 3-item bar (`Discover`, `Knowledge`, `Personalize`).
- **No** navigation arrows, **no** progress bars, **no** visible page counters, **no** persistent swipe hints, **no** duplicate menus, **no** social counters/buttons, and **no** quizzes.

## 4. Section Specifications

### 4.1 Lightweight Onboarding
- Automatic server-issued anonymous HTTP-only session cookie (`curiosity_sid`).
- First-time visitors select 3+ initial interests (or add custom ones) and enter **Discover** immediately.
- Zero API key prompts, zero account walls, zero token budgets.

### 4.2 Discover (Vertical Feed)
- Native CSS vertical scroll snapping (`scroll-snap-type: y mandatory`).
- One educational concept per viewport screen (`100dvh` minus minimal chrome, or full `100dvh` in fullscreen).
- Nested scrolling: When a concept's explanation exceeds the viewport, inner vertical scrolling completes cleanly before outer vertical snap transitions to the next card.
- Rolling content buffer + cursor pagination + IndexedDB local caching so scrolling feels instant even while new cards generate.
- IntersectionObserver + Page Visibility API track real active reading duration, internal scroll depth, revisits, and quick skips without polling or sending per-scroll network requests.

### 4.3 Knowledge (Independent 10-Page Carousels)
- Initial view: Heading *"What do you want to learn?"*, single topic input, and *Generate* button (plus quick access to previously generated carousels for the session).
- Submission generates **exactly 10 interconnected educational pages** tailored to the subject's natural pedagogical structure (e.g., intuition -> mechanics -> math -> examples, or chronology -> politics -> crisis -> legacy).
- Dedicated full-screen horizontal snap carousel (`scroll-snap-type: x mandatory`).
- Input screen and carousel never render simultaneously; a minimal back/close affordance returns to the topic input while preserving reading position.

### 4.4 Personalize
- View and manage **explicitly selected interests** and **automatically learned interests** (computed from real stored interactions — never fabricated percentages or IQ/attention claims).
- Add custom interests, remove unwanted interests, and set subject weights (*More* / *Neutral* / *Less*).
- Configure explanation complexity (`beginner`, `intermediate`, `advanced`), preferred length (`concise`, `balanced`, `deep`), and language (`en`, `es`, `fr`, `de`, `hi`, `ja`, etc.).
- Toggle behavioural personalization on/off, reset learned interests, or delete all stored reading history and user data.

### 4.5 Fullscreen Reading Mode
- Uses browser Fullscreen API where supported with a full-viewport fixed CSS fallback.
- Hides Curiosity logo, wordmark, header, and bottom navigation.
- Preserves reading position and vertical/horizontal scrolling.
- Tapping the viewport or pressing Escape/F reveals a temporary exit-fullscreen control.

## 5. Wireframe Flow

```text
[First Visit] -> [Onboarding: Pick Initial Interests] -> [Discover (Vertical Snap Feed)]
                                                              |
      +-------------------------------------------------------+------------------------------------------------------+
      |                                                       |                                                      |
[Discover Card]                                        [Knowledge Input]                                       [Personalize]
 - Tap Fullscreen -> Distraction-free View              - Enter Topic -> Generate                               - Explicit Interests (+ / -)
 - Inner Scroll -> Outer Snap Next/Prev                 - 10-Page Horizontal Carousel                           - Learned Interests (from DB)
 - Subtle "More/Less like this" on card options?          (Back returns to Input, position saved)                - Depth / Length / Language
   (kept strictly inside Personalize + card footer)                                                             - Tracking Toggle / Reset / Delete
```

## 6. Non-Negotiable Constraints Checklist
- Mobile-first responsive web app + installable PWA (`manifest.webmanifest` + service worker).
- Python + FastAPI backend, PyMongo + MongoDB Atlas + Vector Search, OpenRouter Chat Completions & Embeddings, Vercel deployment.
- No image generation, no social features, no quizzes, no random trivia, no hardcoded production educational content fallback.
