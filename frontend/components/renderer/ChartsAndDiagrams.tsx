"use client";

import React from "react";
import type { PaletteTokens } from "@/lib/design-tokens";
import type { ContentBlock } from "@/schemas/content";

type BarBlock = Extract<ContentBlock, { type: "bar_chart" }>;
type LineBlock = Extract<ContentBlock, { type: "line_chart" }>;
type ScatterBlock = Extract<ContentBlock, { type: "scatter_chart" }>;
type ProcessBlock = Extract<ContentBlock, { type: "process_flow" }>;
type RelationshipBlock = Extract<ContentBlock, { type: "relationship_diagram" }>;
type HierarchyBlock = Extract<ContentBlock, { type: "hierarchy_diagram" }>;

export function BarChartSvg({ block, palette }: { block: BarBlock; palette: PaletteTokens }) {
  const data = block.data.slice(0, 10);
  const maxVal = Math.max(...data.map((d) => Math.abs(d.value)), 1);
  const width = 560;
  const barHeight = 28;
  const gap = 12;
  const topPad = 14;
  const height = topPad + data.length * (barHeight + gap) + 8;

  return (
    <figure className="border-t pt-4" style={{ borderColor: palette.hairline }}>
      <div className="mb-3 flex items-baseline justify-between gap-3">
        <figcaption className="text-sm font-semibold tracking-tight" style={{ color: palette.ink }}>
          {block.title}
        </figcaption>
        {block.unit ? (
          <span className="font-mono text-xs" style={{ color: palette.muted }}>
            {block.unit}
          </span>
        ) : null}
      </div>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="w-full h-auto overflow-visible"
        role="img"
        aria-label={block.title}
      >
        {data.map((item, idx) => {
          const y = topPad + idx * (barHeight + gap);
          const ratio = Math.max(0, Math.abs(item.value) / maxVal);
          const barW = Math.max(4, ratio * 330);
          return (
            <g key={`${item.label}-${idx}`} transform={`translate(0, ${y})`}>
              <text
                x={0}
                y={barHeight / 2 + 4}
                fontSize={12}
                fill={palette.muted}
                fontFamily="var(--font-sans)"
              >
                {item.label.slice(0, 22)}
              </text>
              <rect
                x={165}
                y={2}
                width={330}
                height={barHeight - 4}
                fill={palette.elevated}
              />
              <rect
                x={165}
                y={2}
                width={barW}
                height={barHeight - 4}
                fill={idx % 2 === 0 ? palette.accent1 : palette.accent2}
              />
              <text
                x={505}
                y={barHeight / 2 + 4}
                fontSize={12}
                fontWeight={600}
                fill={palette.ink}
                fontFamily="var(--font-mono)"
              >
                {Number.isInteger(item.value) ? item.value : item.value.toFixed(2)}
              </text>
            </g>
          );
        })}
      </svg>
    </figure>
  );
}

export function LineChartSvg({ block, palette }: { block: LineBlock; palette: PaletteTokens }) {
  const points = block.points.slice(0, 16);
  const w = 560;
  const h = 230;
  const padL = 52;
  const padR = 24;
  const padT = 18;
  const padB = 40;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;

  const ys = points.map((p) => p.y);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);
  const spanY = maxY - minY || 1;

  const coords = points.map((p, i) => {
    const x = padL + (points.length === 1 ? plotW / 2 : (i / (points.length - 1)) * plotW);
    const y = padT + plotH - ((p.y - minY) / spanY) * plotH;
    return { x, y, raw: p };
  });

  const polyline = coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
  const areaPath =
    coords.length > 0
      ? `M ${coords[0].x.toFixed(1)},${(padT + plotH).toFixed(1)} ` +
        coords.map((c) => `L ${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ") +
        ` L ${coords[coords.length - 1].x.toFixed(1)},${(padT + plotH).toFixed(1)} Z`
      : "";

  return (
    <figure className="border-t pt-4" style={{ borderColor: palette.hairline }}>
      <figcaption className="mb-2 text-sm font-semibold tracking-tight" style={{ color: palette.ink }}>
        {block.title}
      </figcaption>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        className="w-full h-auto"
        role="img"
        aria-label={block.title}
      >
        <line
          x1={padL}
          y1={padT + plotH}
          x2={w - padR}
          y2={padT + plotH}
          stroke={palette.hairline}
          strokeWidth={1.5}
        />
        <line
          x1={padL}
          y1={padT}
          x2={padL}
          y2={padT + plotH}
          stroke={palette.hairline}
          strokeWidth={1.5}
        />
        <text x={8} y={padT + 10} fontSize={11} fill={palette.muted} fontFamily="var(--font-mono)">
          {maxY.toFixed(1)}
        </text>
        <text
          x={8}
          y={padT + plotH}
          fontSize={11}
          fill={palette.muted}
          fontFamily="var(--font-mono)"
        >
          {minY.toFixed(1)}
        </text>
        {areaPath ? <path d={areaPath} fill={palette.accentSoft1} /> : null}
        <polyline
          fill="none"
          stroke={palette.accent1}
          strokeWidth={2.5}
          strokeLinejoin="round"
          strokeLinecap="round"
          points={polyline}
        />
        {coords.map((c, idx) => (
          <g key={idx}>
            <circle cx={c.x} cy={c.y} r={3.8} fill={palette.surface} stroke={palette.accent1} strokeWidth={2} />
            {(idx === 0 || idx === coords.length - 1 || idx % Math.ceil(coords.length / 5) === 0) && (
              <text
                x={c.x}
                y={h - 16}
                textAnchor="middle"
                fontSize={10.5}
                fill={palette.muted}
                fontFamily="var(--font-sans)"
              >
                {c.raw.x.slice(0, 10)}
              </text>
            )}
          </g>
        ))}
        {block.x_label ? (
          <text
            x={padL + plotW / 2}
            y={h - 2}
            textAnchor="middle"
            fontSize={11}
            fill={palette.muted}
          >
            {block.x_label}
          </text>
        ) : null}
      </svg>
    </figure>
  );
}

export function ScatterChartSvg({ block, palette }: { block: ScatterBlock; palette: PaletteTokens }) {
  const pts = block.points.slice(0, 24);
  const w = 560;
  const h = 230;
  const padL = 52;
  const padR = 24;
  const padT = 18;
  const padB = 38;
  const plotW = w - padL - padR;
  const plotH = h - padT - padB;

  const xs = pts.map((p) => p.x);
  const ys = pts.map((p) => p.y);
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);
  const spanX = maxX - minX || 1;
  const spanY = maxY - minY || 1;

  return (
    <figure className="border-t pt-4" style={{ borderColor: palette.hairline }}>
      <figcaption className="mb-2 text-sm font-semibold tracking-tight" style={{ color: palette.ink }}>
        {block.title}
      </figcaption>
      <svg viewBox={`0 0 ${w} ${h}`} className="w-full h-auto" role="img" aria-label={block.title}>
        <line x1={padL} y1={padT + plotH} x2={w - padR} y2={padT + plotH} stroke={palette.hairline} strokeWidth={1.5} />
        <line x1={padL} y1={padT} x2={padL} y2={padT + plotH} stroke={palette.hairline} strokeWidth={1.5} />
        {pts.map((p, idx) => {
          const cx = padL + ((p.x - minX) / spanX) * plotW;
          const cy = padT + plotH - ((p.y - minY) / spanY) * plotH;
          return (
            <g key={idx}>
              <circle cx={cx} cy={cy} r={5} fill={palette.accent2} fillOpacity={0.85} />
              {p.label ? (
                <text x={cx + 7} y={cy + 3} fontSize={10} fill={palette.ink}>
                  {p.label.slice(0, 14)}
                </text>
              ) : null}
            </g>
          );
        })}
        <text x={padL + plotW / 2} y={h - 6} textAnchor="middle" fontSize={11} fill={palette.muted}>
          {block.x_label}
        </text>
        <text
          x={14}
          y={padT + plotH / 2}
          textAnchor="middle"
          fontSize={11}
          fill={palette.muted}
          transform={`rotate(-90, 14, ${padT + plotH / 2})`}
        >
          {block.y_label}
        </text>
      </svg>
    </figure>
  );
}

export function ProcessFlowDiagram({ block, palette }: { block: ProcessBlock; palette: PaletteTokens }) {
  const steps = block.steps.slice(0, 6);
  return (
    <div className="border-t pt-4" style={{ borderColor: palette.hairline }}>
      {block.title ? (
        <div className="mb-3 text-sm font-semibold tracking-tight" style={{ color: palette.ink }}>
          {block.title}
        </div>
      ) : null}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {steps.map((step, idx) => (
          <div
            key={`${step.title}-${idx}`}
            className="relative border-l-2 pl-3 py-1"
            style={{
              borderColor: idx % 2 === 0 ? palette.accent1 : palette.accent2,
            }}
          >
            <div className="font-mono text-[11px] uppercase tracking-wider" style={{ color: palette.muted }}>
              Step {String(idx + 1).padStart(2, "0")}
            </div>
            <div className="mt-0.5 text-sm font-semibold" style={{ color: palette.ink }}>
              {step.title}
            </div>
            {step.detail ? (
              <p className="mt-1 text-xs leading-relaxed" style={{ color: palette.muted }}>
                {step.detail}
              </p>
            ) : null}
          </div>
        ))}
      </div>
    </div>
  );
}

export function RelationshipDiagramSvg({
  block,
  palette,
}: {
  block: RelationshipBlock;
  palette: PaletteTokens;
}) {
  const nodes = block.nodes.slice(0, 8);
  const w = 560;
  const h = 260;
  const cx = w / 2;
  const cy = h / 2;
  const rx = 185;
  const ry = 88;

  const positions = new Map<string, { x: number; y: number }>();
  nodes.forEach((n, idx) => {
    const angle = (idx / Math.max(nodes.length, 1)) * Math.PI * 2 - Math.PI / 2;
    positions.set(n.id, {
      x: cx + rx * Math.cos(angle),
      y: cy + ry * Math.sin(angle),
    });
  });

  return (
    <figure className="border-t pt-4" style={{ borderColor: palette.hairline }}>
      {block.title ? (
        <figcaption className="mb-2 text-sm font-semibold tracking-tight" style={{ color: palette.ink }}>
          {block.title}
        </figcaption>
      ) : null}
      <svg viewBox={`0 0 ${w} ${h}`} className="w-full h-auto" role="img" aria-label={block.title || "Relationship diagram"}>
        <defs>
          <marker
            id="curiosity-arrow"
            viewBox="0 0 10 10"
            refX="8"
            refY="5"
            markerWidth="6"
            markerHeight="6"
            orient="auto-start-reverse"
          >
            <path d="M 0 1 L 10 5 L 0 9 z" fill={palette.muted} />
          </marker>
        </defs>
        {block.edges.slice(0, 12).map((edge, idx) => {
          const from = positions.get(edge.source);
          const to = positions.get(edge.target);
          if (!from || !to) return null;
          const mx = (from.x + to.x) / 2;
          const my = (from.y + to.y) / 2;
          return (
            <g key={idx}>
              <line
                x1={from.x}
                y1={from.y}
                x2={to.x}
                y2={to.y}
                stroke={palette.hairline}
                strokeWidth={1.75}
                markerEnd="url(#curiosity-arrow)"
              />
              {edge.label ? (
                <text
                  x={mx}
                  y={my - 4}
                  textAnchor="middle"
                  fontSize={10}
                  fill={palette.muted}
                >
                  {edge.label.slice(0, 18)}
                </text>
              ) : null}
            </g>
          );
        })}
        {nodes.map((node) => {
          const pos = positions.get(node.id);
          if (!pos) return null;
          const fill =
            node.role === "primary"
              ? palette.accent1
              : node.role === "secondary"
              ? palette.accent2
              : palette.elevated;
          const textColor = node.role === "muted" ? palette.ink : palette.surface;
          return (
            <g key={node.id} transform={`translate(${pos.x}, ${pos.y})`}>
              <rect
                x={-68}
                y={-18}
                width={136}
                height={36}
                rx={4}
                fill={fill}
                stroke={palette.hairline}
              />
              <text
                x={0}
                y={4}
                textAnchor="middle"
                fontSize={11}
                fontWeight={600}
                fill={textColor}
              >
                {node.label.slice(0, 20)}
              </text>
            </g>
          );
        })}
      </svg>
    </figure>
  );
}

export function HierarchyDiagramSvg({
  block,
  palette,
}: {
  block: HierarchyBlock;
  palette: PaletteTokens;
}) {
  const nodes = block.nodes.slice(0, 9);
  const depthMap = new Map<string, number>();
  const nodeMap = new Map(nodes.map((n) => [n.id, n]));

  const getDepth = (id: string, seen = new Set<string>()): number => {
    if (depthMap.has(id)) return depthMap.get(id)!;
    const node = nodeMap.get(id);
    if (!node || !node.parent_id || seen.has(id) || !nodeMap.has(node.parent_id)) {
      depthMap.set(id, 0);
      return 0;
    }
    seen.add(id);
    const d = getDepth(node.parent_id, seen) + 1;
    depthMap.set(id, d);
    return d;
  };
  nodes.forEach((n) => getDepth(n.id));

  const levels = new Map<number, typeof nodes>();
  nodes.forEach((n) => {
    const d = depthMap.get(n.id) ?? 0;
    const arr = levels.get(d) || [];
    arr.push(n);
    levels.set(d, arr);
  });

  const maxDepth = Math.max(...Array.from(levels.keys()), 0);
  const w = 560;
  const h = Math.max(170, (maxDepth + 1) * 76 + 24);
  const posMap = new Map<string, { x: number; y: number }>();

  Array.from(levels.entries()).forEach(([depth, rowNodes]) => {
    const y = 38 + depth * 74;
    rowNodes.forEach((n, idx) => {
      const x = ((idx + 1) / (rowNodes.length + 1)) * w;
      posMap.set(n.id, { x, y });
    });
  });

  return (
    <figure className="border-t pt-4" style={{ borderColor: palette.hairline }}>
      {block.title ? (
        <figcaption className="mb-2 text-sm font-semibold tracking-tight" style={{ color: palette.ink }}>
          {block.title}
        </figcaption>
      ) : null}
      <svg viewBox={`0 0 ${w} ${h}`} className="w-full h-auto" role="img" aria-label={block.title || "Hierarchy diagram"}>
        {nodes.map((n) => {
          if (!n.parent_id) return null;
          const pPos = posMap.get(n.parent_id);
          const cPos = posMap.get(n.id);
          if (!pPos || !cPos) return null;
          return (
            <line
              key={`edge-${n.id}`}
              x1={pPos.x}
              y1={pPos.y + 16}
              x2={cPos.x}
              y2={cPos.y - 16}
              stroke={palette.hairline}
              strokeWidth={1.75}
            />
          );
        })}
        {nodes.map((n) => {
          const pos = posMap.get(n.id);
          if (!pos) return null;
          const depth = depthMap.get(n.id) ?? 0;
          const isRoot = depth === 0;
          return (
            <g key={n.id} transform={`translate(${pos.x}, ${pos.y})`}>
              <rect
                x={-68}
                y={-16}
                width={136}
                height={32}
                rx={3}
                fill={isRoot ? palette.accent1 : palette.elevated}
                stroke={palette.hairline}
              />
              <text
                x={0}
                y={4}
                textAnchor="middle"
                fontSize={11}
                fontWeight={isRoot ? 700 : 500}
                fill={isRoot ? palette.surface : palette.ink}
              >
                {n.label.slice(0, 20)}
              </text>
            </g>
          );
        })}
      </svg>
    </figure>
  );
}
