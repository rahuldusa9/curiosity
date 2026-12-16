"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { Loader2, RefreshCw } from "lucide-react";
import { ApiError, fetchFeed, generateMoreFeed } from "@/lib/api";
import { cacheDiscoverCards, readCachedDiscoverCards } from "@/lib/indexeddb";
import { resolvePalette } from "@/lib/design-tokens";
import { useAppStore } from "@/stores/useAppStore";
import { useBehaviourTracker } from "@/hooks/useBehaviourTracker";
import { DynamicSlideRenderer } from "@/components/renderer/DynamicSlideRenderer";

export function DiscoverFeed() {
  const sessionReady = useAppStore((s) => s.sessionReady);
  const preferences = useAppStore((s) => s.preferences);
  const cards = useAppStore((s) => s.discoverCards);
  const activeIndex = useAppStore((s) => s.discoverActiveIndex);
  const setCards = useAppStore((s) => s.setDiscoverCards);
  const appendCards = useAppStore((s) => s.appendDiscoverCards);
  const setActiveIndex = useAppStore((s) => s.setDiscoverActiveIndex);

  const [initialLoading, setInitialLoading] = useState(false);
  const [fetchingMore, setFetchingMore] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const containerRef = useRef<HTMLDivElement | null>(null);
  const cardElsRef = useRef<Map<string, HTMLDivElement>>(new Map());
  const abortRef = useRef<AbortController | null>(null);
  const restoredPositionRef = useRef(false);
  const initialInFlightRef = useRef(false);
  const prefetchInFlightRef = useRef(false);
  const lastPrefetchLenRef = useRef<number>(-1);

  const trackingEnabled = preferences?.personalization_enabled ?? true;
  const tracker = useBehaviourTracker(trackingEnabled);

  const loadInitial = useCallback(async () => {
    if (!sessionReady || initialInFlightRef.current) return;
    if (useAppStore.getState().discoverCards.length > 0) return;

    initialInFlightRef.current = true;
    setInitialLoading(true);
    setErrorMsg(null);
    const controller = new AbortController();
    abortRef.current = controller;

    // Surface cached cards immediately if available while fresh personalized batch loads
    const cached = await readCachedDiscoverCards(8);
    if (cached.length > 0 && useAppStore.getState().discoverCards.length === 0) {
      setCards(cached);
    }

    try {
      // Request 5 crisp single-screen facts/concepts in one batch, passing recent headings
      const res = await fetchFeed({
        limit: 5,
        excludeIds: cached.map((c) => c.content_id),
        avoidHeadings: cached.slice(-20).map((c) => c.concept),
        signal: controller.signal,
      });
      if (res.items.length > 0) {
        if (useAppStore.getState().discoverCards.length === 0) {
          setCards(res.items);
        } else {
          appendCards(res.items);
        }
        await cacheDiscoverCards(res.items);
      }
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      if (useAppStore.getState().discoverCards.length === 0) {
        setErrorMsg(
          err instanceof ApiError
            ? err.message
            : "Unable to load your personalized feed right now."
        );
      }
    } finally {
      initialInFlightRef.current = false;
      setInitialLoading(false);
    }
  }, [appendCards, sessionReady, setCards]);

  useEffect(() => {
    void loadInitial();
    return () => {
      abortRef.current?.abort();
    };
  }, [loadInitial]);

  // Restore vertical reading position when returning to Discover
  useEffect(() => {
    const container = containerRef.current;
    if (!container || restoredPositionRef.current || cards.length === 0) return;
    const clampedIdx = Math.min(activeIndex, cards.length - 1);
    if (clampedIdx > 0) {
      container.scrollTo({
        top: clampedIdx * container.clientHeight,
        behavior: "instant" as ScrollBehavior,
      });
    }
    restoredPositionRef.current = true;
  }, [activeIndex, cards.length]);

  // Prefetch small upcoming buffer ONLY once per card count when reaching the final card
  const prefetchMore = useCallback(async () => {
    if (prefetchInFlightRef.current || fetchingMore || !sessionReady) return;
    const currentCards = useAppStore.getState().discoverCards;
    if (currentCards.length === 0) return;

    prefetchInFlightRef.current = true;
    lastPrefetchLenRef.current = currentCards.length;
    setFetchingMore(true);
    setErrorMsg(null);
    try {
      const res = await generateMoreFeed({
        count: 5,
        excludeIds: currentCards.map((c) => c.content_id),
        avoidHeadings: currentCards.slice(-20).map((c) => c.concept),
      });
      if (res.items.length > 0) {
        appendCards(res.items);
        await cacheDiscoverCards(res.items);
      }
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError
          ? err.message
          : "Could not load upcoming concepts. Tap retry below."
      );
    } finally {
      prefetchInFlightRef.current = false;
      setFetchingMore(false);
    }
  }, [appendCards, fetchingMore, sessionReady]);

  useEffect(() => {
    if (
      cards.length > 0 &&
      activeIndex >= cards.length - 1 &&
      lastPrefetchLenRef.current !== cards.length &&
      !fetchingMore &&
      !errorMsg
    ) {
      void prefetchMore();
    }
  }, [activeIndex, cards.length, errorMsg, fetchingMore, prefetchMore]);

  // Observe active full-screen card using IntersectionObserver
  useEffect(() => {
    const container = containerRef.current;
    if (!container || cards.length === 0) return;

    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting && entry.intersectionRatio >= 0.6) {
            const idxAttr = entry.target.getAttribute("data-card-index");
            if (idxAttr === null) continue;
            const idx = Number(idxAttr);
            setActiveIndex(idx);
            const activeCard = cards[idx];
            if (activeCard) {
              tracker.setActiveCard(activeCard);
            }
          }
        }
      },
      { root: container, threshold: 0.65 }
    );

    cards.forEach((c) => {
      const el = cardElsRef.current.get(c.content_id);
      if (el) observer.observe(el);
    });

    return () => observer.disconnect();
  }, [cards, setActiveIndex, tracker]);

  // Accessible keyboard navigation (PageDown/ArrowDown/ArrowUp when at scroll boundary)
  const handleKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    const container = containerRef.current;
    if (!container) return;
    if (e.key === "PageDown") {
      e.preventDefault();
      container.scrollBy({ top: container.clientHeight, behavior: "smooth" });
    } else if (e.key === "PageUp") {
      e.preventDefault();
      container.scrollBy({ top: -container.clientHeight, behavior: "smooth" });
    }
  };

  if (initialLoading && cards.length === 0) {
    return (
      <div className="flex h-full w-full items-center justify-center bg-[#FAF7F2] px-6">
        <div className="w-full max-w-lg space-y-5 border-t-2 border-[#B45309] pt-6">
          <div className="flex items-center gap-2.5 font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-[#B45309]">
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>Loading 5 facts for you...</span>
          </div>
          <h2 className="font-editorial text-2xl font-semibold text-[#171717]">
            Curating your Discover stream
          </h2>
          <div className="space-y-2.5 animate-pulse">
            <div className="h-3.5 w-5/6 bg-[#E4DDD3]" />
            <div className="h-3.5 w-full bg-[#E4DDD3]" />
            <div className="h-3.5 w-2/3 bg-[#E4DDD3]" />
          </div>
        </div>
      </div>
    );
  }

  if (errorMsg && cards.length === 0) {
    return (
      <div className="flex h-full w-full items-center justify-center bg-[#FAF7F2] px-6">
        <div className="max-w-md space-y-4 border-t-2 border-[#B45309] pt-5">
          <div className="font-mono text-[11px] uppercase tracking-[0.14em] text-[#991B1B]">
            Feed unavailable
          </div>
          <p className="text-base leading-relaxed text-[#171717]">{errorMsg}</p>
          <button
            type="button"
            onClick={() => void loadInitial()}
            className="inline-flex items-center gap-2 bg-[#171717] px-4 py-2.5 text-sm font-medium text-[#FAF7F2]"
          >
            <RefreshCw className="h-4 w-4" />
            <span>Retry</span>
          </button>
        </div>
      </div>
    );
  }

  return (
    <div
      ref={containerRef}
      tabIndex={0}
      onKeyDown={handleKeyDown}
      aria-label="Discover personalized knowledge feed"
      className="h-full w-full snap-y snap-mandatory overflow-y-auto overscroll-y-contain scroll-smooth focus:outline-none no-scrollbar"
    >
      {cards.map((card, idx) => {
        const palette = resolvePalette(card.design.palette);
        const shouldMountRich = Math.abs(idx - activeIndex) <= 2;

        return (
          <section
            key={card.content_id}
            data-card-index={idx}
            data-content-id={card.content_id}
            ref={(el) => {
              if (el) {
                cardElsRef.current.set(card.content_id, el as HTMLDivElement);
              } else {
                cardElsRef.current.delete(card.content_id);
              }
            }}
            onScroll={(e) => {
              const target = e.currentTarget;
              const scrollable = target.scrollHeight - target.clientHeight;
              const ratio = scrollable > 20 ? target.scrollTop / scrollable : 1;
              tracker.reportScrollDepth(card.content_id, ratio);
            }}
            className="h-full w-full shrink-0 snap-start snap-always overflow-y-auto"
            style={{ backgroundColor: palette.surface }}
          >
            {shouldMountRich ? (
              <DynamicSlideRenderer
                design={card.design}
                blocks={card.blocks}
                subjectLabel={card.subject}
                difficulty={card.difficulty}
                metaRight={
                  <span
                    className="font-mono text-[11px]"
                    style={{ color: palette.muted }}
                  >
                    ~{Math.max(1, Math.round(card.estimated_read_seconds / 60))} min read
                  </span>
                }
                footer={
                  card.related_concepts.filter(
                    (rel) => rel.toLowerCase() !== card.subject.toLowerCase()
                  ).length > 0 ? (
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div className="flex flex-wrap items-center gap-2 text-xs">
                        <span
                          className="font-mono text-[10px] uppercase tracking-wider"
                          style={{ color: palette.muted }}
                        >
                          Connected ideas:
                        </span>
                        {card.related_concepts
                          .filter((rel) => rel.toLowerCase() !== card.subject.toLowerCase())
                          .slice(0, 4)
                          .map((rel) => (
                            <span
                              key={rel}
                              className="border px-2 py-0.5 text-xs"
                              style={{ borderColor: palette.hairline, color: palette.ink }}
                            >
                              {rel}
                            </span>
                          ))}
                      </div>
                    </div>
                  ) : undefined
                }
              />
            ) : (
              <div className="mx-auto max-w-4xl px-6 py-10">
                <h2 className="font-editorial text-2xl font-semibold" style={{ color: palette.ink }}>
                  {card.concept}
                </h2>
              </div>
            )}

            {idx === cards.length - 1 && (fetchingMore || errorMsg) ? (
              <div
                className="mx-auto max-w-4xl px-5 pb-4 sm:px-8"
                style={{ color: palette.muted }}
              >
                {fetchingMore ? (
                  <div className="inline-flex items-center gap-2 font-mono text-xs uppercase tracking-wider">
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    <span>Loading 5 more facts...</span>
                  </div>
                ) : errorMsg ? (
                  <div className="flex items-center justify-between gap-4 border-t pt-3" style={{ borderColor: palette.hairline }}>
                    <span className="text-xs">{errorMsg}</span>
                    <button
                      type="button"
                      onClick={() => {
                        setErrorMsg(null);
                        void prefetchMore();
                      }}
                      className="inline-flex items-center gap-1.5 border px-3 py-1.5 text-xs font-medium"
                      style={{ borderColor: palette.ink, color: palette.ink }}
                    >
                      <RefreshCw className="h-3.5 w-3.5" />
                      <span>Retry</span>
                    </button>
                  </div>
                ) : null}
              </div>
            ) : null}
          </section>
        );
      })}
      {fetchingMore ? (
        <section className="flex h-full w-full shrink-0 snap-start snap-always items-center justify-center bg-[#FAF7F2] px-6">
          <div className="w-full max-w-md space-y-4 border-t-2 border-[#B45309] pt-5">
            <div className="flex items-center gap-2 font-mono text-xs font-semibold uppercase tracking-[0.14em] text-[#B45309]">
              <Loader2 className="h-4 w-4 animate-spin" />
              <span>Loading next 5 facts...</span>
            </div>
            <div className="space-y-2.5 animate-pulse">
              <div className="h-4 w-3/4 bg-[#E4DDD3]" />
              <div className="h-3.5 w-full bg-[#E4DDD3]" />
              <div className="h-3.5 w-5/6 bg-[#E4DDD3]" />
            </div>
          </div>
        </section>
      ) : null}
    </div>
  );
}
