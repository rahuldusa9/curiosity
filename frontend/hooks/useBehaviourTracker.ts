"use client";

import { useCallback, useEffect, useRef } from "react";
import { sendInteractionsBatch, type InteractionPayload } from "@/lib/api";
import type { DiscoverCard } from "@/schemas/content";

function makeEventId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return `evt_${crypto.randomUUID().replace(/-/g, "").slice(0, 20)}`;
  }
  return `evt_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 10)}`;
}

export function useBehaviourTracker(enabled: boolean) {
  const queueRef = useRef<InteractionPayload[]>([]);
  const activeCardRef = useRef<DiscoverCard | null>(null);
  const activeStartRef = useRef<number | null>(null);
  const accumulatedMsRef = useRef<number>(0);
  const maxScrollDepthRef = useRef<number>(0.15);
  const seenCardIdsRef = useRef<Set<string>>(new Set());

  const flush = useCallback(async () => {
    if (!enabled || queueRef.current.length === 0) {
      queueRef.current = [];
      return;
    }
    const batch = queueRef.current.splice(0, 30);
    try {
      await sendInteractionsBatch(batch);
    } catch {
      // Non-fatal: avoid disrupting reading UX on transient telemetry network errors
    }
  }, [enabled]);

  const finalizeCurrentCard = useCallback(() => {
    const card = activeCardRef.current;
    if (!card || !enabled) return;

    const now = performance.now();
    if (activeStartRef.current !== null && !document.hidden) {
      accumulatedMsRef.current += Math.max(0, now - activeStartRef.current);
    }
    activeStartRef.current = null;

    const totalMs = Math.round(accumulatedMsRef.current);
    const depth = Math.max(0, Math.min(1, maxScrollDepthRef.current));
    const isQuickSkip = totalMs < 2200 && depth < 0.25;
    const isRevisit = seenCardIdsRef.current.has(card.content_id);
    seenCardIdsRef.current.add(card.content_id);

    queueRef.current.push({
      event_id: makeEventId(),
      content_id: card.content_id,
      concept_id: card.concept_id,
      subject: card.subject,
      event_type: isRevisit ? "revisit" : isQuickSkip ? "quick_skip" : "dwell",
      active_ms: totalMs,
      estimated_read_seconds: card.estimated_read_seconds,
      word_count: card.word_count,
      scroll_depth: depth,
      is_revisit: isRevisit,
    });

    activeCardRef.current = null;
    accumulatedMsRef.current = 0;
    maxScrollDepthRef.current = 0.15;
  }, [enabled]);

  const setActiveCard = useCallback(
    (card: DiscoverCard | null) => {
      if (activeCardRef.current?.content_id === card?.content_id) return;
      finalizeCurrentCard();
      if (!card || !enabled) return;

      activeCardRef.current = card;
      accumulatedMsRef.current = 0;
      maxScrollDepthRef.current = 0.15;
      activeStartRef.current = document.hidden ? null : performance.now();

      queueRef.current.push({
        event_id: makeEventId(),
        content_id: card.content_id,
        concept_id: card.concept_id,
        subject: card.subject,
        event_type: "impression",
        active_ms: 0,
        estimated_read_seconds: card.estimated_read_seconds,
        word_count: card.word_count,
        scroll_depth: 0.1,
        is_revisit: seenCardIdsRef.current.has(card.content_id),
      });
    },
    [enabled, finalizeCurrentCard]
  );

  const reportScrollDepth = useCallback((contentId: string, ratio: number) => {
    if (activeCardRef.current?.content_id !== contentId) return;
    if (ratio > maxScrollDepthRef.current) {
      maxScrollDepthRef.current = Math.min(1, Math.max(0, ratio));
    }
  }, []);

  useEffect(() => {
    const onVisibility = () => {
      const now = performance.now();
      if (document.hidden) {
        if (activeStartRef.current !== null) {
          accumulatedMsRef.current += Math.max(0, now - activeStartRef.current);
          activeStartRef.current = null;
        }
        void flush();
      } else if (activeCardRef.current) {
        activeStartRef.current = now;
      }
    };

    const interval = setInterval(() => {
      void flush();
    }, 6500);

    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      clearInterval(interval);
      document.removeEventListener("visibilitychange", onVisibility);
      finalizeCurrentCard();
      void flush();
    };
  }, [finalizeCurrentCard, flush]);

  return {
    setActiveCard,
    reportScrollDepth,
    flush,
  };
}
