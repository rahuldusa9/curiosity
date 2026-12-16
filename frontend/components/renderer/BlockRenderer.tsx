"use client";

import React from "react";
import { resolveHeadingSizeClass, type PaletteTokens } from "@/lib/design-tokens";
import type { ContentBlock, DesignSpec } from "@/schemas/content";
import { MathEquation } from "@/components/renderer/MathEquation";
import {
  BarChartSvg,
  HierarchyDiagramSvg,
  LineChartSvg,
  ProcessFlowDiagram,
  RelationshipDiagramSvg,
  ScatterChartSvg,
} from "@/components/renderer/ChartsAndDiagrams";

interface BlockRendererProps {
  block: ContentBlock;
  design: DesignSpec;
  palette: PaletteTokens;
}

export function BlockRenderer({ block, design, palette }: BlockRendererProps) {
  switch (block.type) {
    case "heading": {
      const headingClass = resolveHeadingSizeClass(design.heading_scale, block.text.length);
      return (
        <header className="space-y-2">
          {block.eyebrow ? (
            <div
              className="font-mono text-[11px] font-semibold uppercase tracking-[0.14em]"
              style={{ color: palette.accent1 }}
            >
              {block.eyebrow}
            </div>
          ) : null}
          <h1
            className={`font-editorial font-semibold ${headingClass}`}
            style={{ color: palette.ink }}
          >
            {block.text}
          </h1>
        </header>
      );
    }

    case "subheading":
      return (
        <h2
          className="font-editorial text-[clamp(1.12rem,2vw,1.35rem)] font-semibold leading-snug tracking-tight pt-1"
          style={{ color: palette.ink }}
        >
          {block.text}
        </h2>
      );

    case "paragraph":
      return (
        <p
          className="max-w-[64ch] text-[clamp(0.98rem,1.2vw,1.075rem)] leading-[1.65]"
          style={{ color: palette.ink }}
        >
          {block.text}
        </p>
      );

    case "rich_text":
      return (
        <p
          className="max-w-[64ch] text-[clamp(0.98rem,1.2vw,1.075rem)] leading-[1.65]"
          style={{ color: palette.ink }}
        >
          {block.segments.map((seg, i) => {
            if (seg.style === "strong") {
              return (
                <strong key={i} className="font-semibold">
                  {seg.text}
                </strong>
              );
            }
            if (seg.style === "italic") {
              return (
                <em key={i} className="italic">
                  {seg.text}
                </em>
              );
            }
            if (seg.style === "code") {
              return (
                <code
                  key={i}
                  className="mx-0.5 px-1.5 py-0.5 font-mono text-[0.88em]"
                  style={{ backgroundColor: palette.elevated, color: palette.accent1 }}
                >
                  {seg.text}
                </code>
              );
            }
            if (seg.style === "accent") {
              return (
                <span key={i} className="font-medium" style={{ color: palette.accent1 }}>
                  {seg.text}
                </span>
              );
            }
            return <React.Fragment key={i}>{seg.text}</React.Fragment>;
          })}
        </p>
      );

    case "highlight":
      return (
        <blockquote
          className="border-l-[3px] pl-4 py-2"
          style={{
            borderColor: palette.accent1,
            backgroundColor: palette.accentSoft1,
          }}
        >
          {block.label ? (
            <div
              className="mb-1 font-mono text-[11px] font-semibold uppercase tracking-[0.12em]"
              style={{ color: palette.accent1 }}
            >
              {block.label}
            </div>
          ) : null}
          <p
            className="font-editorial text-[clamp(1.04rem,1.4vw,1.2rem)] leading-[1.52]"
            style={{ color: palette.ink }}
          >
            {block.text}
          </p>
        </blockquote>
      );

    case "metric_callout":
      return (
        <div
          className="border-y py-4 flex flex-col gap-1 sm:flex-row sm:items-baseline sm:justify-between"
          style={{ borderColor: palette.hairline }}
        >
          <div className="flex items-baseline gap-3">
            <span
              className="font-editorial text-[clamp(2.1rem,4.5vw,3rem)] font-semibold leading-none tracking-tight"
              style={{ color: palette.accent1 }}
            >
              {block.value}
            </span>
            <span className="text-sm font-semibold" style={{ color: palette.ink }}>
              {block.label}
            </span>
          </div>
          {block.context ? (
            <p className="text-sm max-w-[38ch]" style={{ color: palette.muted }}>
              {block.context}
            </p>
          ) : null}
        </div>
      );

    case "ordered_list":
      return (
        <div className="space-y-2 max-w-[64ch]">
          {block.title ? (
            <div className="text-sm font-semibold" style={{ color: palette.ink }}>
              {block.title}
            </div>
          ) : null}
          <ol className="space-y-2">
            {block.items.map((item, idx) => (
              <li key={idx} className="flex gap-3 text-[0.98rem] leading-[1.6]" style={{ color: palette.ink }}>
                <span
                  className="font-mono text-xs font-semibold pt-1 shrink-0"
                  style={{ color: palette.accent1 }}
                >
                  {String(idx + 1).padStart(2, "0")}
                </span>
                <span>{item}</span>
              </li>
            ))}
          </ol>
        </div>
      );

    case "unordered_list":
      return (
        <div className="space-y-2 max-w-[64ch]">
          {block.title ? (
            <div className="text-sm font-semibold" style={{ color: palette.ink }}>
              {block.title}
            </div>
          ) : null}
          <ul className="space-y-1.5">
            {block.items.map((item, idx) => (
              <li key={idx} className="flex gap-2.5 text-[0.98rem] leading-[1.6]" style={{ color: palette.ink }}>
                <span
                  aria-hidden="true"
                  className="mt-2.5 h-1.5 w-1.5 shrink-0"
                  style={{ backgroundColor: palette.accent1 }}
                />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
      );

    case "comparison":
      return (
        <div className="space-y-3">
          {block.title ? (
            <div className="text-sm font-semibold tracking-tight" style={{ color: palette.ink }}>
              {block.title}
            </div>
          ) : null}
          <div
            className={`grid grid-cols-1 gap-4 ${
              block.columns.length === 3 ? "md:grid-cols-3" : "md:grid-cols-2"
            }`}
          >
            {block.columns.map((col, idx) => {
              const colAccent = idx % 2 === 0 ? palette.accent1 : palette.accent2;
              return (
                <div
                  key={`${col.heading}-${idx}`}
                  className="border-t-2 pt-3 space-y-2"
                  style={{ borderColor: colAccent }}
                >
                  <div className="text-sm font-semibold" style={{ color: colAccent }}>
                    {col.heading}
                  </div>
                  <p className="text-[0.94rem] leading-relaxed" style={{ color: palette.ink }}>
                    {col.body}
                  </p>
                  {col.points.length > 0 ? (
                    <ul className="space-y-1 pt-1">
                      {col.points.map((pt, pIdx) => (
                        <li
                          key={pIdx}
                          className="text-xs leading-relaxed"
                          style={{ color: palette.muted }}
                        >
                          — {pt}
                        </li>
                      ))}
                    </ul>
                  ) : null}
                </div>
              );
            })}
          </div>
        </div>
      );

    case "example":
      return (
        <aside
          className="p-4 border-l-2 space-y-1.5"
          style={{
            backgroundColor: palette.elevated,
            borderColor: palette.accent2,
          }}
        >
          <div
            className="font-mono text-[11px] font-semibold uppercase tracking-[0.1em]"
            style={{ color: palette.accent2 }}
          >
            {block.title}
          </div>
          <p className="text-[0.96rem] leading-[1.6]" style={{ color: palette.ink }}>
            {block.body}
          </p>
          {block.takeaway ? (
            <p className="text-xs font-medium pt-1" style={{ color: palette.muted }}>
              {block.takeaway}
            </p>
          ) : null}
        </aside>
      );

    case "timeline":
      return (
        <div className="space-y-3">
          {block.title ? (
            <div className="text-sm font-semibold tracking-tight" style={{ color: palette.ink }}>
              {block.title}
            </div>
          ) : null}
          <ol className="border-l pl-4 space-y-4" style={{ borderColor: palette.hairline }}>
            {block.events.map((ev, idx) => (
              <li key={`${ev.marker}-${idx}`} className="relative">
                <span
                  aria-hidden="true"
                  className="absolute -left-[21px] top-1.5 h-2.5 w-2.5 rounded-full"
                  style={{ backgroundColor: idx % 2 === 0 ? palette.accent1 : palette.accent2 }}
                />
                <div
                  className="font-mono text-xs font-semibold"
                  style={{ color: palette.accent1 }}
                >
                  {ev.marker}
                </div>
                <div className="text-sm font-semibold" style={{ color: palette.ink }}>
                  {ev.title}
                </div>
                <p className="text-sm leading-relaxed mt-0.5" style={{ color: palette.muted }}>
                  {ev.detail}
                </p>
              </li>
            ))}
          </ol>
        </div>
      );

    case "equation":
      return (
        <MathEquation
          latex={block.latex}
          caption={block.caption}
          variables={block.variables}
          palette={palette}
        />
      );

    case "code":
      return (
        <figure className="space-y-1.5">
          <div
            className="flex items-center justify-between px-3 py-1.5 text-[11px] font-mono uppercase tracking-wider"
            style={{ backgroundColor: palette.elevated, color: palette.muted }}
          >
            <span>{block.language}</span>
            <span>Read-only snippet</span>
          </div>
          <pre
            className="overflow-x-auto p-3.5 font-mono text-[0.83rem] leading-[1.55] border"
            style={{
              backgroundColor: palette.isDark ? "#080C14" : "#1B1B1D",
              color: "#E7ECEF",
              borderColor: palette.hairline,
            }}
          >
            <code>{block.code}</code>
          </pre>
          {block.caption ? (
            <figcaption className="text-xs" style={{ color: palette.muted }}>
              {block.caption}
            </figcaption>
          ) : null}
        </figure>
      );

    case "table":
      return (
        <div className="overflow-x-auto border-y py-2" style={{ borderColor: palette.hairline }}>
          {block.caption ? (
            <div className="mb-2 text-xs font-semibold uppercase tracking-wider" style={{ color: palette.muted }}>
              {block.caption}
            </div>
          ) : null}
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b" style={{ borderColor: palette.hairline }}>
                {block.headers.map((h, idx) => (
                  <th
                    key={idx}
                    className="py-2 pr-4 font-semibold"
                    style={{ color: palette.ink }}
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {block.rows.map((row, rIdx) => (
                <tr key={rIdx} className="border-b last:border-b-0" style={{ borderColor: palette.hairline }}>
                  {row.map((cell, cIdx) => (
                    <td key={cIdx} className="py-2 pr-4 align-top" style={{ color: palette.muted }}>
                      {cell}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );

    case "bar_chart":
      return <BarChartSvg block={block} palette={palette} />;

    case "line_chart":
      return <LineChartSvg block={block} palette={palette} />;

    case "scatter_chart":
      return <ScatterChartSvg block={block} palette={palette} />;

    case "process_flow":
      return <ProcessFlowDiagram block={block} palette={palette} />;

    case "relationship_diagram":
      return <RelationshipDiagramSvg block={block} palette={palette} />;

    case "hierarchy_diagram":
      return <HierarchyDiagramSvg block={block} palette={palette} />;

    case "grid":
      return (
        <div
          className={`grid grid-cols-1 gap-4 ${
            block.columns === 3 ? "md:grid-cols-3" : "sm:grid-cols-2"
          }`}
        >
          {block.items.map((item, idx) => (
            <div
              key={`${item.title}-${idx}`}
              className="border-t pt-3 space-y-1"
              style={{ borderColor: palette.hairline }}
            >
              {item.tag ? (
                <div
                  className="font-mono text-[10px] font-semibold uppercase tracking-wider"
                  style={{ color: palette.accent1 }}
                >
                  {item.tag}
                </div>
              ) : null}
              <div className="text-sm font-semibold" style={{ color: palette.ink }}>
                {item.title}
              </div>
              <p className="text-sm leading-relaxed" style={{ color: palette.muted }}>
                {item.body}
              </p>
            </div>
          ))}
        </div>
      );

    case "divider":
      return (
        <div className="flex items-center gap-3 py-1">
          <div className="h-px flex-1" style={{ backgroundColor: palette.hairline }} />
          {block.label ? (
            <span
              className="font-mono text-[10px] uppercase tracking-[0.14em]"
              style={{ color: palette.muted }}
            >
              {block.label}
            </span>
          ) : null}
          <div className="h-px flex-1" style={{ backgroundColor: palette.hairline }} />
        </div>
      );

    case "summary":
      return (
        <div
          className="border-t-2 pt-3 space-y-1"
          style={{ borderColor: palette.accent1 }}
        >
          <div
            className="font-mono text-[11px] font-semibold uppercase tracking-[0.1em]"
            style={{ color: palette.accent1 }}
          >
            {block.title}
          </div>
          <p className="text-[0.97rem] leading-[1.6]" style={{ color: palette.ink }}>
            {block.text}
          </p>
        </div>
      );

    default:
      return null;
  }
}
