import { create } from "zustand";
import type { DiscoverCard, KnowledgeCarousel, UserPreferences } from "@/schemas/content";

interface CuriosityState {
  sessionReady: boolean;
  userId: string | null;
  isAuthenticated: boolean;
  userEmail: string | null;
  displayName: string | null;
  preferences: UserPreferences | null;

  // Discover state & preserved reading position
  discoverCards: DiscoverCard[];
  discoverActiveIndex: number;

  // Knowledge state & preserved position
  knowledgeTopicDraft: string;
  activeCarousel: KnowledgeCarousel | null;
  activeCarouselPage: number;
  knowledgeViewMode: "input" | "carousel";

  // Fullscreen state
  isFullscreen: boolean;

  setSession: (
    userId: string,
    preferences: UserPreferences,
    auth?: { isAuthenticated?: boolean; email?: string | null; displayName?: string | null }
  ) => void;
  switchAccountSession: (
    userId: string,
    preferences: UserPreferences,
    auth: { isAuthenticated: boolean; email: string | null; displayName: string | null }
  ) => void;
  setPreferences: (preferences: UserPreferences) => void;
  setDiscoverCards: (cards: DiscoverCard[]) => void;
  appendDiscoverCards: (cards: DiscoverCard[]) => void;
  setDiscoverActiveIndex: (index: number) => void;

  setKnowledgeTopicDraft: (topic: string) => void;
  openCarousel: (carousel: KnowledgeCarousel, pageIndex?: number) => void;
  setActiveCarouselPage: (pageIndex: number) => void;
  setKnowledgeViewMode: (mode: "input" | "carousel") => void;

  setFullscreen: (enabled: boolean) => void;
  resetClientState: () => void;
}

export const useAppStore = create<CuriosityState>((set) => ({
  sessionReady: false,
  userId: null,
  isAuthenticated: false,
  userEmail: null,
  displayName: null,
  preferences: null,

  discoverCards: [],
  discoverActiveIndex: 0,

  knowledgeTopicDraft: "",
  activeCarousel: null,
  activeCarouselPage: 0,
  knowledgeViewMode: "input",

  isFullscreen: false,

  setSession: (userId, preferences, auth) =>
    set({
      sessionReady: true,
      userId,
      preferences,
      isAuthenticated: auth?.isAuthenticated ?? false,
      userEmail: auth?.email ?? null,
      displayName: auth?.displayName ?? null,
    }),

  switchAccountSession: (userId, preferences, auth) =>
    set({
      sessionReady: true,
      userId,
      preferences,
      isAuthenticated: auth.isAuthenticated,
      userEmail: auth.email,
      displayName: auth.displayName,
      discoverCards: [],
      discoverActiveIndex: 0,
      knowledgeTopicDraft: "",
      activeCarousel: null,
      activeCarouselPage: 0,
      knowledgeViewMode: "input",
    }),

  setPreferences: (preferences) => set({ preferences }),

  setDiscoverCards: (cards) => set({ discoverCards: cards }),

  appendDiscoverCards: (newCards) =>
    set((state) => {
      const seen = new Set(state.discoverCards.map((c) => c.content_id));
      const unique = newCards.filter((c) => !seen.has(c.content_id));
      return { discoverCards: [...state.discoverCards, ...unique] };
    }),

  setDiscoverActiveIndex: (index) => set({ discoverActiveIndex: index }),

  setKnowledgeTopicDraft: (topic) => set({ knowledgeTopicDraft: topic }),

  openCarousel: (carousel, pageIndex = 0) =>
    set({
      activeCarousel: carousel,
      activeCarouselPage: pageIndex,
      knowledgeViewMode: "carousel",
    }),

  setActiveCarouselPage: (pageIndex) => set({ activeCarouselPage: pageIndex }),
  setKnowledgeViewMode: (mode) => set({ knowledgeViewMode: mode }),

  setFullscreen: (enabled) => set({ isFullscreen: enabled }),

  resetClientState: () =>
    set({
      sessionReady: false,
      userId: null,
      isAuthenticated: false,
      userEmail: null,
      displayName: null,
      preferences: null,
      discoverCards: [],
      discoverActiveIndex: 0,
      knowledgeTopicDraft: "",
      activeCarousel: null,
      activeCarouselPage: 0,
      knowledgeViewMode: "input",
      isFullscreen: false,
    }),
}));
