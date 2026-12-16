import { z } from "zod";

export const PaletteIdSchema = z.enum([
  "ivory_charcoal",
  "ivory_forest",
  "deep_teal_mint",
  "midnight_navy",
  "sage_forest",
  "burgundy_cream",
  "amber_umber",
  "indigo_lavender",
  "graphite_cyan",
]);

export const CompositionModeSchema = z.enum([
  "editorial",
  "split_feature",
  "comparison_board",
  "data_brief",
  "chronicle",
  "theorem_sheet",
  "concept_grid",
]);

export const HeadingScaleSchema = z.enum(["display", "large", "medium", "small"]);
export const DensityModeSchema = z.enum(["airy", "balanced", "compact"]);
export const AccentEmphasisSchema = z.enum(["restrained", "editorial", "vivid"]);
export const DifficultyLevelSchema = z.enum(["beginner", "intermediate", "advanced"]);

export const DesignSpecSchema = z.object({
  palette: PaletteIdSchema.default("ivory_charcoal"),
  composition: CompositionModeSchema.default("editorial"),
  heading_scale: HeadingScaleSchema.default("medium"),
  density: DensityModeSchema.default("balanced"),
  accent_emphasis: AccentEmphasisSchema.default("editorial"),
});

const RichTextSegmentSchema = z.object({
  text: z.string().min(1),
  style: z.enum(["plain", "strong", "italic", "code", "accent"]).default("plain"),
});

export const ContentBlockSchema = z.discriminatedUnion("type", [
  z.object({
    type: z.literal("heading"),
    text: z.string().min(1),
    eyebrow: z.string().nullable().optional(),
  }),
  z.object({
    type: z.literal("subheading"),
    text: z.string().min(1),
  }),
  z.object({
    type: z.literal("paragraph"),
    text: z.string().min(1),
  }),
  z.object({
    type: z.literal("rich_text"),
    segments: z.array(RichTextSegmentSchema).min(1),
  }),
  z.object({
    type: z.literal("highlight"),
    text: z.string().min(1),
    label: z.string().nullable().optional(),
  }),
  z.object({
    type: z.literal("metric_callout"),
    value: z.string().min(1),
    label: z.string().min(1),
    context: z.string().nullable().optional(),
  }),
  z.object({
    type: z.literal("ordered_list"),
    title: z.string().nullable().optional(),
    items: z.array(z.string()).min(1),
  }),
  z.object({
    type: z.literal("unordered_list"),
    title: z.string().nullable().optional(),
    items: z.array(z.string()).min(1),
  }),
  z.object({
    type: z.literal("comparison"),
    title: z.string().nullable().optional(),
    columns: z
      .array(
        z.object({
          heading: z.string().min(1),
          body: z.string().min(1),
          points: z.array(z.string()).default([]),
        })
      )
      .min(2)
      .max(3),
  }),
  z.object({
    type: z.literal("example"),
    title: z.string().min(1),
    body: z.string().min(1),
    takeaway: z.string().nullable().optional(),
  }),
  z.object({
    type: z.literal("timeline"),
    title: z.string().nullable().optional(),
    events: z
      .array(
        z.object({
          marker: z.string().min(1),
          title: z.string().min(1),
          detail: z.string().min(1),
        })
      )
      .min(2),
  }),
  z.object({
    type: z.literal("equation"),
    latex: z.string().min(1),
    caption: z.string().nullable().optional(),
    variables: z
      .array(
        z.object({
          symbol: z.string().min(1),
          meaning: z.string().min(1),
        })
      )
      .default([]),
  }),
  z.object({
    type: z.literal("code"),
    language: z.string().min(1),
    code: z.string().min(1),
    caption: z.string().nullable().optional(),
  }),
  z.object({
    type: z.literal("table"),
    caption: z.string().nullable().optional(),
    headers: z.array(z.string()).min(2),
    rows: z.array(z.array(z.string())).min(1),
  }),
  z.object({
    type: z.literal("bar_chart"),
    title: z.string().min(1),
    unit: z.string().nullable().optional(),
    data: z
      .array(
        z.object({
          label: z.string().min(1),
          value: z.number().finite(),
        })
      )
      .min(2),
  }),
  z.object({
    type: z.literal("line_chart"),
    title: z.string().min(1),
    x_label: z.string().nullable().optional(),
    y_label: z.string().nullable().optional(),
    points: z
      .array(
        z.object({
          x: z.string().min(1),
          y: z.number().finite(),
        })
      )
      .min(2),
  }),
  z.object({
    type: z.literal("scatter_chart"),
    title: z.string().min(1),
    x_label: z.string().min(1),
    y_label: z.string().min(1),
    points: z
      .array(
        z.object({
          x: z.number().finite(),
          y: z.number().finite(),
          label: z.string().nullable().optional(),
        })
      )
      .min(3),
  }),
  z.object({
    type: z.literal("process_flow"),
    title: z.string().nullable().optional(),
    steps: z
      .array(
        z.object({
          title: z.string().min(1),
          detail: z.string().nullable().optional(),
        })
      )
      .min(2),
  }),
  z.object({
    type: z.literal("relationship_diagram"),
    title: z.string().nullable().optional(),
    nodes: z
      .array(
        z.object({
          id: z.string().min(1),
          label: z.string().min(1),
          role: z.enum(["primary", "secondary", "muted"]).default("primary"),
        })
      )
      .min(2),
    edges: z
      .array(
        z.object({
          source: z.string().min(1),
          target: z.string().min(1),
          label: z.string().nullable().optional(),
        })
      )
      .min(1),
  }),
  z.object({
    type: z.literal("hierarchy_diagram"),
    title: z.string().nullable().optional(),
    nodes: z
      .array(
        z.object({
          id: z.string().min(1),
          label: z.string().min(1),
          parent_id: z.string().nullable().optional(),
        })
      )
      .min(2),
  }),
  z.object({
    type: z.literal("grid"),
    columns: z.union([z.literal(2), z.literal(3)]).default(2),
    items: z
      .array(
        z.object({
          title: z.string().min(1),
          body: z.string().min(1),
          tag: z.string().nullable().optional(),
        })
      )
      .min(2),
  }),
  z.object({
    type: z.literal("divider"),
    label: z.string().nullable().optional(),
  }),
  z.object({
    type: z.literal("summary"),
    title: z.string().min(1),
    text: z.string().min(1),
  }),
]);

export type ContentBlock = z.infer<typeof ContentBlockSchema>;
export type DesignSpec = z.infer<typeof DesignSpecSchema>;
export type PaletteId = z.infer<typeof PaletteIdSchema>;
export type CompositionMode = z.infer<typeof CompositionModeSchema>;

export const DiscoverCardSchema = z.object({
  schema_version: z.literal(1),
  content_id: z.string(),
  concept_id: z.string(),
  concept: z.string(),
  subject: z.string(),
  difficulty: DifficultyLevelSchema,
  language: z.string(),
  summary_blurb: z.string(),
  design: DesignSpecSchema,
  blocks: z.array(ContentBlockSchema).min(2),
  related_concepts: z.array(z.string()),
  word_count: z.number(),
  estimated_read_seconds: z.number(),
  generation_model: z.string(),
  created_at: z.string(),
});

export type DiscoverCard = z.infer<typeof DiscoverCardSchema>;

export const KnowledgePageSchema = z.object({
  page_index: z.number().int().min(0).max(9),
  page_title: z.string(),
  pedagogical_role: z.string(),
  design: DesignSpecSchema,
  blocks: z.array(ContentBlockSchema).min(2),
  word_count: z.number(),
  estimated_read_seconds: z.number(),
});

export const KnowledgeCarouselSchema = z.object({
  schema_version: z.literal(1),
  type: z.literal("carousel"),
  carousel_id: z.string(),
  topic: z.string(),
  subject: z.string(),
  difficulty: DifficultyLevelSchema,
  language: z.string(),
  pages: z.array(KnowledgePageSchema).length(10),
  generation_model: z.string(),
  created_at: z.string(),
});

export type KnowledgePage = z.infer<typeof KnowledgePageSchema>;
export type KnowledgeCarousel = z.infer<typeof KnowledgeCarouselSchema>;

export const UserPreferencesSchema = z.object({
  explicit_interests: z.array(z.string()),
  excluded_subjects: z.array(z.string()),
  subject_weights: z.record(z.string(), z.number()),
  complexity: DifficultyLevelSchema,
  preferred_length: z.enum(["concise", "balanced", "deep"]),
  language: z.string(),
  personalization_enabled: z.boolean(),
  onboarding_completed: z.boolean(),
});

export type UserPreferences = z.infer<typeof UserPreferencesSchema>;

export const PersonalizationSummarySchema = z.object({
  personalization_enabled: z.boolean(),
  interaction_count: z.number(),
  learned_topics: z.array(
    z.object({
      topic: z.string(),
      score: z.number(),
      interaction_count: z.number(),
      total_active_seconds: z.number(),
    })
  ),
  recent_concepts: z.array(z.string()),
  short_term_active: z.boolean(),
  long_term_active: z.boolean(),
  last_updated_at: z.string().nullable().optional(),
});

export type PersonalizationSummary = z.infer<typeof PersonalizationSummarySchema>;
