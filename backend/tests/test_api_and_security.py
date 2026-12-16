from __future__ import annotations

from typing import Any

from ai.generation import GenerationService
from ai.openrouter import ChatCompletionResult, OpenRouterNotConfiguredError
from database.repositories import CuriosityRepository, get_repository
from routes.feed import get_generation_service
from main import app


def sample_discover_json(concept: str = "Virtual Memory", subject: str = "Computer Science") -> dict[str, Any]:
    return {
        "schema_version": 1,
        "concept": concept,
        "subject": subject,
        "difficulty": "intermediate",
        "summary_blurb": "Virtual memory maps isolated process address spaces onto physical RAM via page tables.",
        "design": {
            "palette": "ivory_charcoal",
            "composition": "editorial",
            "heading_scale": "medium",
            "density": "balanced",
            "accent_emphasis": "editorial",
        },
        "blocks": [
            {"type": "heading", "text": concept, "eyebrow": subject},
            {
                "type": "paragraph",
                "text": (
                    "Virtual memory allows each running program to operate inside its own private address space "
                    "rather than referencing physical RAM locations directly. When an instruction reads or writes "
                    "memory, the processor's Memory Management Unit translates the virtual page number to a physical "
                    "frame using page tables maintained by the operating system."
                ),
            },
            {
                "type": "example",
                "title": "Why two programs can share the same address",
                "body": (
                    "Two independent applications can both store a variable at virtual address 0x00400000 while "
                    "their page tables route those lookups to completely separate physical RAM frames, preventing "
                    "accidental corruption and enforcing memory isolation."
                ),
                "takeaway": "Isolation and flexible paging happen transparently inside hardware and kernel cooperation.",
            },
            {
                "type": "highlight",
                "label": "Key mechanism",
                "text": "The MMU and TLB cache keep virtual-to-physical translation fast on every memory access.",
            },
        ],
        "related_concepts": ["Operating System Scheduling", "CPU Caching", "Page Replacement"],
    }


def sample_carousel_json(topic: str = "How does backpropagation work?") -> dict[str, Any]:
    roles = [
        "Intuition",
        "Computation Graph",
        "Forward Pass",
        "Loss Surface",
        "Chain Rule",
        "Local Gradients",
        "Reverse-Mode Accumulation",
        "Numerical Walkthrough",
        "Vanishing & Exploding Gradients",
        "Practical Synthesis",
    ]
    pages = []
    for idx, role in enumerate(roles):
        pages.append(
            {
                "page_title": f"{idx + 1}. {role}",
                "pedagogical_role": role,
                "design": {
                    "palette": "ivory_forest" if idx % 2 == 0 else "midnight_navy",
                    "composition": "theorem_sheet" if idx in (4, 5) else "editorial",
                    "heading_scale": "medium",
                    "density": "balanced",
                    "accent_emphasis": "editorial",
                },
                "blocks": [
                    {"type": "heading", "text": f"{role} in Backpropagation", "eyebrow": f"Part {idx + 1}"},
                    {
                        "type": "paragraph",
                        "text": (
                            f"In stage {idx + 1} ({role}), neural networks propagate sensitivity signals backward from "
                            f"the scalar objective so each parameter learns how strongly it influenced the prediction error."
                        ),
                    },
                    {
                        "type": "summary",
                        "title": "Section insight",
                        "text": f"Understanding {role.lower()} clarifies how deep networks train efficiently in O(1) passes.",
                    },
                ],
            }
        )
    return {
        "schema_version": 1,
        "type": "carousel",
        "topic": topic,
        "subject": "Artificial Intelligence",
        "difficulty": "intermediate",
        "pages": pages,
    }


class MockOpenRouterClient:
    def __init__(self, mode: str = "ok") -> None:
        self.mode = mode

    async def generate_structured_json(self, *, schema_name: str, user_prompt: str, **kwargs):
        if self.mode == "unconfigured":
            raise OpenRouterNotConfiguredError("No key")
        if schema_name == "curiosity_knowledge_carousel":
            payload = sample_carousel_json()
        elif schema_name == "curiosity_discover_cards":
            payload = {
                "cards": [
                    {
                        "id": "1",
                        "category": "Computer Science",
                        "text": "Why two programs can share the exact same memory address safely.",
                        "subtext": (
                            "Virtual memory gives each running program its own private map of memory addresses instead of "
                            "letting apps touch physical RAM directly. When an app reads or saves a file in memory, a small "
                            "hardware translator inside the processor instantly converts that private address into a real "
                            "location on the memory chips. Because every running program gets its own private translation table, "
                            "two completely different apps—like your web browser and a music player—can safely use the exact same "
                            "address number at the same time without ever colliding or overwriting each other's data. If one app "
                            "crashes or hits a bug, the operating system simply blocks it from touching another app's space. "
                            "This clever illusion also lets your computer smoothly swap idle data to disk when memory gets full, "
                            "keeping everything stable and isolated behind the scenes."
                        ),
                    },
                    {
                        "id": "2",
                        "category": "Computer Science",
                        "text": "How consistent hashing prevents massive cache invalidation when servers fail.",
                        "subtext": (
                            "Imagine a busy website storing millions of user profiles across ten separate cache servers so pages "
                            "load in milliseconds. Normally, if you assign users by dividing their ID by the number of servers, "
                            "adding or losing just one machine changes that math for almost everyone—suddenly every user gets "
                            "routed to the wrong server, causing a huge traffic spike on the main database. Consistent hashing "
                            "solves this cleanly by arranging both the servers and the user IDs along an imaginary circle. Each user "
                            "simply walks clockwise around the ring until they land on the nearest server. When one server crashes "
                            "or a new server joins, only the small slice of users sitting right next to it shifts to a neighbor, "
                            "leaving almost every other user untouched and keeping the whole system fast."
                        ),
                    },
                ]
            }
        else:
            concept_name = "Virtual Memory"
            for line in user_prompt.splitlines():
                if line.startswith("concept:"):
                    concept_name = line.split(":", 1)[1].strip() or concept_name
                    break
            payload = sample_discover_json(concept=concept_name)
        return ChatCompletionResult(
            content_json=payload,
            raw_content="{}",
            reasoning_details=None,
            model="mock/openai-gpt-oss-120b",
            prompt_tokens=200,
            completion_tokens=450,
            total_tokens=650,
            latency_ms=42,
        )


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] in ("ok", "degraded")
    assert "openrouter_configured" in data


def test_session_cookie_and_origin_protection(client):
    resp = client.post(
        "/api/session",
        json={"initial_interests": ["Computer Science", "Economics"], "language": "en"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["user_id"].startswith("usr_")
    assert body["is_new"] is True
    assert body["preferences"]["onboarding_completed"] is True
    assert "curiosity_sid" in resp.cookies

    # Reject untrusted origin
    bad = client.patch(
        "/api/preferences",
        json={"complexity": "advanced"},
        headers={"Origin": "https://evil-site.example"},
    )
    assert bad.status_code == 403


def test_preferences_update_and_delete_user_data(client):
    client.post("/api/session", json={"initial_interests": ["Physics"]})
    patch_resp = client.patch(
        "/api/preferences",
        json={
            "add_interest": "Mathematics",
            "subject_feedback": ["Physics", "more"],
            "complexity": "advanced",
            "preferred_length": "deep",
        },
    )
    assert patch_resp.status_code == 200
    prefs = patch_resp.json()
    assert "Mathematics" in prefs["explicit_interests"]
    assert prefs["subject_weights"]["Physics"] == 1.35
    assert prefs["complexity"] == "advanced"

    del_resp = client.delete("/api/user/data")
    assert del_resp.status_code == 200
    assert del_resp.json()["status"] == "user_data_deleted"


def test_knowledge_carousel_generation_and_session_isolation(test_repo: CuriosityRepository):
    from fastapi.testclient import TestClient

    mock_client = MockOpenRouterClient()
    app.dependency_overrides[get_repository] = lambda: test_repo
    app.dependency_overrides[get_generation_service] = lambda: GenerationService(
        repo=test_repo, client=mock_client  # type: ignore[arg-type]
    )

    try:
        with TestClient(app) as client_a, TestClient(app) as client_b:
            client_a.post("/api/session", json={"initial_interests": ["Artificial Intelligence"]})
            client_b.post("/api/session", json={"initial_interests": ["History"]})

            gen_resp = client_a.post(
                "/api/knowledge/generate",
                json={"topic": "How does backpropagation work?"},
            )
            assert gen_resp.status_code == 200
            carousel = gen_resp.json()["carousel"]
            assert len(carousel["pages"]) == 10
            cid = carousel["carousel_id"]

            # Owner can retrieve
            own_get = client_a.get(f"/api/knowledge/{cid}")
            assert own_get.status_code == 200
            assert len(own_get.json()["pages"]) == 10

            # Other user session cannot access private carousel
            other_get = client_b.get(f"/api/knowledge/{cid}")
            assert other_get.status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_discover_feed_generation_and_interactions_deduplication(test_repo: CuriosityRepository):
    from fastapi.testclient import TestClient

    mock_client = MockOpenRouterClient()
    app.dependency_overrides[get_repository] = lambda: test_repo
    app.dependency_overrides[get_generation_service] = lambda: GenerationService(
        repo=test_repo, client=mock_client  # type: ignore[arg-type]
    )

    try:
        with TestClient(app) as client:
            client.post("/api/session", json={"initial_interests": ["Computer Science"]})
            feed_resp = client.get("/api/feed?limit=2")
            assert feed_resp.status_code == 200
            items = feed_resp.json()["items"]
            assert len(items) == 2

            # Generated Discover content must NOT be stored in MongoDB `content`
            assert test_repo.db["content"].count_documents({}) == 0

            # Last headings are stored on user_profiles (capped at 20) for anti-repetition
            profile = test_repo.db["user_profiles"].find_one({})
            assert profile is not None
            assert len(profile.get("recent_headings", [])) == 2

            first = items[0]
            event = {
                "event_id": "evt_1234567890",
                "content_id": first["content_id"],
                "concept_id": first["concept_id"],
                "subject": first["subject"],
                "event_type": "dwell",
                "active_ms": 28000,
                "estimated_read_seconds": first["estimated_read_seconds"],
                "word_count": first["word_count"],
                "scroll_depth": 0.9,
                "is_revisit": False,
            }
            inter_resp = client.post("/api/interactions", json={"events": [event, event]})
            assert inter_resp.status_code == 200
            assert inter_resp.json()["accepted"] == 1
            assert inter_resp.json()["duplicates_ignored"] == 1
    finally:
        app.dependency_overrides.clear()


def test_missing_openrouter_key_returns_sanitized_503(test_repo: CuriosityRepository):
    from fastapi.testclient import TestClient

    mock_client = MockOpenRouterClient(mode="unconfigured")
    app.dependency_overrides[get_repository] = lambda: test_repo
    app.dependency_overrides[get_generation_service] = lambda: GenerationService(
        repo=test_repo, client=mock_client  # type: ignore[arg-type]
    )
    try:
        with TestClient(app) as client:
            client.post("/api/session", json={"initial_interests": ["Physics"]})
            resp = client.post("/api/knowledge/generate", json={"topic": "Special relativity"})
            assert resp.status_code == 503
            assert "GROQ_API_KEY" not in resp.text
    finally:
        app.dependency_overrides.clear()


async def test_openrouter_5_loop_retry_preserves_reasoning_details():
    import httpx
    from ai.openrouter import GroqClient
    from config import Settings

    calls: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        import json

        body = json.loads(request.content.decode("utf-8"))
        calls.append(body)
        idx = len(calls)
        if idx < 5:
            return httpx.Response(
                200,
                json={
                    "model": body["model"],
                    "choices": [{"message": {"role": "assistant", "content": ""}}],
                },
            )
        return httpx.Response(
            200,
            json={
                "model": body["model"],
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": '{"cards": [{"id": "1", "category": "Physics", "text": "Hook", "subtext": "Explanation"}]}',
                        }
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
            },
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        cfg = Settings(
            GROQ_API_KEY="test-groq-key",
            GROQ_MODELS="openai/gpt-oss-120b,qwen/qwen3.8-27b",
        )
        client = GroqClient(settings=cfg, http_client=http_client)
        res = await client.generate_structured_json(
            system_prompt="sys",
            user_prompt="user",
            schema_name="test",
            json_schema={"type": "object"},
        )
        assert len(calls) == 5
        # Verify alternating models across the 5-attempt tryback loop
        models_used = [c["model"] for c in calls]
        assert len(set(models_used)) == 2
        assert models_used[0] != models_used[1]
        assert models_used[1] != models_used[2]
        assert "cards" in res.content_json


def test_auth_register_login_logout_isolates_user_profiles(test_repo: CuriosityRepository):
    from fastapi.testclient import TestClient

    app.dependency_overrides[get_repository] = lambda: test_repo
    try:
        with TestClient(app) as client:
            # 1. Anonymous session trains Physics preference + registers User A
            client.post("/api/session", json={"initial_interests": ["Physics"]})
            reg_a = client.post(
                "/api/auth/register",
                json={
                    "email": "alice@example.com",
                    "password": "password123",
                    "display_name": "Alice",
                },
            )
            assert reg_a.status_code == 200
            a_data = reg_a.json()
            assert a_data["is_authenticated"] is True
            assert "Physics" in a_data["preferences"]["explicit_interests"]

            # Duplicate email rejected
            dup = client.post(
                "/api/auth/register",
                json={
                    "email": "ALICE@example.com",
                    "password": "password123",
                    "display_name": "Alice 2",
                },
            )
            assert dup.status_code == 409

            # 2. Logout switches to fresh anonymous user, register User B with History
            out = client.post("/api/auth/logout")
            assert out.status_code == 200
            assert out.json()["is_authenticated"] is False
            assert out.json()["user_id"] != a_data["user_id"]

            client.post("/api/session", json={"initial_interests": ["History"]})
            reg_b = client.post(
                "/api/auth/register",
                json={
                    "email": "bob@example.com",
                    "password": "password456",
                    "display_name": "Bob",
                },
            )
            assert reg_b.status_code == 200
            assert reg_b.json()["user_id"] != a_data["user_id"]
            assert reg_b.json()["preferences"]["explicit_interests"] == ["History"]

            # 3. Bad password rejected
            bad_login = client.post(
                "/api/auth/login",
                json={"email": "alice@example.com", "password": "wrong-password"},
            )
            assert bad_login.status_code == 401

            # 4. Login back as Alice restores Alice's Physics profile
            good_login = client.post(
                "/api/auth/login",
                json={"email": "alice@example.com", "password": "password123"},
            )
            assert good_login.status_code == 200
            assert good_login.json()["user_id"] == a_data["user_id"]
            assert "Physics" in good_login.json()["preferences"]["explicit_interests"]
    finally:
        app.dependency_overrides.clear()
