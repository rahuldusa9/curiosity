from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field

PaletteId = Literal[
    "ivory_charcoal",
    "ivory_forest",
    "deep_teal_mint",
    "midnight_navy",
    "sage_forest",
    "burgundy_cream",
    "amber_umber",
    "indigo_lavender",
    "graphite_cyan",
]

CompositionMode = Literal[
    "editorial",
    "split_feature",
    "comparison_board",
    "data_brief",
    "chronicle",
    "theorem_sheet",
    "concept_grid",
]

HeadingScale = Literal["display", "large", "medium", "small"]
DensityMode = Literal["airy", "balanced", "compact"]
AccentEmphasis = Literal["restrained", "editorial", "vivid"]
DifficultyLevel = Literal["beginner", "intermediate", "advanced"]


class DesignSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    palette: PaletteId = "ivory_charcoal"
    composition: CompositionMode = "editorial"
    heading_scale: HeadingScale = "medium"
    density: DensityMode = "balanced"
    accent_emphasis: AccentEmphasis = "editorial"


class RichTextSegment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=600)
    style: Literal["plain", "strong", "italic", "code", "accent"] = "plain"


class HeadingBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["heading"]
    text: str = Field(min_length=1, max_length=160)
    eyebrow: str | None = Field(default=None, max_length=60)


class SubheadingBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["subheading"]
    text: str = Field(min_length=1, max_length=180)


class ParagraphBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["paragraph"]
    text: str = Field(min_length=1, max_length=1600)


class RichTextBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["rich_text"]
    segments: list[RichTextSegment] = Field(min_length=1, max_length=24)


class HighlightBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["highlight"]
    text: str = Field(min_length=1, max_length=500)
    label: str | None = Field(default=None, max_length=60)


class MetricCalloutBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["metric_callout"]
    value: str = Field(min_length=1, max_length=40)
    label: str = Field(min_length=1, max_length=120)
    context: str | None = Field(default=None, max_length=260)


class OrderedListBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["ordered_list"]
    title: str | None = Field(default=None, max_length=100)
    items: list[str] = Field(min_length=1, max_length=10)


class UnorderedListBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["unordered_list"]
    title: str | None = Field(default=None, max_length=100)
    items: list[str] = Field(min_length=1, max_length=10)


class ComparisonColumn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    heading: str = Field(min_length=1, max_length=80)
    body: str = Field(min_length=1, max_length=500)
    points: list[str] = Field(default_factory=list, max_length=6)


class ComparisonBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["comparison"]
    title: str | None = Field(default=None, max_length=120)
    columns: list[ComparisonColumn] = Field(min_length=2, max_length=3)


class ExampleBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["example"]
    title: str = Field(default="Practical example", min_length=1, max_length=120)
    body: str = Field(min_length=1, max_length=900)
    takeaway: str | None = Field(default=None, max_length=280)


class TimelineEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    marker: str = Field(min_length=1, max_length=40)
    title: str = Field(min_length=1, max_length=100)
    detail: str = Field(min_length=1, max_length=320)


class TimelineBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["timeline"]
    title: str | None = Field(default=None, max_length=120)
    events: list[TimelineEvent] = Field(min_length=2, max_length=8)


class EquationVariable(BaseModel):
    model_config = ConfigDict(extra="forbid")

    symbol: str = Field(min_length=1, max_length=32)
    meaning: str = Field(min_length=1, max_length=180)


class EquationBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["equation"]
    latex: str = Field(min_length=1, max_length=400)
    caption: str | None = Field(default=None, max_length=220)
    variables: list[EquationVariable] = Field(default_factory=list, max_length=8)


class CodeBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["code"]
    language: str = Field(default="python", min_length=1, max_length=32)
    code: str = Field(min_length=1, max_length=2000)
    caption: str | None = Field(default=None, max_length=200)


class DataTableBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["table"]
    caption: str | None = Field(default=None, max_length=140)
    headers: list[str] = Field(min_length=2, max_length=6)
    rows: list[list[str]] = Field(min_length=1, max_length=10)


class ChartPoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(min_length=1, max_length=40)
    value: float


class BarChartBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["bar_chart"]
    title: str = Field(min_length=1, max_length=120)
    unit: str | None = Field(default=None, max_length=24)
    data: list[ChartPoint] = Field(min_length=2, max_length=10)


class LineSeriesPoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    x: str = Field(min_length=1, max_length=30)
    y: float


class LineChartBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["line_chart"]
    title: str = Field(min_length=1, max_length=120)
    x_label: str | None = Field(default=None, max_length=40)
    y_label: str | None = Field(default=None, max_length=40)
    points: list[LineSeriesPoint] = Field(min_length=2, max_length=16)


class ScatterPoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    x: float
    y: float
    label: str | None = Field(default=None, max_length=32)


class ScatterChartBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["scatter_chart"]
    title: str = Field(min_length=1, max_length=120)
    x_label: str = Field(min_length=1, max_length=40)
    y_label: str = Field(min_length=1, max_length=40)
    points: list[ScatterPoint] = Field(min_length=3, max_length=24)


class ProcessStep(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=70)
    detail: str | None = Field(default=None, max_length=220)


class ProcessFlowBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["process_flow"]
    title: str | None = Field(default=None, max_length=120)
    steps: list[ProcessStep] = Field(min_length=2, max_length=6)


class DiagramNode(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=32)
    label: str = Field(min_length=1, max_length=60)
    role: Literal["primary", "secondary", "muted"] = "primary"


class DiagramEdge(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str = Field(min_length=1, max_length=32)
    target: str = Field(min_length=1, max_length=32)
    label: str | None = Field(default=None, max_length=40)


class RelationshipDiagramBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["relationship_diagram"]
    title: str | None = Field(default=None, max_length=120)
    nodes: list[DiagramNode] = Field(min_length=2, max_length=8)
    edges: list[DiagramEdge] = Field(min_length=1, max_length=12)


class HierarchyNode(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=32)
    label: str = Field(min_length=1, max_length=60)
    parent_id: str | None = Field(default=None, max_length=32)


class HierarchyDiagramBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["hierarchy_diagram"]
    title: str | None = Field(default=None, max_length=120)
    nodes: list[HierarchyNode] = Field(min_length=2, max_length=9)


class GridItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=70)
    body: str = Field(min_length=1, max_length=280)
    tag: str | None = Field(default=None, max_length=32)


class GridBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["grid"]
    columns: Literal[2, 3] = 2
    items: list[GridItem] = Field(min_length=2, max_length=6)


class DividerBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["divider"]
    label: str | None = Field(default=None, max_length=50)


class SummaryBlock(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["summary"]
    title: str = Field(default="Core takeaway", min_length=1, max_length=80)
    text: str = Field(min_length=1, max_length=500)


ContentBlock = Annotated[
    Union[
        HeadingBlock,
        SubheadingBlock,
        ParagraphBlock,
        RichTextBlock,
        HighlightBlock,
        MetricCalloutBlock,
        OrderedListBlock,
        UnorderedListBlock,
        ComparisonBlock,
        ExampleBlock,
        TimelineBlock,
        EquationBlock,
        CodeBlock,
        DataTableBlock,
        BarChartBlock,
        LineChartBlock,
        ScatterChartBlock,
        ProcessFlowBlock,
        RelationshipDiagramBlock,
        HierarchyDiagramBlock,
        GridBlock,
        DividerBlock,
        SummaryBlock,
    ],
    Field(discriminator="type"),
]
