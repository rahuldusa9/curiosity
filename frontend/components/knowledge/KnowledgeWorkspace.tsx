"use client";

import React, { useEffect, useRef, useState } from "react";
import { ArrowLeft, Loader2, Sparkles } from "lucide-react";
import {
  ApiError,
  fetchKnowledgeCarousel,
  generateKnowledgeCarousel,
  listKnowledgeCarousels,
} from "@/lib/api";
import { cacheKnowledgeCarousel, readCachedCarousel } from "@/lib/indexeddb";
import { resolvePalette } from "@/lib/design-tokens";
import { useAppStore } from "@/stores/useAppStore";
import { DynamicSlideRenderer } from "@/components/renderer/DynamicSlideRenderer";

export function KnowledgeWorkspace() {
  const sessionReady = useAppStore((s) => s.sessionReady);
  const topicDraft = useAppStore((s) => s.knowledgeTopicDraft);
  const setTopicDraft = useAppStore((s) => s.setKnowledgeTopicDraft);
  const activeCarousel = useAppStore((s) => s.activeCarousel);
  const activePage = useAppStore((s) => s.activeCarouselPage);
  const viewMode = useAppStore((s) => s.knowledgeViewMode);
  const openCarousel = useAppStore((s) => s.openCarousel);
  const setActiveCarouselPage = useAppStore((s) => s.setActiveCarouselPage);
  const setViewMode = useAppStore((s) => s.setKnowledgeViewMode);

  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [recentList, setRecentList] = useState<
    Array<{
      carousel_id: string;
      topic: string;
      subject: string;
      difficulty: string;
      created_at: string;
    }>
  >([]);

  const horizontalRef = useRef<HTMLDivElement | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    if (!sessionReady || viewMode !== "input") return;
    listKnowledgeCarousels()
      .then(setRecentList)
      .catch(() => {
        // Non-fatal
      });
  }, [sessionReady, viewMode]);

  // Restore horizontal carousel reading position
  useEffect(() => {
    const el = horizontalRef.current;
    if (!el || viewMode !== "carousel" || !activeCarousel) return;
    if (activePage > 0) {
      el.scrollTo({
        left: activePage * el.clientWidth,
        behavior: "instant" as ScrollBehavior,
      });
    }
  }, [activeCarousel, activePage, viewMode]);

  // Track horizontal active page via scroll position without showing counters
  const handleCarouselScroll = () => {
    const el = horizontalRef.current;
    if (!el || el.clientWidth === 0) return;
    const idx = Math.round(el.scrollLeft / el.clientWidth);
    if (idx !== activePage && idx >= 0 && idx < 10) {
      setActiveCarouselPage(idx);
    }
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = topicDraft.trim();
    if (trimmed.length < 2) {
      setError("Enter a topic or question to explore.");
      return;
    }

    setGenerating(true);
    setError(null);
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const carousel = await generateKnowledgeCarousel(trimmed, controller.signal);
      await cacheKnowledgeCarousel(carousel);
      openCarousel(carousel, 0);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to generate this learning sequence right now. Your topic is preserved to retry."
      );
    } finally {
      setGenerating(false);
    }
  };

  const handleOpenSaved = async (carouselId: string) => {
    setError(null);
    const cached = await readCachedCarousel(carouselId);
    if (cached) {
      openCarousel(cached, activeCarousel?.carousel_id === carouselId ? activePage : 0);
      return;
    }
    try {
      const loaded = await fetchKnowledgeCarousel(carouselId);
      await cacheKnowledgeCarousel(loaded);
      openCarousel(loaded, 0);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load saved topic.");
    }
  };

  // Strict separation: Input screen and generated carousel never render simultaneously
  if (viewMode === "carousel" && activeCarousel) {
    const currentPalette = resolvePalette(
      activeCarousel.pages[activePage]?.design.palette || "ivory_charcoal"
    );

    return (
      <div
        className="relative flex h-full w-full flex-col overflow-hidden"
        style={{ backgroundColor: currentPalette.surface }}
      >
        <div
          className="flex h-10 shrink-0 items-center justify-between border-b px-4 sm:px-6"
          style={{
            borderColor: currentPalette.hairline,
            backgroundColor: currentPalette.surface,
            color: currentPalette.ink,
          }}
        >
          <button
            type="button"
            onClick={() => setViewMode("input")}
            className="inline-flex items-center gap-1.5 text-xs font-medium tracking-wide hover:opacity-75"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            <span>Topics</span>
          </button>
          <span
            className="truncate max-w-[65%] font-mono text-[11px]"
            style={{ color: currentPalette.muted }}
          >
            {activeCarousel.topic}
          </span>
        </div>

        <div
          ref={horizontalRef}
          onScroll={handleCarouselScroll}
          tabIndex={0}
          onKeyDown={(e) => {
            const el = horizontalRef.current;
            if (!el) return;
            if (e.key === "ArrowRight") {
              e.preventDefault();
              el.scrollBy({ left: el.clientWidth, behavior: "smooth" });
            } else if (e.key === "ArrowLeft") {
              e.preventDefault();
              el.scrollBy({ left: -el.clientWidth, behavior: "smooth" });
            }
          }}
          aria-label={`Knowledge carousel: ${activeCarousel.topic}`}
          className="flex flex-1 min-h-0 w-full snap-x snap-mandatory overflow-x-auto overflow-y-hidden scroll-smooth focus:outline-none no-scrollbar"
        >
          {activeCarousel.pages.map((page) => {
            const palette = resolvePalette(page.design.palette);
            return (
              <section
                key={page.page_index}
                data-page-index={page.page_index}
                className="h-full w-full shrink-0 snap-start snap-always overflow-y-auto"
                style={{ backgroundColor: palette.surface }}
              >
                <DynamicSlideRenderer
                  design={page.design}
                  blocks={page.blocks}
                  subjectLabel={page.pedagogical_role}
                  difficulty={activeCarousel.difficulty}
                />
              </section>
            );
          })}
        </div>
      </div>
    );
  }

  return (
    <div className="h-full w-full overflow-y-auto bg-[#FAF7F2] px-5 py-10 sm:px-8 sm:py-16">
      <div className="mx-auto max-w-2xl space-y-10">
        <header className="space-y-3">
          <div className="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-[#0F766E]">
            Deep Exploration
          </div>
          <h1 className="font-editorial text-[clamp(2rem,4.8vw,3rem)] font-semibold leading-[1.08] tracking-tight text-[#171717]">
            What do you want to learn?
          </h1>
          <p className="max-w-[52ch] text-base leading-relaxed text-[#57534E]">
            Enter any concept, mechanism, or historical turning point to compose a dedicated
            ten-page visual explanation.
          </p>
        </header>

        <form onSubmit={handleGenerate} className="space-y-4">
          <div className="flex flex-col gap-3 sm:flex-row">
            <input
              type="text"
              value={topicDraft}
              onChange={(e) => setTopicDraft(e.target.value)}
              placeholder="e.g. How does backpropagation work?"
              aria-label="Topic to learn"
              disabled={generating}
              className="flex-1 border border-[#D6CEC2] bg-white px-4 py-3.5 text-base text-[#171717] placeholder:text-[#8C847B] focus:border-[#171717] focus:outline-none disabled:opacity-60"
            />
            <button
              type="submit"
              disabled={generating || topicDraft.trim().length < 2}
              className="inline-flex items-center justify-center gap-2 bg-[#171717] px-6 py-3.5 text-sm font-semibold text-[#FAF7F2] transition-opacity disabled:opacity-45"
            >
              {generating ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Sparkles className="h-4 w-4" />
              )}
              <span>{generating ? "Composing 10 pages..." : "Generate"}</span>
            </button>
          </div>

          {generating ? (
            <div className="border-l-2 border-[#0F766E] bg-[#EDF1E7] px-4 py-3 space-y-2">
              <div className="flex items-center gap-2 font-mono text-xs font-semibold uppercase tracking-wider text-[#0F766E]">
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                <span>Building your 10-page sequence...</span>
              </div>
              <div className="h-2.5 w-2/3 animate-pulse bg-[#CEDCC9]" />
            </div>
          ) : null}

          {error ? <p className="text-sm font-medium text-[#991B1B]">{error}</p> : null}
        </form>

        {(activeCarousel || recentList.length > 0) && (
          <section className="space-y-3 border-t border-[#E4DDD3] pt-6">
            <div className="font-mono text-[11px] uppercase tracking-[0.12em] text-[#78716C]">
              Your generated topics
            </div>
            <div className="divide-y divide-[#E4DDD3] border-y border-[#E4DDD3]">
              {activeCarousel ? (
                <button
                  type="button"
                  onClick={() => setViewMode("carousel")}
                  className="flex w-full items-center justify-between py-3 text-left transition-colors hover:bg-[#F1ECE3]/60 px-2"
                >
                  <div>
                    <div className="text-sm font-semibold text-[#171717]">
                      {activeCarousel.topic}
                    </div>
                    <div className="font-mono text-[11px] text-[#0F766E]">
                      Resume open sequence
                    </div>
                  </div>
                  <span className="font-mono text-xs text-[#57534E]">
                    {activeCarousel.subject}
                  </span>
                </button>
              ) : null}
              {recentList
                .filter((item) => item.carousel_id !== activeCarousel?.carousel_id)
                .map((item) => (
                  <button
                    key={item.carousel_id}
                    type="button"
                    onClick={() => void handleOpenSaved(item.carousel_id)}
                    className="flex w-full items-center justify-between py-3 text-left transition-colors hover:bg-[#F1ECE3]/60 px-2"
                  >
                    <div>
                      <div className="text-sm font-medium text-[#171717]">
                        {item.topic}
                      </div>
                      <div className="font-mono text-[11px] text-[#78716C]">
                        {item.difficulty}
                      </div>
                    </div>
                    <span className="font-mono text-xs text-[#57534E]">{item.subject}</span>
                  </button>
                ))}
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
