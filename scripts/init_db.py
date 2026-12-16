"""Initialize MongoDB Atlas indexes and Vector Search index for Curiosity."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from config import get_settings  # noqa: E402
from database import ensure_indexes, ensure_vector_search_index, get_database  # noqa: E402


def main() -> None:
    settings = get_settings()
    if not settings.mongodb_uri:
        print("Error: MONGODB_URI is not set in environment or .env.", file=sys.stderr)
        sys.exit(1)

    db = get_database()
    created = ensure_indexes(db)
    for col, idxs in created.items():
        print(f"[indexes] {col}: {', '.join(idxs)}")

    try:
        vs_result = ensure_vector_search_index(db, settings.openrouter_embedding_dimensions)
        print(f"[vectorSearch] {vs_result}")
    except Exception as exc:
        print(
            f"[vectorSearch] skipped or unsupported on current MongoDB server: {exc}",
            file=sys.stderr,
        )


if __name__ == "__main__":
    main()
