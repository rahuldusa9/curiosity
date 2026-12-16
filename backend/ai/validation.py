from __future__ import annotations

import hashlib
import math
import re
from datetime import datetime, timezone
from typing import Any

from pydantic import ValidationError

from schemas.blocks import (
    BarChartBlock,
    CodeBlock,
    ComparisonBlock,
    ContentBlock,
    DataTableBlock,
    EquationBlock,
    ExampleBlock,
    GridBlock,
    HeadingBlock,
    HierarchyDiagramBlock,
    HighlightBlock,
    LineChartBlock,
    MetricCalloutBlock,
    OrderedListBlock,
    ParagraphBlock,
    ProcessFlowBlock,
    RelationshipDiagramBlock,
    RichTextBlock,
    ScatterChartBlock,
    SubheadingBlock,
    SummaryBlock,
    TimelineBlock,
    UnorderedListBlock,
)
from schemas.content import (
    DiscoverCard,
    GeneratedCarouselPayload,
    GeneratedDiscoverPayload,
    KnowledgeCarousel,
    KnowledgePage,
)

UNSAFE_PATTERN = re.compile(
    r"(<script\b|javascript:|vbscript:|onerror\s*=|onload\s*=|eval\s*\(|document\.cookie)",
    re.IGNORECASE,
)


class ContentQualityError(Exception):
    """Raised when generated educational content fails safety or quality checks."""


def _extract_block_strings(block: ContentBlock) -> list[str]:
    strings: list[str] = []
    if isinstance(block, (HeadingBlock, SubheadingBlock, ParagraphBlock, HighlightBlock)):
        strings.append(block.text)
        if getattr(block, "eyebrow", None):
            strings.append(block.eyebrow)  # type: ignore[arg-type]
        if getattr(block, "label", None):
            strings.append(block.label)  # type: ignore[arg-type]
    elif isinstance(block, RichTextBlock):
        strings.extend(seg.text for seg in block.segments)
    elif isinstance(block, MetricCalloutBlock):
        strings.extend([block.value, block.label])
        if block.context:
            strings.append(block.context)
    elif isinstance(block, (OrderedListBlock, UnorderedListBlock)):
        if block.title:
            strings.append(block.title)
        strings.extend(block.items)
    elif isinstance(block, ComparisonBlock):
        if block.title:
            strings.append(block.title)
        for col in block.columns:
            strings.extend([col.heading, col.body, *col.points])
    elif isinstance(block, ExampleBlock):
        strings.extend([block.title, block.body])
        if block.takeaway:
            strings.append(block.takeaway)
    elif isinstance(block, TimelineBlock):
        if block.title:
            strings.append(block.title)
        for ev in block.events:
            strings.extend([ev.marker, ev.title, ev.detail])
    elif isinstance(block, EquationBlock):
        strings.append(block.latex)
        if block.caption:
            strings.append(block.caption)
        for v in block.variables:
            strings.extend([v.symbol, v.meaning])
    elif isinstance(block, CodeBlock):
        strings.extend([block.language, block.code])
        if block.caption:
            strings.append(block.caption)
    elif isinstance(block, DataTableBlock):
        if block.caption:
            strings.append(block.caption)
        strings.extend(block.headers)
        for row in block.rows:
            strings.extend(row)
    elif isinstance(block, BarChartBlock):
        strings.append(block.title)
        strings.extend(d.label for d in block.data)
    elif isinstance(block, LineChartBlock):
        strings.append(block.title)
        strings.extend(p.x for p in block.points)
    elif isinstance(block, ScatterChartBlock):
        strings.append(block.title)
        strings.extend(p.label for p in block.points if p.label)
    elif isinstance(block, ProcessFlowBlock):
        if block.title:
            strings.append(block.title)
        for s in block.steps:
            strings.append(s.title)
            if s.detail:
                strings.append(s.detail)
    elif isinstance(block, RelationshipDiagramBlock):
        if block.title:
            strings.append(block.title)
        strings.extend(n.label for n in block.nodes)
        strings.extend(e.label for e in block.edges if e.label)
    elif isinstance(block, HierarchyDiagramBlock):
        if block.title:
            strings.append(block.title)
        strings.extend(n.label for n in block.nodes)
    elif isinstance(block, GridBlock):
        for item in block.items:
            strings.extend([item.title, item.body])
            if item.tag:
                strings.append(item.tag)
    elif isinstance(block, SummaryBlock):
        strings.extend([block.title, block.text])
    return strings


def count_words(blocks: list[ContentBlock]) -> int:
    total = 0
    for block in blocks:
        for text in _extract_block_strings(block):
            total += len(text.split())
    return total


def estimate_read_seconds(word_count: int, blocks: list[ContentBlock]) -> int:
    visual_bonus = sum(
        8
        for b in blocks
        if isinstance(
            b,
            (
                EquationBlock,
                BarChartBlock,
                LineChartBlock,
                ScatterChartBlock,
                RelationshipDiagramBlock,
                HierarchyDiagramBlock,
                ProcessFlowBlock,
                DataTableBlock,
                CodeBlock,
            ),
        )
    )
    # ~210 wpm educational reading speed + inspection time for visuals
    seconds = int(math.ceil((word_count / 3.5) + visual_bonus))
    return max(15, min(600, seconds))


def compute_fingerprint(text_parts: list[str]) -> str:
    joined = "|".join(part.strip().lower() for part in text_parts if part.strip())
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:32]


def _validate_blocks_safety_and_integrity(blocks: list[ContentBlock]) -> None:
    if not blocks:
        raise ContentQualityError("Blocks array cannot be empty.")

    for block in blocks:
        for text in _extract_block_strings(block):
            if UNSAFE_PATTERN.search(text):
                raise ContentQualityError("Generated content contained disallowed active script pattern.")

        if isinstance(block, BarChartBlock):
            if any(not math.isfinite(p.value) for p in block.data):
                raise ContentQualityError("Bar chart contains non-finite numbers.")
        elif isinstance(block, LineChartBlock):
            if any(not math.isfinite(p.y) for p in block.points):
                raise ContentQualityError("Line chart contains non-finite numbers.")
        elif isinstance(block, ScatterChartBlock):
            if any(not (math.isfinite(p.x) and math.isfinite(p.y)) for p in block.points):
                raise ContentQualityError("Scatter chart contains non-finite coordinates.")
        elif isinstance(block, DataTableBlock):
            col_count = len(block.headers)
            if any(len(row) != col_count for row in block.rows):
                raise ContentQualityError("Table rows do not match header column count.")
        elif isinstance(block, RelationshipDiagramBlock):
            node_ids = {n.id for n in block.nodes}
            for edge in block.edges:
                if edge.source not in node_ids or edge.target not in node_ids:
                    raise ContentQualityError("Relationship diagram edge references unknown node.")
        elif isinstance(block, HierarchyDiagramBlock):
            node_ids = {n.id for n in block.nodes}
            for node in block.nodes:
                if node.parent_id is not None and node.parent_id not in node_ids:
                    raise ContentQualityError("Hierarchy diagram node references unknown parent.")
        elif isinstance(block, EquationBlock):
            if "\\href" in block.latex or "\\url" in block.latex or "\\htmlClass" in block.latex:
                raise ContentQualityError("Equation contains disallowed LaTeX macro.")


def validate_discover_payload(
    raw_json: dict[str, Any],
    *,
    concept_id: str,
    language: str,
    generation_model: str,
) -> tuple[DiscoverCard, str]:
    try:
        payload = GeneratedDiscoverPayload.model_validate(raw_json)
    except ValidationError as exc:
        raise ContentQualityError(f"Discover schema validation failed: {exc}") from exc

    _validate_blocks_safety_and_integrity(payload.blocks)

    words = count_words(payload.blocks)
    if words < 20:
        raise ContentQualityError(
            f"Discover explanation is too shallow ({words} words); minimum 20 words required."
        )

    read_secs = estimate_read_seconds(words, payload.blocks)
    all_text = [t for b in payload.blocks for t in _extract_block_strings(b)]
    fingerprint = compute_fingerprint([payload.concept, payload.subject, language, *all_text[:4]])
    content_id = f"cnt_{fingerprint[:16]}"

    card = DiscoverCard(
        content_id=content_id,
        concept_id=concept_id,
        concept=payload.concept,
        subject=payload.subject,
        difficulty=payload.difficulty,
        language=language,
        summary_blurb=payload.summary_blurb,
        design=payload.design,
        blocks=payload.blocks,
        related_concepts=payload.related_concepts,
        word_count=words,
        estimated_read_seconds=read_secs,
        generation_model=generation_model,
        created_at=datetime.now(timezone.utc),
    )
    return card, fingerprint


def validate_carousel_payload(
    raw_json: dict[str, Any],
    *,
    carousel_id: str,
    language: str,
    generation_model: str,
) -> KnowledgeCarousel:
    try:
        payload = GeneratedCarouselPayload.model_validate(raw_json)
    except ValidationError as exc:
        raise ContentQualityError(f"Carousel schema validation failed: {exc}") from exc

    if len(payload.pages) != 10:
        raise ContentQualityError(f"Carousel must have exactly 10 pages, got {len(payload.pages)}.")

    seen_titles: set[str] = set()
    validated_pages: list[KnowledgePage] = []

    for idx, page in enumerate(payload.pages):
        _validate_blocks_safety_and_integrity(page.blocks)
        norm_title = page.page_title.strip().lower()
        if norm_title in seen_titles:
            raise ContentQualityError(f"Duplicate page title in carousel: {page.page_title}")
        seen_titles.add(norm_title)

        words = count_words(page.blocks)
        if words < 25:
            raise ContentQualityError(
                f"Carousel page {idx + 1} is too shallow ({words} words)."
            )

        validated_pages.append(
            KnowledgePage(
                page_index=idx,
                page_title=page.page_title,
                pedagogical_role=page.pedagogical_role,
                design=page.design,
                blocks=page.blocks,
                word_count=words,
                estimated_read_seconds=estimate_read_seconds(words, page.blocks),
            )
        )

    return KnowledgeCarousel(
        carousel_id=carousel_id,
        topic=payload.topic,
        subject=payload.subject,
        difficulty=payload.difficulty,
        language=language,
        pages=validated_pages,
        generation_model=generation_model,
        created_at=datetime.now(timezone.utc),
    )
