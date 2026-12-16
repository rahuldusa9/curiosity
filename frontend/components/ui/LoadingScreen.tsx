"use client";

import React from "react";
import { Loader2, RefreshCw } from "lucide-react";

interface LoadingScreenProps {
  label?: string;
  title?: string;
  subtitle?: string;
  error?: string | null;
  onRetry?: () => void;
}

export function LoadingScreen({
  label = "Preparing Curiosity",
  title = "Loading your experience...",
  subtitle = "Setting up your personalized feed and reading preferences.",
  error = null,
  onRetry,
}: LoadingScreenProps) {
  return (
    <div className="flex h-full w-full items-center justify-center bg-[#FAF7F2] px-6 text-[#171717]">
      <div className="w-full max-w-md space-y-5 border-t-2 border-[#B45309] pt-6">
        {error ? (
          <>
            <div className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-[#991B1B]">
              Connection Issue
            </div>
            <h2 className="font-editorial text-2xl font-semibold text-[#171717]">
              Could not reach Curiosity
            </h2>
            <p className="text-sm leading-relaxed text-[#57534E]">{error}</p>
            {onRetry ? (
              <button
                type="button"
                onClick={onRetry}
                className="inline-flex items-center gap-2 bg-[#171717] px-5 py-2.5 text-sm font-medium text-[#FAF7F2]"
              >
                <RefreshCw className="h-4 w-4" />
                <span>Try again</span>
              </button>
            ) : null}
          </>
        ) : (
          <>
            <div className="flex items-center gap-2.5 font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-[#B45309]">
              <Loader2 className="h-4 w-4 animate-spin" />
              <span>{label}</span>
            </div>
            <h2 className="font-editorial text-2xl font-semibold text-[#171717]">
              {title}
            </h2>
            <p className="text-sm leading-relaxed text-[#57534E]">{subtitle}</p>
            <div className="space-y-2.5 pt-1 animate-pulse">
              <div className="h-3 w-4/5 bg-[#E4DDD3]" />
              <div className="h-3 w-full bg-[#E4DDD3]" />
              <div className="h-3 w-2/3 bg-[#E4DDD3]" />
            </div>
          </>
        )}
      </div>
    </div>
  );
}
