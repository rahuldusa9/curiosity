"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { BookOpen, Compass, Maximize2, Minimize2, SlidersHorizontal } from "lucide-react";
import { initSession, type SessionAccountResult } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";
import { useFullscreen } from "@/hooks/useFullscreen";
import { LoadingScreen } from "@/components/ui/LoadingScreen";
import { OnboardingGate } from "@/components/ui/OnboardingGate";

const NAV_ITEMS = [
  { href: "/discover", label: "Discover", icon: Compass },
  { href: "/knowledge", label: "Knowledge", icon: BookOpen },
  { href: "/personalize", label: "Personalize", icon: SlidersHorizontal },
] as const;

export function CuriosityMark() {
  return (
    <svg
      width="22"
      height="22"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
      className="shrink-0"
    >
      <circle cx="12" cy="12" r="9.5" stroke="currentColor" strokeWidth="1.6" />
      <path
        d="M14.8 9.2L10.2 10.2L9.2 14.8L13.8 13.8L14.8 9.2Z"
        fill="currentColor"
      />
    </svg>
  );
}

let _sessionInitPromise: Promise<SessionAccountResult> | null = null;

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const sessionReady = useAppStore((s) => s.sessionReady);
  const preferences = useAppStore((s) => s.preferences);
  const setSession = useAppStore((s) => s.setSession);
  const [sessionError, setSessionError] = useState<string | null>(null);
  const { isFullscreen, revealExit, flashExitControl, toggleFullscreen, exitFullscreen } =
    useFullscreen();

  const startSession = useCallback(() => {
    setSessionError(null);
    if (!_sessionInitPromise) {
      _sessionInitPromise = initSession().finally(() => {
        _sessionInitPromise = null;
      });
    }
    return _sessionInitPromise
      .then((res) => {
        setSession(res.user_id, res.preferences, {
          isAuthenticated: res.is_authenticated,
          email: res.email,
          displayName: res.display_name,
        });
      })
      .catch((err) => {
        setSessionError(
          err instanceof Error ? err.message : "Could not connect to Curiosity server."
        );
      });
  }, [setSession]);

  useEffect(() => {
    if (!sessionReady) {
      void startSession();
    }
  }, [sessionReady, startSession]);

  useEffect(() => {
    if (typeof window !== "undefined" && "serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {
        // Non-fatal
      });
    }
  }, []);

  const showOnboarding =
    sessionReady && preferences !== null && !preferences.onboarding_completed;

  return (
    <div
      className={`flex h-[100dvh] w-full flex-col overflow-hidden bg-[#FAF7F2] text-[#171717] ${
        isFullscreen ? "fixed inset-0 z-50" : ""
      }`}
      onClick={() => {
        if (isFullscreen) {
          flashExitControl();
        }
      }}
    >
      {!isFullscreen && (
        <header className="flex h-12 shrink-0 items-center justify-between border-b border-[#E4DDD3] bg-[#FAF7F2]/95 px-4 sm:px-6 backdrop-blur-sm">
          <Link
            href="/discover"
            className="flex items-center gap-2 text-[#171717] focus:outline-none"
          >
            <CuriosityMark />
            <span className="font-editorial text-lg font-semibold tracking-tight">
              Curiosity
            </span>
          </Link>

          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              toggleFullscreen();
            }}
            aria-label="Enter fullscreen reading mode"
            className="flex h-9 w-9 items-center justify-center text-[#57534E] transition-colors hover:text-[#171717]"
          >
            <Maximize2 className="h-[18px] w-[18px]" strokeWidth={1.75} />
          </button>
        </header>
      )}

      {isFullscreen && revealExit && (
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            void exitFullscreen();
          }}
          aria-label="Exit fullscreen reading mode"
          className="fixed right-4 top-4 z-50 flex items-center gap-1.5 border border-[#E4DDD3] bg-[#171717]/90 px-3 py-1.5 text-xs font-medium text-[#FAF7F2] shadow-sm transition-opacity"
        >
          <Minimize2 className="h-3.5 w-3.5" />
          <span>Exit fullscreen</span>
        </button>
      )}

      <main className="relative flex-1 min-h-0 w-full overflow-hidden">
        {!sessionReady ? (
          <LoadingScreen
            label="Curiosity"
            title="Opening your reading space..."
            subtitle="Restoring your session and personalized preferences."
            error={sessionError}
            onRetry={() => void startSession()}
          />
        ) : showOnboarding ? (
          <OnboardingGate />
        ) : (
          children
        )}
      </main>

      {!isFullscreen && (
        <nav
          aria-label="Primary navigation"
          className="grid h-14 shrink-0 grid-cols-3 border-t border-[#E4DDD3] bg-[#FAF7F2] pb-[env(safe-area-inset-bottom)]"
        >
          {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
            const active = pathname === href || pathname.startsWith(`${href}/`);
            return (
              <Link
                key={href}
                href={href}
                aria-current={active ? "page" : undefined}
                className={`flex flex-col items-center justify-center gap-0.5 text-[11px] font-medium tracking-wide transition-colors ${
                  active
                    ? "text-[#171717]"
                    : "text-[#78716C] hover:text-[#171717]"
                }`}
              >
                <Icon
                  className="h-[18px] w-[18px]"
                  strokeWidth={active ? 2.2 : 1.65}
                />
                <span>{label}</span>
              </Link>
            );
          })}
        </nav>
      )}
    </div>
  );
}
