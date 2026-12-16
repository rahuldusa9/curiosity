import React from "react";
import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { DynamicSlideRenderer } from "@/components/renderer/DynamicSlideRenderer";
import { DiscoverCardSchema, KnowledgeCarouselSchema } from "@/schemas/content";

describe("DynamicSlideRenderer across unrelated educational subjects", () => {
  it("renders Economics comparison & metric callout safely", () => {
    const card = DiscoverCardSchema.parse({
      schema_version: 1,
      content_id: "cnt_econ_1",
      concept_id: "opportunity_cost",
      concept: "Opportunity Cost",
      subject: "Economics",
      difficulty: "beginner",
      language: "en",
      summary_blurb: "Choosing one resource allocation sacrifices the next best alternative.",
      design: {
        palette: "ivory_forest",
        composition: "comparison_board",
        heading_scale: "medium",
        density: "balanced",
        accent_emphasis: "editorial",
      },
      blocks: [
        { type: "heading", text: "Opportunity Cost", eyebrow: "Economics" },
        {
          type: "paragraph",
          text: "Every scarce choice carries the implicit cost of the best foregone alternative.",
        },
        {
          type: "comparison",
          columns: [
            { heading: "Study Algorithms", body: "Build systems capability.", points: ["Long-term yield"] },
            { heading: "Watch Cinema", body: "Gain immediate rest.", points: ["Immediate utility"] },
          ],
        },
        { type: "metric_callout", value: "100%", label: "Trade-off awareness", context: "Implicit in every budget." },
      ],
      related_concepts: ["Scarcity", "Comparative Advantage"],
      word_count: 55,
      estimated_read_seconds: 25,
      generation_model: "test",
      created_at: new Date().toISOString(),
    });

    render(
      <DynamicSlideRenderer
        design={card.design}
        blocks={card.blocks}
        subjectLabel={card.subject}
        difficulty={card.difficulty}
      />
    );

    expect(screen.getByRole("heading", { name: "Opportunity Cost" })).toBeInTheDocument();
    expect(screen.getByText("Study Algorithms")).toBeInTheDocument();
    expect(screen.getByText("100%")).toBeInTheDocument();
  });

  it("renders Physics equation, History timeline, and Computer Science code & SVG diagram", () => {
    const { container } = render(
      <DynamicSlideRenderer
        design={{
          palette: "midnight_navy",
          composition: "split_feature",
          heading_scale: "large",
          density: "balanced",
          accent_emphasis: "editorial",
        }}
        blocks={[
          { type: "heading", text: "Special Relativity & Systems" },
          {
            type: "equation",
            latex: "E = \\gamma m c^2",
            caption: "Relativistic energy",
            variables: [{ symbol: "\\gamma", meaning: "Lorentz factor" }],
          },
          {
            type: "timeline",
            events: [
              { marker: "1905", title: "Annus Mirabilis", detail: "Special relativity published." },
              { marker: "1915", title: "General Relativity", detail: "Spacetime curvature formulated." },
            ],
          },
          { type: "code", language: "python", code: "def page_lookup(vpn): return vpn ^ 0x10" },
          {
            type: "bar_chart",
            title: "Latency comparison",
            unit: "ns",
            data: [
              { label: "L1 Cache", value: 1 },
              { label: "Main RAM", value: 100 },
            ],
          },
          {
            type: "relationship_diagram",
            title: "Concept links",
            nodes: [
              { id: "a", label: "MMU", role: "primary" },
              { id: "b", label: "TLB", role: "secondary" },
            ],
            edges: [{ source: "a", target: "b", label: "caches" }],
          },
        ]}
        subjectLabel="Physics"
      />
    );

    expect(screen.getByText("Annus Mirabilis")).toBeInTheDocument();
    expect(screen.getByText("def page_lookup(vpn): return vpn ^ 0x10")).toBeInTheDocument();
    expect(container.querySelectorAll("svg").length).toBeGreaterThanOrEqual(2);
  });

  it("enforces exactly 10 pages on KnowledgeCarouselSchema", () => {
    const page = {
      page_index: 0,
      page_title: "Page",
      pedagogical_role: "Intuition",
      design: {
        palette: "ivory_charcoal",
        composition: "editorial",
        heading_scale: "medium",
        density: "balanced",
        accent_emphasis: "editorial",
      },
      blocks: [
        { type: "heading", text: "Title" },
        { type: "paragraph", text: "Substantial educational body paragraph explaining a core idea." },
      ],
      word_count: 20,
      estimated_read_seconds: 15,
    };

    const invalid = {
      schema_version: 1,
      type: "carousel",
      carousel_id: "car_1",
      topic: "Operating Systems",
      subject: "Computer Science",
      difficulty: "intermediate",
      language: "en",
      pages: [page],
      generation_model: "test",
      created_at: new Date().toISOString(),
    };

    expect(() => KnowledgeCarouselSchema.parse(invalid)).toThrow();
  });
});
