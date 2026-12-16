import {
  DiscoverCard,
  DiscoverCardSchema,
  KnowledgeCarousel,
  KnowledgeCarouselSchema,
  PersonalizationSummary,
  PersonalizationSummarySchema,
  UserPreferences,
  UserPreferencesSchema,
} from "@/schemas/content";
import { z } from "zod";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function requestJson<T>(
  path: string,
  init: RequestInit = {},
  retries = 1
): Promise<T> {
  let attempt = 0;
  while (true) {
    try {
      const res = await fetch(path, {
        ...init,
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
          ...(init.headers || {}),
        },
      });
      if (!res.ok) {
        let detail = `Request failed (${res.status})`;
        try {
          const errJson = await res.json();
          if (typeof errJson?.detail === "string") {
            detail = errJson.detail;
          }
        } catch {
          // ignore
        }
        throw new ApiError(detail, res.status);
      }
      return (await res.json()) as T;
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status >= 500 && attempt < retries) {
          attempt += 1;
          await new Promise((r) => setTimeout(r, 600 * attempt));
          continue;
        }
        throw err;
      }
      if (err instanceof DOMException && err.name === "AbortError") {
        throw err;
      }
      if (attempt < retries) {
        attempt += 1;
        await new Promise((r) => setTimeout(r, 600 * attempt));
        continue;
      }
      throw new ApiError("Network connection interrupted. Please check your connection.", 0);
    }
  }
}

export interface SessionAccountResult {
  user_id: string;
  is_new: boolean;
  is_authenticated: boolean;
  email: string | null;
  display_name: string | null;
  preferences: UserPreferences;
}

export async function initSession(payload?: {
  initial_interests?: string[];
  language?: string;
}): Promise<SessionAccountResult> {
  const data = await requestJson<{
    user_id: string;
    is_new: boolean;
    is_authenticated?: boolean;
    email?: string | null;
    display_name?: string | null;
    preferences: unknown;
  }>("/api/session", {
    method: "POST",
    body: JSON.stringify(payload || {}),
  });
  return {
    user_id: data.user_id,
    is_new: data.is_new,
    is_authenticated: Boolean(data.is_authenticated),
    email: data.email ?? null,
    display_name: data.display_name ?? null,
    preferences: UserPreferencesSchema.parse(data.preferences),
  };
}

export async function registerAccount(payload: {
  email: string;
  password: string;
  display_name: string;
}): Promise<SessionAccountResult> {
  const data = await requestJson<{
    user_id: string;
    is_new: boolean;
    is_authenticated?: boolean;
    email?: string | null;
    display_name?: string | null;
    preferences: unknown;
  }>("/api/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  return {
    user_id: data.user_id,
    is_new: data.is_new,
    is_authenticated: Boolean(data.is_authenticated),
    email: data.email ?? null,
    display_name: data.display_name ?? null,
    preferences: UserPreferencesSchema.parse(data.preferences),
  };
}

export async function loginAccount(payload: {
  email: string;
  password: string;
}): Promise<SessionAccountResult> {
  const data = await requestJson<{
    user_id: string;
    is_new: boolean;
    is_authenticated?: boolean;
    email?: string | null;
    display_name?: string | null;
    preferences: unknown;
  }>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  return {
    user_id: data.user_id,
    is_new: data.is_new,
    is_authenticated: Boolean(data.is_authenticated),
    email: data.email ?? null,
    display_name: data.display_name ?? null,
    preferences: UserPreferencesSchema.parse(data.preferences),
  };
}

export async function logoutAccount(): Promise<SessionAccountResult> {
  const data = await requestJson<{
    user_id: string;
    is_new: boolean;
    is_authenticated?: boolean;
    email?: string | null;
    display_name?: string | null;
    preferences: unknown;
  }>("/api/auth/logout", {
    method: "POST",
  });
  return {
    user_id: data.user_id,
    is_new: data.is_new,
    is_authenticated: Boolean(data.is_authenticated),
    email: data.email ?? null,
    display_name: data.display_name ?? null,
    preferences: UserPreferencesSchema.parse(data.preferences),
  };
}

export async function fetchSubjects(): Promise<string[]> {
  const data = await requestJson<{ subjects: string[] }>("/api/subjects", { method: "GET" });
  return data.subjects;
}

export async function fetchFeed(params: {
  limit?: number;
  excludeIds?: string[];
  avoidHeadings?: string[];
  signal?: AbortSignal;
}): Promise<{ items: DiscoverCard[]; next_cursor: string | null }> {
  const search = new URLSearchParams();
  search.set("limit", String(params.limit ?? 5));
  if (params.excludeIds && params.excludeIds.length > 0) {
    search.set("exclude", params.excludeIds.join(","));
  }
  if (params.avoidHeadings && params.avoidHeadings.length > 0) {
    search.set("avoid", params.avoidHeadings.slice(-20).join("||"));
  }
  const data = await requestJson<{ items: unknown[]; next_cursor: string | null }>(
    `/api/feed?${search.toString()}`,
    { method: "GET", signal: params.signal }
  );
  const parsedItems = z.array(DiscoverCardSchema).parse(data.items);
  return { items: parsedItems, next_cursor: data.next_cursor };
}

export async function generateMoreFeed(params: {
  count?: number;
  excludeIds?: string[];
  avoidHeadings?: string[];
  signal?: AbortSignal;
}): Promise<{ items: DiscoverCard[] }> {
  const data = await requestJson<{ items: unknown[] }>("/api/feed/generate", {
    method: "POST",
    signal: params.signal,
    body: JSON.stringify({
      count: params.count ?? 5,
      exclude_content_ids: params.excludeIds ?? [],
      avoid_headings: (params.avoidHeadings ?? []).slice(-20),
    }),
  });
  return { items: z.array(DiscoverCardSchema).parse(data.items) };
}

export async function generateKnowledgeCarousel(
  topic: string,
  signal?: AbortSignal
): Promise<KnowledgeCarousel> {
  const data = await requestJson<{ carousel: unknown }>("/api/knowledge/generate", {
    method: "POST",
    signal,
    body: JSON.stringify({ topic }),
  });
  return KnowledgeCarouselSchema.parse(data.carousel);
}

export async function listKnowledgeCarousels(): Promise<
  Array<{
    carousel_id: string;
    topic: string;
    subject: string;
    difficulty: "beginner" | "intermediate" | "advanced";
    created_at: string;
  }>
> {
  const data = await requestJson<{
    items: Array<{
      carousel_id: string;
      topic: string;
      subject: string;
      difficulty: "beginner" | "intermediate" | "advanced";
      created_at: string;
    }>;
  }>("/api/knowledge", { method: "GET" });
  return data.items;
}

export async function fetchKnowledgeCarousel(carouselId: string): Promise<KnowledgeCarousel> {
  const data = await requestJson<unknown>(`/api/knowledge/${carouselId}`, { method: "GET" });
  return KnowledgeCarouselSchema.parse(data);
}

export async function fetchPreferences(): Promise<UserPreferences> {
  const data = await requestJson<unknown>("/api/preferences", { method: "GET" });
  return UserPreferencesSchema.parse(data);
}

export async function updatePreferences(
  patch: Record<string, unknown>
): Promise<UserPreferences> {
  const data = await requestJson<unknown>("/api/preferences", {
    method: "PATCH",
    body: JSON.stringify(patch),
  });
  return UserPreferencesSchema.parse(data);
}

export async function fetchPersonalizationSummary(): Promise<PersonalizationSummary> {
  const data = await requestJson<unknown>("/api/personalization", { method: "GET" });
  return PersonalizationSummarySchema.parse(data);
}

export async function resetPersonalization(): Promise<void> {
  await requestJson("/api/personalization/reset", { method: "POST" });
}

export async function deleteAllUserData(): Promise<void> {
  await requestJson("/api/user/data", { method: "DELETE" });
}

export interface InteractionPayload {
  event_id: string;
  content_id: string;
  concept_id: string;
  subject: string;
  event_type: "impression" | "dwell" | "quick_skip" | "revisit" | "scroll_progress";
  active_ms: number;
  estimated_read_seconds: number;
  word_count: number;
  scroll_depth: number;
  is_revisit: boolean;
}

export async function sendInteractionsBatch(events: InteractionPayload[]): Promise<void> {
  if (events.length === 0) return;
  await requestJson("/api/interactions", {
    method: "POST",
    body: JSON.stringify({ events }),
  });
}
