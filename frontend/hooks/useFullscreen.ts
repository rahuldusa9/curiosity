"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useAppStore } from "@/stores/useAppStore";

export function useFullscreen() {
  const isFullscreen = useAppStore((s) => s.isFullscreen);
  const setFullscreen = useAppStore((s) => s.setFullscreen);
  const [revealExit, setRevealExit] = useState(false);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const flashExitControl = useCallback(() => {
    setRevealExit(true);
    if (timerRef.current) clearTimeout(timerRef.current);
    timerRef.current = setTimeout(() => setRevealExit(false), 2600);
  }, []);

  const enterFullscreen = useCallback(async () => {
    setFullscreen(true);
    flashExitControl();
    try {
      if (document.documentElement.requestFullscreen && !document.fullscreenElement) {
        await document.documentElement.requestFullscreen();
      }
    } catch {
      // Immersive CSS fallback stays active when native Fullscreen API is unavailable
    }
  }, [flashExitControl, setFullscreen]);

  const exitFullscreen = useCallback(async () => {
    setFullscreen(false);
    setRevealExit(false);
    try {
      if (document.fullscreenElement && document.exitFullscreen) {
        await document.exitFullscreen();
      }
    } catch {
      // Ignore
    }
  }, [setFullscreen]);

  const toggleFullscreen = useCallback(() => {
    if (isFullscreen) {
      void exitFullscreen();
    } else {
      void enterFullscreen();
    }
  }, [enterFullscreen, exitFullscreen, isFullscreen]);

  useEffect(() => {
    const onFsChange = () => {
      if (!document.fullscreenElement && useAppStore.getState().isFullscreen) {
        // Keep user's fullscreen choice only if triggered via CSS fallback; sync if user pressed Esc in native FS
        setFullscreen(false);
        setRevealExit(false);
      }
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && useAppStore.getState().isFullscreen) {
        void exitFullscreen();
      } else if (
        (e.key === "f" || e.key === "F") &&
        !(e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement)
      ) {
        toggleFullscreen();
      }
    };
    document.addEventListener("fullscreenchange", onFsChange);
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("fullscreenchange", onFsChange);
      window.removeEventListener("keydown", onKeyDown);
      if (timerRef.current) clearTimeout(timerRef.current);
    };
  }, [exitFullscreen, setFullscreen, toggleFullscreen]);

  return {
    isFullscreen,
    revealExit,
    flashExitControl,
    enterFullscreen,
    exitFullscreen,
    toggleFullscreen,
  };
}
