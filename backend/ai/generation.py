from __future__ import annotations

import hashlib
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from ai.embeddings import EmbeddingService
from ai.openrouter import OpenRouterClient
from ai.prompts import (
    KNOWLEDGE_SYSTEM_PROMPT,
    build_discover_cards_prompt,
    build_knowledge_user_prompt,
)
from ai.validation import (
    ContentQualityError,
    UNSAFE_PATTERN,
    compute_fingerprint,
    estimate_read_seconds,
    validate_carousel_payload,
)
from config import Settings, get_settings
from database.repositories import CuriosityRepository
from schemas.blocks import DesignSpec, HeadingBlock, ParagraphBlock
from schemas.content import (
    DiscoverCard,
    GeneratedCarouselPayload,
    KnowledgeCarousel,
)

logger = logging.getLogger(__name__)

_PALETTE_ROTATION = (
    "indigo_lavender",
    "sage_forest",
    "amber_umber",
    "deep_teal_mint",
    "burgundy_cream",
    "midnight_navy",
    "ivory_forest",
    "graphite_cyan",
    "ivory_charcoal",
)

_TOPIC_PALETTE_KEYWORDS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("physics", "space", "astronomy", "cosmos", "quantum", "gravity"), "midnight_navy"),
    (("computer", "software", "engineering", "system", "code", "hardware"), "graphite_cyan"),
    (("artificial intelligence", "ai", "machine learning", "robot", "tech", "algorithm"), "indigo_lavender"),
    (("biology", "nature", "health", "medicine", "body", "earth", "ecology"), "sage_forest"),
    (("history", "ancient", "war", "civilization", "culture", "empire"), "amber_umber"),
    (("psychology", "mind", "brain", "habit", "philosophy", "behavior", "ethics"), "burgundy_cream"),
    (("economics", "money", "finance", "business", "market", "trade"), "deep_teal_mint"),
    (("math", "mathematics", "statistics", "probability", "geometry", "logic"), "ivory_forest"),
)


def resolve_palette_for_topic(category: str, fallback_index: int = 0) -> str:
    lowered = category.strip().lower()
    for keywords, palette in _TOPIC_PALETTE_KEYWORDS:
        if any(kw in lowered for kw in keywords):
            return palette
    digest = sum(ord(ch) for ch in lowered) + fallback_index
    return _PALETTE_ROTATION[digest % len(_PALETTE_ROTATION)]


def _slugify_concept(name: str) -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else "_" for ch in name).strip("_")
    while "__" in cleaned:
        cleaned = cleaned.replace("__", "_")
    return cleaned[:96] or f"concept_{uuid.uuid4().hex[:8]}"


_ALLOWED_PALETTES = set(_PALETTE_ROTATION)
_ALLOWED_COMPOSITIONS = {
    "editorial",
    "split_feature",
    "comparison_board",
    "data_brief",
    "chronicle",
    "theorem_sheet",
    "concept_grid",
}
_ALLOWED_SCALES = {"display", "large", "medium", "small"}
_ALLOWED_DENSITIES = {"airy", "balanced", "compact"}
_ALLOWED_EMPHASIS = {"restrained", "editorial", "vivid"}


def _normalize_carousel_payload(
    raw: dict[str, Any],
    *,
    topic: str,
    difficulty: str,
) -> dict[str, Any]:
    """Coerce benign structural slips from open-weight models into strict carousel schema before validation."""
    pages_in = raw.get("pages")
    if not isinstance(pages_in, list):
        return raw

    subject = str(raw.get("subject") or "General").strip()[:80] or "General"
    diff = str(raw.get("difficulty") or difficulty).strip().lower()
    if diff not in ("beginner", "intermediate", "advanced"):
        diff = difficulty

    normalized_pages: list[dict[str, Any]] = []
    for idx, page in enumerate(pages_in):
        if not isinstance(page, dict):
            continue
        title = str(page.get("page_title") or page.get("title") or f"Part {idx + 1}").strip()[:140]
        role = str(page.get("pedagogical_role") or page.get("role") or f"Section {idx + 1}").strip()[:80]

        raw_design = page.get("design")
        default_palette = resolve_palette_for_topic(subject, idx)
        if isinstance(raw_design, dict):
            palette = raw_design.get("palette") if raw_design.get("palette") in _ALLOWED_PALETTES else default_palette
            composition = raw_design.get("composition") if raw_design.get("composition") in _ALLOWED_COMPOSITIONS else "editorial"
            heading_scale = raw_design.get("heading_scale") if raw_design.get("heading_scale") in _ALLOWED_SCALES else "medium"
            density = raw_design.get("density") if raw_design.get("density") in _ALLOWED_DENSITIES else "balanced"
            accent_emphasis = raw_design.get("accent_emphasis") if raw_design.get("accent_emphasis") in _ALLOWED_EMPHASIS else "editorial"
        else:
            palette = default_palette
            composition = "editorial"
            heading_scale = "medium"
            density = "balanced"
            accent_emphasis = "editorial"

        norm_blocks: list[dict[str, Any]] = []
        raw_blocks = page.get("blocks") if isinstance(page.get("blocks"), list) else []
        for b in raw_blocks:
            if not isinstance(b, dict):
                continue
            btype = str(b.get("type") or "").strip().lower()
            text_val = str(b.get("text") or b.get("content") or b.get("description") or "").strip()

            if btype in ("heading", "subheading", "paragraph", "highlight"):
                if text_val:
                    nb: dict[str, Any] = {"type": btype, "text": text_val[:1600]}
                    if btype == "highlight" and b.get("label"):
                        nb["label"] = str(b["label"])[:60]
                    norm_blocks.append(nb)
            elif btype in ("text", "body", "explanation", "intro"):
                if text_val:
                    norm_blocks.append({"type": "paragraph", "text": text_val[:1600]})
            elif btype in ("key_concept", "quote", "insight", "myth_buster", "callout"):
                if text_val:
                    norm_blocks.append(
                        {"type": "highlight", "text": text_val[:500], "label": btype.replace("_", " ").title()[:60]}
                    )
            elif btype in ("analogy", "example"):
                body_val = str(b.get("body") or text_val).strip()
                if body_val:
                    norm_blocks.append(
                        {
                            "type": "example",
                            "title": str(b.get("title") or "Everyday example")[:120],
                            "body": body_val[:900],
                        }
                    )
            elif btype in ("summary", "closing_thought", "takeaway"):
                if text_val:
                    norm_blocks.append(
                        {
                            "type": "summary",
                            "title": str(b.get("title") or "Takeaway")[:80],
                            "text": text_val[:500],
                        }
                    )
            elif btype in ("step_list", "ordered_list", "unordered_list"):
                items = b.get("items") or b.get("steps")
                if isinstance(items, list) and items:
                    clean_items = [str(x).strip()[:400] for x in items if str(x).strip()][:10]
                    if clean_items:
                        norm_blocks.append(
                            {
                                "type": "ordered_list" if btype != "unordered_list" else "unordered_list",
                                "items": clean_items,
                            }
                        )
            elif btype == "comparison" and not b.get("columns") and text_val:
                norm_blocks.append({"type": "highlight", "text": text_val[:500], "label": "Comparison"})
            else:
                norm_blocks.append(b)

        if not any(blk.get("type") == "heading" for blk in norm_blocks):
            norm_blocks.insert(0, {"type": "heading", "text": title[:160]})
        if len(norm_blocks) < 2:
            norm_blocks.append({"type": "paragraph", "text": f"{title}: {role}."})

        normalized_pages.append(
            {
                "page_title": title,
                "pedagogical_role": role,
                "design": {
                    "palette": palette,
                    "composition": composition,
                    "heading_scale": heading_scale,
                    "density": density,
                    "accent_emphasis": accent_emphasis,
                },
                "blocks": norm_blocks[:10],
            }
        )

    return {
        "schema_version": 1,
        "type": "carousel",
        "topic": str(raw.get("topic") or topic).strip()[:180],
        "subject": subject,
        "difficulty": diff,
        "pages": normalized_pages,
    }


class GenerationService:
    """Orchestrates ephemeral Discover batch generation and 10-page Knowledge carousels."""

    def __init__(
        self,
        repo: CuriosityRepository,
        client: OpenRouterClient | None = None,
        embeddings: EmbeddingService | None = None,
        settings: Settings | None = None,
    ):
        self.repo = repo
        self.settings = settings or get_settings()
        self.client = client or OpenRouterClient(self.settings)
        self.embeddings = embeddings or EmbeddingService(repo, self.client, self.settings)

    async def generate_discover_batch(
        self,
        *,
        concepts: list[dict[str, Any]],
        user_id: str,
        difficulty: str,
        preferred_length: str,
        language: str,
        excluded_content_ids: list[str],
        palette_offset: int = 0,
        avoid_topics: list[str] | None = None,
    ) -> list[tuple[DiscoverCard, bool]]:
        """
        Generate 5 crisp Hook + Deep-Dive Discover cards via AI without persisting generated
        content to MongoDB. Passes the last 20 headings (`avoid_topics`) to prevent repeats.
        """
        seen_ids = set(excluded_content_ids)
        categories = list(
            dict.fromkeys(str(c.get("subject", "Science")) for c in concepts if c.get("subject"))
        )
        if not categories:
            categories = ["Physics", "History", "Biology", "Technology", "Economics"]

        prompt_text = build_discover_cards_prompt(
            categories,
            avoid_topics=avoid_topics,
            difficulty=difficulty,
            language=language,
        )
        cards_schema = {
            "type": "object",
            "properties": {
                "cards": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "category": {"type": "string"},
                            "text": {"type": "string"},
                            "subtext": {"type": "string"},
                        },
                        "required": ["id", "category", "text", "subtext"],
                        "additionalProperties": False,
                    },
                }
            },
            "required": ["cards"],
            "additionalProperties": False,
        }

        raw_cards: list[dict[str, str]] = []
        completion = await self.client.generate_structured_json(
            system_prompt=(
                "You are an expert educator and masterful storyteller. "
                'Return valid JSON ONLY matching {"cards": [{"id", "category", "text", "subtext"}]}.'
            ),
            user_prompt=prompt_text,
            schema_name="curiosity_discover_cards",
            json_schema=cards_schema,
        )
        used_model = completion.model
        await self.repo.log_api_usage(
            {
                "user_id": user_id,
                "kind": "discover_generation",
                "model": completion.model,
                "prompt_tokens": completion.prompt_tokens,
                "completion_tokens": completion.completion_tokens,
                "total_tokens": completion.total_tokens,
                "latency_ms": completion.latency_ms,
                "status": "ok",
            }
        )
        candidate_cards = completion.content_json.get("cards")
        if isinstance(candidate_cards, list):
            for item in candidate_cards:
                if isinstance(item, dict) and item.get("text") and item.get("subtext"):
                    raw_cards.append(
                        {
                            "category": str(item.get("category") or categories[0]),
                            "text": str(item["text"]).strip(),
                            "subtext": str(item["subtext"]).strip(),
                        }
                    )

        if not raw_cards:
            raise ContentQualityError("AI did not return valid Discover cards.")

        return await self._hydrate_discover_cards(
            raw_cards=raw_cards,
            categories=categories,
            difficulty=difficulty,
            language=language,
            used_model=used_model,
            seen_ids=seen_ids,
            palette_offset=palette_offset,
            avoid_topics=avoid_topics,
        )

    async def _hydrate_discover_cards(
        self,
        *,
        raw_cards: list[dict[str, str]],
        categories: list[str],
        difficulty: str,
        language: str,
        used_model: str,
        seen_ids: set[str],
        palette_offset: int,
        avoid_topics: list[str] | None,
    ) -> list[tuple[DiscoverCard, bool]]:
        avoid_lower = {t.strip().lower() for t in (avoid_topics or []) if t.strip()}
        results: list[tuple[DiscoverCard, bool]] = []

        for idx, item in enumerate(raw_cards[:5]):
            hook = item["text"][:150].strip()
            subtext = item["subtext"][:1150].strip()
            category = item["category"][:60].strip() or categories[idx % len(categories)]
            if UNSAFE_PATTERN.search(hook) or UNSAFE_PATTERN.search(subtext):
                continue
            if len(hook) < 5 or len(subtext.split()) < 85:
                continue
            if hook.lower() in avoid_lower:
                continue

            blocks = [
                HeadingBlock(type="heading", text=hook),
                ParagraphBlock(type="paragraph", text=subtext),
            ]
            words = len(hook.split()) + len(subtext.split())
            read_secs = estimate_read_seconds(words, blocks)
            fp = compute_fingerprint([hook, category, language, subtext])
            content_id = f"cnt_{fp[:16]}"
            if content_id in seen_ids:
                continue
            seen_ids.add(content_id)
            avoid_lower.add(hook.lower())

            concept_id = _slugify_concept(hook[:60])
            palette_id = resolve_palette_for_topic(category, palette_offset + idx)
            design = DesignSpec(
                palette=palette_id,  # type: ignore[arg-type]
                composition="editorial",
                heading_scale="large" if len(hook) <= 85 else "medium",
                density="compact",
                accent_emphasis="editorial",
            )

            card = DiscoverCard(
                content_id=content_id,
                concept_id=concept_id,
                concept=hook,
                subject=category,
                difficulty=difficulty,  # type: ignore[arg-type]
                language=language,
                summary_blurb=subtext[:280],
                design=design,
                blocks=blocks,
                related_concepts=[category],
                word_count=words,
                estimated_read_seconds=read_secs,
                generation_model=used_model,
                created_at=datetime.now(timezone.utc),
            )
            results.append((card, False))

        if not results:
            raise ContentQualityError("Generated Discover cards failed safety or depth validation.")

        return results

    async def generate_knowledge_carousel(
        self,
        *,
        topic: str,
        user_id: str,
        difficulty: str,
        preferred_length: str,
        language: str,
    ) -> KnowledgeCarousel:
        cache_hash = hashlib.sha256(
            f"{topic.strip().lower()}|{difficulty}|{preferred_length}|{language}".encode("utf-8")
        ).hexdigest()[:24]
        cache_key = f"carousel:{cache_hash}"

        cached = await self.repo.get_cached_generation(cache_key)
        if cached and isinstance(cached.get("value"), dict):
            carousel_data = {
                **cached["value"],
                "carousel_id": f"car_{uuid.uuid4().hex[:14]}",
            }
            carousel = KnowledgeCarousel.model_validate(carousel_data)
            persist_doc = carousel.model_dump(mode="python")
            persist_doc["user_id"] = user_id
            await self.repo.save_carousel(persist_doc)
            return carousel

        schema = GeneratedCarouselPayload.model_json_schema()
        carousel_id = f"car_{uuid.uuid4().hex[:14]}"
        last_err: Exception | None = None
        user_prompt = build_knowledge_user_prompt(
            topic=topic,
            difficulty=difficulty,
            preferred_length=preferred_length,
            language=language,
        )
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": KNOWLEDGE_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ]

        for attempt in range(2):
            completion = await self.client.generate_structured_json(
                system_prompt=KNOWLEDGE_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                schema_name="curiosity_knowledge_carousel",
                json_schema=schema,
                messages=messages,
                temperature=0.55 if attempt == 0 else 0.35,
                max_tokens=6000,
            )

            await self.repo.log_api_usage(
                {
                    "user_id": user_id,
                    "kind": "knowledge_carousel",
                    "model": completion.model,
                    "prompt_tokens": completion.prompt_tokens,
                    "completion_tokens": completion.completion_tokens,
                    "total_tokens": completion.total_tokens,
                    "latency_ms": completion.latency_ms,
                    "status": "ok",
                }
            )

            try:
                normalized = _normalize_carousel_payload(
                    completion.content_json, topic=topic, difficulty=difficulty
                )
                carousel = validate_carousel_payload(
                    normalized,
                    carousel_id=carousel_id,
                    language=language,
                    generation_model=completion.model,
                )
                break
            except ContentQualityError as exc:
                last_err = exc
                short_err = str(exc)[:220]
                logger.warning("Carousel validation failed (attempt %d): %s", attempt + 1, short_err)
                # Keep retry prompt compact to avoid Groq 413 payload limits
                messages = [
                    {"role": "system", "content": KNOWLEDGE_SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": (
                            f"{user_prompt}\n\n"
                            f"Important: Previous output failed ({short_err}). "
                            f"Include top-level `topic`, `subject`, `difficulty`, and `pages` with EXACTLY 10 unique pages "
                            f"using `heading`, `paragraph`, `highlight`, `example`, and `summary` blocks."
                        ),
                    },
                ]
        else:
            raise ContentQualityError(f"Failed to generate valid 10-page carousel: {last_err}")

        doc = carousel.model_dump(mode="python")
        await self.repo.set_cached_generation(cache_key, doc, ttl_seconds=60 * 60 * 24 * 7)
        persist_doc = {**doc, "user_id": user_id}
        await self.repo.save_carousel(persist_doc)
        return carousel
