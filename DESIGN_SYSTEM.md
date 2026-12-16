# Curiosity — Visual Design System

## 1. Editorial Philosophy

Curiosity draws inspiration from Reuters Graphics, Swiss editorial grid typography, modern digital magazines, and fluid vertical/horizontal gesture surfaces. Every concept selects its own visual voice from an allowlisted system of palettes, compositions, typographic scales, and structured blocks—avoiding generic SaaS card templates, glowing neon borders, and repetitive purple gradients.

## 2. Curated Editorial Color Palettes

Every palette guarantees WCAG AA contrast (>= 4.5:1 for body text, >= 3:1 for large headings/UI).

| Palette ID | Surface | Elevated Surface | Ink (Primary) | Muted Ink | Accent 1 | Accent 2 | Hairline |
|---|---|---|---|---|---|---|---|
| `ivory_charcoal` | `#FAF7F2` | `#F1ECE3` | `#171717` | `#57534E` | `#B45309` | `#0F766E` | `#E4DDD3` |
| `ivory_forest` | `#F8F9F4` | `#EDF1E7` | `#14231A` | `#4A5D52` | `#1E6B43` | `#9A4D1C` | `#DCE3D5` |
| `deep_teal_mint` | `#0B2226` | `#123136` | `#F2FBF9` | `#A7C7C2` | `#4FD1C5` | `#F6AD55` | `#1E464C` |
| `midnight_navy` | `#0B1324` | `#142038` | `#F4F7FB` | `#A3B3CE` | `#60A5FA` | `#F59E0B` | `#223252` |
| `sage_forest` | `#EFF4EE` | `#E3ECE1` | `#162419` | `#4D6151` | `#276749` | `#2B6CB0` | `#CEDCC9` |
| `burgundy_cream` | `#FBF6F3` | `#F3E9E4` | `#241417` | `#684B50` | `#881337` | `#B45309` | `#E8D8D1` |
| `amber_umber` | `#FDF8EF` | `#F6ECDA` | `#261B10` | `#6B5540` | `#B45309` | `#1D4ED8` | `#EBDCC3` |
| `indigo_lavender` | `#F5F5FA` | `#EAEAF4` | `#1B1A33` | `#56547A` | `#4338CA` | `#0D9488` | `#DCDCEB` |
| `graphite_cyan` | `#141619` | `#1E2228` | `#F1F5F9` | `#94A3B8` | `#22D3EE` | `#FB923C` | `#2D333B` |

## 3. Typography System

- **Display / Editorial Serif (`--font-editorial`):** `Newsreader` (or `Georgia, serif` fallback) for high-contrast editorial display headings and pull quotes.
- **UI & Body Sans (`--font-sans`):** `Plus Jakarta Sans` / `Inter` for clean readability across long explanations, labels, and tables.
- **Monospace (`--font-mono`):** `JetBrains Mono` for code blocks, tabular numerals, and timestamps.
- **Mathematics:** KaTeX rendered with `trust: false` and `strict: "warn"`.

### Heading Scale Rules (Adaptive to Content Length)
- `display`: `clamp(2rem, 5.2vw, 3.25rem)`, line-height `1.08`, tracking `-0.03em` (for concise high-impact statements)
- `large`: `clamp(1.65rem, 4.2vw, 2.5rem)`, line-height `1.12`, tracking `-0.025em`
- `medium`: `clamp(1.375rem, 3.2vw, 1.9rem)`, line-height `1.18`, tracking `-0.02em`
- `small`: `clamp(1.15rem, 2.5vw, 1.45rem)`, line-height `1.25`, tracking `-0.015em`

Body copy remains `clamp(0.97rem, 1.15vw, 1.075rem)` with `1.62` line-height and `62ch` max measure so body text never shrinks below comfortable reading size.

## 4. Dynamic Composition Modes

Each page/card specifies a `design` object validated against strict allowlists:

- `composition`:
  - `editorial`: Classic single-column magazine flow with generous typographic rhythm.
  - `split_feature`: Asymmetric two-column desktop split (title/lead on left, structured blocks/diagrams on right; stacks cleanly on mobile).
  - `comparison_board`: Side-by-side dual-accent comparison anchor.
  - `data_brief`: Visual-first layout prioritizing charts, numerical callouts, or tables above concise synthesis.
  - `chronicle`: Timeline-anchored vertical flow with rule markers and dates.
  - `theorem_sheet`: Neutral math/formal canvas highlighting equations, definitions, and worked steps.
  - `concept_grid`: Modular 2-column grid for multi-facet breakdowns.
- `density`: `airy` | `balanced` | `compact`
- `heading_scale`: `display` | `large` | `medium` | `small`
- `accent_emphasis`: `restrained` | `editorial` | `vivid`

## 5. Composable Content Blocks (23 Primitives)

All 23 primitives are topic-independent and validated by both Pydantic (backend) and Zod (frontend):
1. `heading`
2. `subheading`
3. `paragraph`
4. `rich_text` (typed inline segments: `text`, `strong`, `italic`, `code`, `accent`)
5. `highlight`
6. `metric_callout` (large numerical callout with unit & context)
7. `ordered_list`
8. `unordered_list`
9. `comparison` (2–3 columns with distinct semantic accents)
10. `example` (labeled concrete walkthrough)
11. `timeline` (ordered events with markers)
12. `equation` (KaTeX display math + variable legend)
13. `code` (read-only formatted code with language tag)
14. `table` (structured data table)
15. `bar_chart` (native responsive SVG bar chart)
16. `line_chart` (native responsive SVG line/area chart)
17. `scatter_chart` (native responsive SVG scatter plot)
18. `process_flow` (directional native SVG / flex step graph)
19. `relationship_diagram` (node-edge SVG concept map)
20. `hierarchy_diagram` (layered tree SVG diagram)
21. `grid` (2-to-3 cell structured cards without repetitive rounded borders)
22. `divider` (hairline or editorial rule)
23. `summary` (concise synthesis anchor)
