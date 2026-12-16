"use client";

import React, { useCallback, useEffect, useState } from "react";
import { LogOut, Plus, RotateCcw, Trash2, UserCheck, X } from "lucide-react";
import {
  deleteAllUserData,
  fetchPersonalizationSummary,
  fetchPreferences,
  initSession,
  loginAccount,
  logoutAccount,
  registerAccount,
  resetPersonalization,
  updatePreferences,
} from "@/lib/api";
import { clearAllLocalCaches } from "@/lib/indexeddb";
import type { PersonalizationSummary, UserPreferences } from "@/schemas/content";
import { useAppStore } from "@/stores/useAppStore";

const SUBJECT_PRESETS = [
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

const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "es", label: "Spanish" },
  { code: "fr", label: "French" },
  { code: "de", label: "German" },
  { code: "hi", label: "Hindi" },
  { code: "ja", label: "Japanese" },
];

export function PersonalizeView() {
  const sessionReady = useAppStore((s) => s.sessionReady);
  const isAuthenticated = useAppStore((s) => s.isAuthenticated);
  const userEmail = useAppStore((s) => s.userEmail);
  const displayName = useAppStore((s) => s.displayName);
  const storePrefs = useAppStore((s) => s.preferences);
  const setStorePrefs = useAppStore((s) => s.setPreferences);
  const setDiscoverCards = useAppStore((s) => s.setDiscoverCards);
  const resetClientState = useAppStore((s) => s.resetClientState);
  const setSession = useAppStore((s) => s.setSession);
  const switchAccountSession = useAppStore((s) => s.switchAccountSession);

  const [prefs, setPrefs] = useState<UserPreferences | null>(storePrefs);
  const [summary, setSummary] = useState<PersonalizationSummary | null>(null);
  const [customInterest, setCustomInterest] = useState("");
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [authEmail, setAuthEmail] = useState("");
  const [authPassword, setAuthPassword] = useState("");
  const [authDisplayName, setAuthDisplayName] = useState("");

  const loadData = useCallback(async () => {
    if (!sessionReady) return;
    try {
      const [p, s] = await Promise.all([
        fetchPreferences(),
        fetchPersonalizationSummary(),
      ]);
      setPrefs(p);
      setStorePrefs(p);
      setSummary(s);
    } catch {
      // Retain existing store state
    }
  }, [sessionReady, setStorePrefs]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const applyPatch = async (patch: Record<string, unknown>, message?: string) => {
    setBusy(true);
    setStatusMessage(null);
    try {
      const updated = await updatePreferences(patch);
      setPrefs(updated);
      setStorePrefs(updated);
      if (message) setStatusMessage(message);
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Could not update preferences.");
    } finally {
      setBusy(false);
    }
  };

  const handleAddInterest = async (e: React.FormEvent) => {
    e.preventDefault();
    const clean = customInterest.trim();
    if (clean.length < 2) return;
    setCustomInterest("");
    await applyPatch({ add_interest: clean }, `Added "${clean}".`);
  };

  const handleRemoveInterest = async (interest: string) => {
    await applyPatch({ remove_interest: interest }, `Removed "${interest}".`);
  };

  const handleSubjectWeight = async (
    subject: string,
    direction: "more" | "neutral" | "less"
  ) => {
    await applyPatch({ subject_feedback: [subject, direction] });
  };

  const handleResetLearned = async () => {
    setBusy(true);
    setStatusMessage(null);
    try {
      await resetPersonalization();
      const s = await fetchPersonalizationSummary();
      setSummary(s);
      setStatusMessage("Learned interests profile has been reset.");
    } catch {
      setStatusMessage("Failed to reset learned interests.");
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteAll = async () => {
    setBusy(true);
    setStatusMessage(null);
    try {
      await deleteAllUserData();
      await clearAllLocalCaches();
      resetClientState();
      const fresh = await initSession();
      setSession(fresh.user_id, fresh.preferences, {
        isAuthenticated: fresh.is_authenticated,
        email: fresh.email,
        displayName: fresh.display_name,
      });
      setPrefs(fresh.preferences);
      setSummary(null);
      setDiscoverCards([]);
      setStatusMessage("All stored reading history and session data were deleted.");
    } catch {
      setStatusMessage("Could not delete stored user data.");
    } finally {
      setBusy(false);
    }
  };

  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setStatusMessage(null);
    try {
      const res =
        authMode === "register"
          ? await registerAccount({
              email: authEmail,
              password: authPassword,
              display_name: authDisplayName,
            })
          : await loginAccount({
              email: authEmail,
              password: authPassword,
            });
      await clearAllLocalCaches();
      switchAccountSession(res.user_id, res.preferences, {
        isAuthenticated: res.is_authenticated,
        email: res.email,
        displayName: res.display_name,
      });
      setPrefs(res.preferences);
      const updatedSummary = await fetchPersonalizationSummary();
      setSummary(updatedSummary);
      setAuthPassword("");
      setStatusMessage(
        authMode === "register"
          ? "Account created. Your personal recommendation profile is now saved to your account."
          : `Signed in as ${res.display_name || res.email}. Your personal feed and learned profile are loaded.`
      );
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleLogout = async () => {
    setBusy(true);
    setStatusMessage(null);
    try {
      const res = await logoutAccount();
      await clearAllLocalCaches();
      switchAccountSession(res.user_id, res.preferences, {
        isAuthenticated: false,
        email: null,
        displayName: null,
      });
      setPrefs(res.preferences);
      setSummary(null);
      setStatusMessage("Signed out. Switched to a fresh anonymous session.");
    } catch {
      setStatusMessage("Could not sign out.");
    } finally {
      setBusy(false);
    }
  };

  if (!prefs) {
    return (
      <div className="flex h-full items-center justify-center bg-[#FAF7F2]">
        <p className="font-mono text-xs uppercase tracking-widest text-[#78716C]">
          Loading preferences...
        </p>
      </div>
    );
  }

  return (
    <div className="h-full w-full overflow-y-auto bg-[#FAF7F2] px-5 py-8 sm:px-8 sm:py-10">
      <div className="mx-auto max-w-3xl space-y-9 pb-8">
        <header className="space-y-2 border-b border-[#E4DDD3] pb-5">
          <div className="font-mono text-[11px] font-semibold uppercase tracking-[0.14em] text-[#B45309]">
            Reading Profile
          </div>
          <h1 className="font-editorial text-3xl font-semibold tracking-tight text-[#171717]">
            Personalize Curiosity
          </h1>
          <p className="text-sm leading-relaxed text-[#57534E]">
            Shape what concepts appear in Discover and how explanations are structured.
          </p>
        </header>

        {statusMessage ? (
          <div className="border-l-2 border-[#0F766E] bg-[#EDF1E7] px-4 py-2.5 text-sm text-[#14231A]">
            {statusMessage}
          </div>
        ) : null}

        {/* Account (Isolates each user's trained ML profile & preferences) */}
        <section className="space-y-4 border border-[#E4DDD3] bg-white p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-editorial text-xl font-semibold text-[#171717]">
                Account &amp; Profile Sync
              </h2>
              <p className="text-xs text-[#57534E]">
                {isAuthenticated
                  ? "Your learned interests, reading history, and saved topics stay isolated to this account."
                  : "Sign in or create an account so each person has their own separately trained Curiosity profile."}
              </p>
            </div>
            {isAuthenticated ? (
              <button
                type="button"
                disabled={busy}
                onClick={() => void handleLogout()}
                className="inline-flex items-center gap-1.5 border border-[#D6CEC2] bg-[#FAF7F2] px-3 py-1.5 text-xs font-medium text-[#171717] hover:border-[#171717]"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span>Sign out</span>
              </button>
            ) : null}
          </div>

          {isAuthenticated ? (
            <div className="flex items-center gap-3 border-t border-[#E4DDD3] pt-3 text-sm">
              <UserCheck className="h-4 w-4 text-[#0F766E]" />
              <div>
                <div className="font-semibold text-[#171717]">{displayName}</div>
                <div className="font-mono text-xs text-[#57534E]">{userEmail}</div>
              </div>
            </div>
          ) : (
            <div className="space-y-3 border-t border-[#E4DDD3] pt-4">
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setAuthMode("login")}
                  className={`border px-3 py-1.5 font-mono text-xs uppercase tracking-wider ${
                    authMode === "login"
                      ? "border-[#171717] bg-[#171717] text-[#FAF7F2]"
                      : "border-[#D6CEC2] text-[#57534E]"
                  }`}
                >
                  Sign in
                </button>
                <button
                  type="button"
                  onClick={() => setAuthMode("register")}
                  className={`border px-3 py-1.5 font-mono text-xs uppercase tracking-wider ${
                    authMode === "register"
                      ? "border-[#171717] bg-[#171717] text-[#FAF7F2]"
                      : "border-[#D6CEC2] text-[#57534E]"
                  }`}
                >
                  Create account
                </button>
              </div>

              <form onSubmit={handleAuthSubmit} className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                {authMode === "register" ? (
                  <input
                    type="text"
                    required
                    minLength={2}
                    value={authDisplayName}
                    onChange={(e) => setAuthDisplayName(e.target.value)}
                    placeholder="Your name"
                    aria-label="Your name"
                    className="border border-[#D6CEC2] bg-[#FAF7F2] px-3 py-2 text-sm text-[#171717] focus:border-[#171717] focus:outline-none sm:col-span-2"
                  />
                ) : null}
                <input
                  type="email"
                  required
                  value={authEmail}
                  onChange={(e) => setAuthEmail(e.target.value)}
                  placeholder="Email address"
                  aria-label="Account email"
                  className="border border-[#D6CEC2] bg-[#FAF7F2] px-3 py-2 text-sm text-[#171717] focus:border-[#171717] focus:outline-none"
                />
                <input
                  type="password"
                  required
                  minLength={authMode === "register" ? 8 : 1}
                  value={authPassword}
                  onChange={(e) => setAuthPassword(e.target.value)}
                  placeholder={authMode === "register" ? "Password (8+ chars)" : "Password"}
                  aria-label="Account password"
                  className="border border-[#D6CEC2] bg-[#FAF7F2] px-3 py-2 text-sm text-[#171717] focus:border-[#171717] focus:outline-none"
                />
                <div className="sm:col-span-2">
                  <button
                    type="submit"
                    disabled={busy}
                    className="bg-[#171717] px-5 py-2 text-sm font-medium text-[#FAF7F2] disabled:opacity-45"
                  >
                    {busy
                      ? "Please wait..."
                      : authMode === "register"
                      ? "Save current profile & register"
                      : "Sign in"}
                  </button>
                </div>
              </form>
            </div>
          )}
        </section>

        {/* Explicit Interests */}
        <section className="space-y-4">
          <h2 className="font-editorial text-xl font-semibold text-[#171717]">
            Explicit Interests
          </h2>
          <div className="flex flex-wrap gap-2">
            {prefs.explicit_interests.length === 0 ? (
              <span className="text-sm text-[#78716C]">No explicit interests added yet.</span>
            ) : (
              prefs.explicit_interests.map((item) => (
                <span
                  key={item}
                  className="inline-flex items-center gap-1.5 border border-[#171717] bg-[#171717] px-3 py-1.5 text-xs font-medium text-[#FAF7F2]"
                >
                  <span>{item}</span>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void handleRemoveInterest(item)}
                    aria-label={`Remove ${item}`}
                    className="hover:opacity-75"
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                </span>
              ))
            )}
          </div>

          <form onSubmit={handleAddInterest} className="flex gap-2">
            <input
              type="text"
              value={customInterest}
              onChange={(e) => setCustomInterest(e.target.value)}
              placeholder="Add custom interest (e.g. Game Theory)"
              aria-label="Custom interest"
              className="flex-1 border border-[#D6CEC2] bg-white px-3.5 py-2 text-sm text-[#171717] focus:border-[#171717] focus:outline-none"
            />
            <button
              type="submit"
              disabled={busy || customInterest.trim().length < 2}
              className="inline-flex items-center gap-1.5 border border-[#171717] bg-[#F1ECE3] px-4 py-2 text-sm font-medium text-[#171717] disabled:opacity-45"
            >
              <Plus className="h-4 w-4" />
              <span>Add</span>
            </button>
          </form>
        </section>

        {/* Subject Balance (More / Less) */}
        <section className="space-y-3 border-t border-[#E4DDD3] pt-6">
          <h2 className="font-editorial text-xl font-semibold text-[#171717]">
            Subject Frequency
          </h2>
          <p className="text-xs text-[#57534E]">
            Request more or less from core subjects without removing them entirely.
          </p>
          <div className="divide-y divide-[#E4DDD3] border-y border-[#E4DDD3]">
            {SUBJECT_PRESETS.map((subject) => {
              const weight = prefs.subject_weights[subject] ?? 1.0;
              const mode = weight > 1.1 ? "more" : weight < 0.8 ? "less" : "neutral";
              return (
                <div
                  key={subject}
                  className="flex items-center justify-between gap-4 py-2.5 text-sm"
                >
                  <span className="font-medium text-[#171717]">{subject}</span>
                  <div className="flex items-center gap-1">
                    {(["less", "neutral", "more"] as const).map((opt) => (
                      <button
                        key={opt}
                        type="button"
                        disabled={busy}
                        onClick={() => void handleSubjectWeight(subject, opt)}
                        className={`border px-2.5 py-1 font-mono text-[11px] uppercase tracking-wider transition-colors ${
                          mode === opt
                            ? "border-[#171717] bg-[#171717] text-[#FAF7F2]"
                            : "border-[#D6CEC2] bg-transparent text-[#57534E] hover:border-[#171717]"
                        }`}
                      >
                        {opt}
                      </button>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* Explanation Style */}
        <section className="grid grid-cols-1 gap-6 border-t border-[#E4DDD3] pt-6 sm:grid-cols-3">
          <div className="space-y-2">
            <label className="block font-mono text-[11px] font-semibold uppercase tracking-wider text-[#57534E]">
              Complexity
            </label>
            <div className="flex flex-col gap-1.5">
              {(["beginner", "intermediate", "advanced"] as const).map((level) => (
                <button
                  key={level}
                  type="button"
                  disabled={busy}
                  onClick={() => void applyPatch({ complexity: level })}
                  className={`border px-3 py-2 text-left text-sm capitalize ${
                    prefs.complexity === level
                      ? "border-[#171717] bg-[#171717] text-[#FAF7F2]"
                      : "border-[#D6CEC2] bg-white text-[#171717]"
                  }`}
                >
                  {level}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <label className="block font-mono text-[11px] font-semibold uppercase tracking-wider text-[#57534E]">
              Explanation Length
            </label>
            <div className="flex flex-col gap-1.5">
              {(["concise", "balanced", "deep"] as const).map((len) => (
                <button
                  key={len}
                  type="button"
                  disabled={busy}
                  onClick={() => void applyPatch({ preferred_length: len })}
                  className={`border px-3 py-2 text-left text-sm capitalize ${
                    prefs.preferred_length === len
                      ? "border-[#171717] bg-[#171717] text-[#FAF7F2]"
                      : "border-[#D6CEC2] bg-white text-[#171717]"
                  }`}
                >
                  {len}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <label
              htmlFor="language-select"
              className="block font-mono text-[11px] font-semibold uppercase tracking-wider text-[#57534E]"
            >
              Language
            </label>
            <select
              id="language-select"
              value={prefs.language}
              disabled={busy}
              onChange={(e) => void applyPatch({ language: e.target.value })}
              className="w-full border border-[#D6CEC2] bg-white px-3 py-2.5 text-sm text-[#171717] focus:border-[#171717] focus:outline-none"
            >
              {LANGUAGES.map((lang) => (
                <option key={lang.code} value={lang.code}>
                  {lang.label}
                </option>
              ))}
            </select>
          </div>
        </section>

        {/* Automatically Learned Interests (Real stored interactions only) */}
        <section className="space-y-3 border-t border-[#E4DDD3] pt-6">
          <div className="flex items-center justify-between">
            <h2 className="font-editorial text-xl font-semibold text-[#171717]">
              Automatically Learned Interests
            </h2>
            <span className="font-mono text-xs text-[#57534E]">
              {summary?.interaction_count ?? 0} recorded events
            </span>
          </div>

          {!summary || summary.learned_topics.length === 0 ? (
            <p className="text-sm text-[#57534E]">
              No behavioural signals recorded yet. As you read concepts in Discover, real
              subject engagement signals appear here.
            </p>
          ) : (
            <div className="divide-y divide-[#E4DDD3] border-y border-[#E4DDD3]">
              {summary.learned_topics.map((item) => (
                <div
                  key={item.topic}
                  className="flex items-center justify-between py-2.5 text-sm"
                >
                  <div>
                    <div className="font-medium text-[#171717]">{item.topic}</div>
                    <div className="font-mono text-[11px] text-[#78716C]">
                      {item.interaction_count} interactions · {Math.round(item.total_active_seconds)}s active reading
                    </div>
                  </div>
                  <span className="font-mono text-xs font-semibold text-[#0F766E]">
                    signal {item.score >= 0 ? `+${item.score.toFixed(2)}` : item.score.toFixed(2)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Privacy & Data Controls */}
        <section className="space-y-4 border-t border-[#E4DDD3] pt-6">
          <h2 className="font-editorial text-xl font-semibold text-[#171717]">
            Privacy &amp; Controls
          </h2>

          <label className="flex items-center justify-between gap-4 border border-[#E4DDD3] bg-white p-4 cursor-pointer">
            <div>
              <div className="text-sm font-semibold text-[#171717]">
                Behavioural personalization
              </div>
              <div className="text-xs text-[#57534E]">
                Adapt Discover recommendations from active reading duration and scroll depth.
              </div>
            </div>
            <input
              type="checkbox"
              checked={prefs.personalization_enabled}
              disabled={busy}
              onChange={(e) =>
                void applyPatch({ personalization_enabled: e.target.checked })
              }
              className="h-4 w-4 accent-[#171717]"
            />
          </label>

          <div className="flex flex-wrap gap-3 pt-1">
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleResetLearned()}
              className="inline-flex items-center gap-2 border border-[#D6CEC2] bg-white px-4 py-2.5 text-sm font-medium text-[#171717] hover:border-[#171717]"
            >
              <RotateCcw className="h-4 w-4" />
              <span>Reset learned interests</span>
            </button>

            <button
              type="button"
              disabled={busy}
              onClick={() => void handleDeleteAll()}
              className="inline-flex items-center gap-2 border border-[#991B1B] bg-white px-4 py-2.5 text-sm font-medium text-[#991B1B] hover:bg-[#FEF2F2]"
            >
              <Trash2 className="h-4 w-4" />
              <span>Delete stored history &amp; data</span>
            </button>
          </div>
        </section>
      </div>
    </div>
  );
}
