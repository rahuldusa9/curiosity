"use client";

import React from "react";
import {
  resolveDensityGap,
  resolvePalette,
} from "@/lib/design-tokens";
import type { ContentBlock, DesignSpec } from "@/schemas/content";
import { BlockRenderer } from "@/components/renderer/BlockRenderer";

interface DynamicSlideRendererProps {
  design: DesignSpec;
  blocks: ContentBlock[];
  subjectLabel?: string;
  difficulty?: string;
  metaRight?: React.ReactNode;
  footer?: React.ReactNode;
}

export function DynamicSlideRenderer({
  design,
  blocks,
  subjectLabel,
  difficulty,
  metaRight,
  footer,
}: DynamicSlideRendererProps) {
  const palette = resolvePalette(design.palette);
  const gapClass = resolveDensityGap(design.density);

  // Separate leading heading/lead for split_feature on wider screens while keeping single linear flow on mobile
  const isSplit = design.composition === "split_feature" && blocks.length >= 3;
  const leadBlocks = isSplit ? blocks.slice(0, 2) : [];
  const bodyBlocks = isSplit ? blocks.slice(2) : blocks;

  return (
    <article
      className="flex min-h-full w-full flex-col justify-between transition-colors duration-300"
      style={{
        backgroundColor: palette.surface,
        color: palette.ink,
      }}
    >
      <div className="mx-auto flex w-full max-w-4xl flex-1 flex-col justify-center px-5 py-4 sm:px-8 sm:py-6">
        {(subjectLabel || difficulty || metaRight) && (
          <div
            className="mb-3.5 flex flex-wrap items-center justify-between gap-2 border-b pb-2 text-xs"
            style={{ borderColor: palette.hairline }}
          >
            <div className="flex items-center gap-2.5">
              {subjectLabel ? (
                <span
                  className="font-mono text-[11px] font-semibold uppercase tracking-[0.12em]"
                  style={{ color: palette.accent1 }}
                >
                  {subjectLabel}
                </span>
              ) : null}
              {difficulty ? (
                <span
                  className="font-mono text-[11px] uppercase tracking-wider"
                  style={{ color: palette.muted }}
                >
                  · {difficulty}
                </span>
              ) : null}
            </div>
            {metaRight}
          </div>
        )}

        {isSplit ? (
          <div className="grid grid-cols-1 gap-5 md:grid-cols-12 md:gap-8 items-start">
            <div className={`flex flex-col ${gapClass} md:col-span-5`}>
              {leadBlocks.map((block, idx) => (
                <BlockRenderer
                  key={`lead-${idx}`}
                  block={block}
                  design={design}
                  palette={palette}
                />
              ))}
            </div>
            <div className={`flex flex-col ${gapClass} md:col-span-7`}>
              {bodyBlocks.map((block, idx) => (
                <BlockRenderer
                  key={`body-${idx}`}
                  block={block}
                  design={design}
                  palette={palette}
                />
              ))}
            </div>
          </div>
        ) : (
          <div className={`flex flex-col ${gapClass}`}>
            {bodyBlocks.map((block, idx) => (
              <BlockRenderer
                key={`block-${idx}`}
                block={block}
                design={design}
                palette={palette}
              />
            ))}
          </div>
        )}

        {footer ? (
          <div className="mt-5 border-t pt-3" style={{ borderColor: palette.hairline }}>
            {footer}
          </div>
        ) : null}
      </div>
    </article>
  );
}
