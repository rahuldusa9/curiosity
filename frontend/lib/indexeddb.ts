import type { DiscoverCard, KnowledgeCarousel } from "@/schemas/content";

const DB_NAME = "curiosity_cache_v6";
const DB_VERSION = 1;
const DISCOVER_STORE = "discover_cards";
const CAROUSEL_STORE = "knowledge_carousels";

function openCacheDB(): Promise<IDBDatabase | null> {
  if (typeof window === "undefined" || !("indexedDB" in window)) {
    return Promise.resolve(null);
  }
  return new Promise((resolve) => {
    try {
      const request = window.indexedDB.open(DB_NAME, DB_VERSION);
      request.onupgradeneeded = () => {
        const db = request.result;
        if (!db.objectStoreNames.contains(DISCOVER_STORE)) {
          db.createObjectStore(DISCOVER_STORE, { keyPath: "content_id" });
        }
        if (!db.objectStoreNames.contains(CAROUSEL_STORE)) {
          db.createObjectStore(CAROUSEL_STORE, { keyPath: "carousel_id" });
        }
      };
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => resolve(null);
    } catch {
      resolve(null);
    }
  });
}

export async function cacheDiscoverCards(cards: DiscoverCard[]): Promise<void> {
  const db = await openCacheDB();
  if (!db || cards.length === 0) return;
  try {
    const tx = db.transaction(DISCOVER_STORE, "readwrite");
    const store = tx.objectStore(DISCOVER_STORE);
    for (const card of cards) {
      store.put(card);
    }
  } catch {
    // Cache failures are non-fatal
  }
}

export async function readCachedDiscoverCards(limit = 15): Promise<DiscoverCard[]> {
  const db = await openCacheDB();
  if (!db) return [];
  return new Promise((resolve) => {
    try {
      const tx = db.transaction(DISCOVER_STORE, "readonly");
      const store = tx.objectStore(DISCOVER_STORE);
      const req = store.getAll();
      req.onsuccess = () => {
        const items = (req.result || []) as DiscoverCard[];
        resolve(items.slice(-limit));
      };
      req.onerror = () => resolve([]);
    } catch {
      resolve([]);
    }
  });
}

export async function cacheKnowledgeCarousel(carousel: KnowledgeCarousel): Promise<void> {
  const db = await openCacheDB();
  if (!db) return;
  try {
    const tx = db.transaction(CAROUSEL_STORE, "readwrite");
    tx.objectStore(CAROUSEL_STORE).put(carousel);
  } catch {
    // Non-fatal
  }
}

export async function readCachedCarousel(carouselId: string): Promise<KnowledgeCarousel | null> {
  const db = await openCacheDB();
  if (!db) return null;
  return new Promise((resolve) => {
    try {
      const tx = db.transaction(CAROUSEL_STORE, "readonly");
      const req = tx.objectStore(CAROUSEL_STORE).get(carouselId);
      req.onsuccess = () => resolve((req.result as KnowledgeCarousel) || null);
      req.onerror = () => resolve(null);
    } catch {
      resolve(null);
    }
  });
}

export async function clearAllLocalCaches(): Promise<void> {
  const db = await openCacheDB();
  if (!db) return;
  try {
    const tx = db.transaction([DISCOVER_STORE, CAROUSEL_STORE], "readwrite");
    tx.objectStore(DISCOVER_STORE).clear();
    tx.objectStore(CAROUSEL_STORE).clear();
  } catch {
    // Non-fatal
  }
}
