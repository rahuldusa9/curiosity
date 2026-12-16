"use client";

import React, { useEffect, useState } from "react";
import { ArrowRight, Plus } from "lucide-react";
import { fetchSubjects, initSession, loginAccount } from "@/lib/api";
import { clearAllLocalCaches } from "@/lib/indexeddb";
import { useAppStore } from "@/stores/useAppStore";

const FALLBACK_SUBJECT_OPTIONS = [
  "Artificial Intelligence",
  "Computer Science",
  "Mathematics",
  "Economics",
  "Psychology",
  "History",
  "Physics",
  "Biology",
  "Philosophy",
  "Business",
];

export function OnboardingGate() {
  const setSession = useAppStore((s) => s.setSession);
  const switchAccountSession = useAppStore((s) => s.switchAccountSession);
  const [subjects, setSubjects] = useState<string[]>(FALLBACK_SUBJECT_OPTIONS);
  const [selected, setSelected] = useState<string[]>([]);
  const [customInput, setCustomInput] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showSignIn, setShowSignIn] = useState(false);
  const [loginEmail, setLoginEmail] = useState("");
  const [loginPassword, setLoginPassword] = useState("");

  useEffect(() => {
    fetchSubjects()
      .then((list) => {
        if (list.length > 0) setSubjects(list);
      })
      .catch(() => {
        // Keep default options
      });
  }, []);

  const toggle = (subject: string) => {
    setSelected((prev) =>
      prev.includes(subject) ? prev.filter((x) => x !== subject) : [...prev, subject]
    );
  };

  const addCustom = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = customInput.trim();
    if (trimmed.length < 2) return;
    if (!subjects.includes(trimmed)) {
      setSubjects((prev) => [...prev, trimmed]);
    }
    if (!selected.includes(trimmed)) {
      setSelected((prev) => [...prev, trimmed]);
    }
    setCustomInput("");
  };

  const handleStart = async () => {
    if (selected.length === 0) {
      setError("Select at least one subject to start exploring.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const res = await initSession({ initial_interests: selected, language: "en" });
      setSession(res.user_id, res.preferences, {
        isAuthenticated: res.is_authenticated,
        email: res.email,
        displayName: res.display_name,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save your interests.");
      setSubmitting(false);
    }
  };

  const handleReturningLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const res = await loginAccount({ email: loginEmail, password: loginPassword });
      await clearAllLocalCaches();
      switchAccountSession(res.user_id, res.preferences, {
        isAuthenticated: res.is_authenticated,
        email: res.email,
        displayName: res.display_name,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed.");
      setSubmitting(false);
    }
  };

  if (showSignIn) {
    return (
      <div className="h-full w-full overflow-y-auto bg-[#FAF7F2] px-5 py-10 sm:px-8 sm:py-16">
        <div className="mx-auto max-w-md space-y-6">
          <header className="space-y-2 border-b border-[#E4DDD3] pb-5">
            <div className="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-[#B45309]">
              Returning Reader
            </div>
            <h1 className="font-editorial text-3xl font-semibold text-[#171717]">
              Sign in to Curiosity
            </h1>
            <p className="text-sm text-[#57534E]">
              Restore your saved interests, learned recommendation profile, and topics.
            </p>
          </header>

          <form onSubmit={handleReturningLogin} className="space-y-4">
            <input
              type="email"
              required
              value={loginEmail}
              onChange={(e) => setLoginEmail(e.target.value)}
              placeholder="Email address"
              aria-label="Email address"
              className="w-full border border-[#D6CEC2] bg-white px-3.5 py-2.5 text-sm text-[#171717] focus:border-[#171717] focus:outline-none"
            />
            <input
              type="password"
              required
              value={loginPassword}
              onChange={(e) => setLoginPassword(e.target.value)}
              placeholder="Password"
              aria-label="Password"
              className="w-full border border-[#D6CEC2] bg-white px-3.5 py-2.5 text-sm text-[#171717] focus:border-[#171717] focus:outline-none"
            />
            {error ? <p className="text-sm font-medium text-[#991B1B]">{error}</p> : null}
            <div className="flex items-center justify-between pt-2">
              <button
                type="button"
                onClick={() => {
                  setError(null);
                  setShowSignIn(false);
                }}
                className="text-sm font-medium text-[#57534E] underline underline-offset-4 hover:text-[#171717]"
              >
                Back to interests
              </button>
              <button
                type="submit"
                disabled={submitting}
                className="bg-[#171717] px-6 py-2.5 text-sm font-semibold text-[#FAF7F2] disabled:opacity-45"
              >
                {submitting ? "Signing in..." : "Sign in"}
              </button>
            </div>
          </form>
        </div>
      </div>
    );
  }

  return (
    <div className="h-full w-full overflow-y-auto bg-[#FAF7F2] px-5 py-8 sm:px-8 sm:py-12">
      <div className="mx-auto max-w-2xl space-y-8">
        <header className="space-y-3 border-b border-[#E4DDD3] pb-6">
          <div className="flex items-center justify-between gap-4">
            <div className="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-[#B45309]">
              Begin exploring
            </div>
            <button
              type="button"
              onClick={() => {
                setError(null);
                setShowSignIn(true);
              }}
              className="font-mono text-xs font-medium text-[#171717] underline underline-offset-4 hover:opacity-75"
            >
              Sign in
            </button>
          </div>
          <h1 className="font-editorial text-[clamp(1.85rem,4.5vw,2.75rem)] font-semibold leading-[1.1] tracking-tight text-[#171717]">
            What sparks your curiosity?
          </h1>
          <p className="max-w-[54ch] text-base leading-relaxed text-[#57534E]">
            Choose a few subjects you genuinely want to understand. Curiosity adapts to what you
            linger on and keeps your feed intellectually rewarding.
          </p>
        </header>

        <div className="flex flex-wrap gap-2.5">
          {subjects.map((subject) => {
            const active = selected.includes(subject);
            return (
              <button
                key={subject}
                type="button"
                onClick={() => toggle(subject)}
                aria-pressed={active}
                className={`border px-4 py-2 text-sm font-medium transition-colors ${
                  active
                    ? "border-[#171717] bg-[#171717] text-[#FAF7F2]"
                    : "border-[#D6CEC2] bg-[#F4EFE6] text-[#171717] hover:border-[#171717]"
                }`}
              >
                {subject}
              </button>
            );
          })}
        </div>

        <form onSubmit={addCustom} className="flex gap-2">
          <input
            type="text"
            value={customInput}
            onChange={(e) => setCustomInput(e.target.value)}
            placeholder="Add a custom subject (e.g. Monetary History)"
            aria-label="Add custom interest"
            className="flex-1 border border-[#D6CEC2] bg-white px-3.5 py-2.5 text-sm text-[#171717] placeholder:text-[#8C847B] focus:border-[#171717] focus:outline-none"
          />
          <button
            type="submit"
            className="flex items-center gap-1.5 border border-[#D6CEC2] bg-[#F1ECE3] px-4 py-2.5 text-sm font-medium text-[#171717] hover:border-[#171717]"
          >
            <Plus className="h-4 w-4" />
            <span>Add</span>
          </button>
        </form>

        {error ? <p className="text-sm font-medium text-[#991B1B]">{error}</p> : null}

        <div className="flex items-center justify-between pt-2">
          <span className="font-mono text-xs text-[#57534E]">
            {selected.length} selected
          </span>
          <button
            type="button"
            disabled={submitting || selected.length === 0}
            onClick={handleStart}
            className="flex items-center gap-2 bg-[#171717] px-6 py-3 text-sm font-semibold text-[#FAF7F2] transition-opacity disabled:opacity-40"
          >
            <span>{submitting ? "Preparing feed..." : "Enter Discover"}</span>
            <ArrowRight className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
