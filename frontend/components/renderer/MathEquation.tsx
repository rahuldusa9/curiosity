"use client";

import React, { useMemo } from "react";
import katex from "katex";
import type { PaletteTokens } from "@/lib/design-tokens";

interface MathEquationProps {
  latex: string;
  caption?: string | null;
  variables?: Array<{ symbol: string; meaning: string }>;
  palette: PaletteTokens;
}

export function MathEquation({ latex, caption, variables = [], palette }: MathEquationProps) {
  const renderedHtml = useMemo(() => {
    try {
      return katex.renderToString(latex, {
        displayMode: true,
        throwOnError: false,
        strict: "warn",
        trust: false,
        maxSize: 20,
        maxExpand: 300,
      });
    } catch {
      return null;
    }
  }, [latex]);

  return (
    <figure
      className="my-1 border-y py-4"
      style={{ borderColor: palette.hairline }}
    >
      <div className="overflow-x-auto py-1">
        {renderedHtml ? (
          <div
            className="katex-display-wrap text-center"
            style={{ color: palette.ink }}
            dangerouslySetInnerHTML={{ __html: renderedHtml }}
          />
        ) : (
          <pre
            className="font-mono text-sm whitespace-pre-wrap text-center"
            style={{ color: palette.ink }}
          >
            {latex}
          </pre>
        )}
      </div>

      {caption ? (
        <figcaption
          className="mt-2 text-center text-sm leading-relaxed"
          style={{ color: palette.muted }}
        >
          {caption}
        </figcaption>
      ) : null}

      {variables.length > 0 ? (
        <dl
          className="mt-3 grid grid-cols-1 gap-x-6 gap-y-1.5 border-t pt-3 text-sm sm:grid-cols-2"
          style={{ borderColor: palette.hairline }}
        >
          {variables.slice(0, 8).map((v, idx) => (
            <div key={`${v.symbol}-${idx}`} className="flex items-baseline gap-2">
              <dt
                className="font-mono text-xs font-semibold shrink-0 px-1.5 py-0.5"
                style={{ backgroundColor: palette.accentSoft1, color: palette.accent1 }}
              >
                {v.symbol}
              </dt>
              <dd style={{ color: palette.muted }}>{v.meaning}</dd>
            </div>
          ))}
        </dl>
      ) : null}
    </figure>
  );
}
