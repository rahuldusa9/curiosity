from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import dataclass
from typing import Any

import httpx

from config import Settings, get_settings

logger = logging.getLogger(__name__)

# Global round-robin counter so successive requests alternate between Groq models
_MODEL_TURN_INDEX = 0


class OpenRouterError(Exception):
    """Base error for AI provider communication failures."""


class OpenRouterNotConfiguredError(OpenRouterError):
    pass


class OpenRouterRateLimitError(OpenRouterError):
    pass


class OpenRouterCreditsError(OpenRouterError):
    pass


class OpenRouterUnavailableError(OpenRouterError):
    pass


class OpenRouterInvalidResponseError(OpenRouterError):
    pass


@dataclass(slots=True)
class ChatCompletionResult:
    content_json: dict[str, Any]
    raw_content: str
    reasoning_details: Any | None
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: int


def _extract_json_object(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        candidate = text[start : end + 1]
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    raise OpenRouterInvalidResponseError("Model output did not contain a valid JSON object.")


class GroqClient:
    """Async Groq Chat Completions client with alternating models and 5-attempt tryback loop."""

    def __init__(
        self,
        settings: Settings | None = None,
        http_client: httpx.AsyncClient | None = None,
    ):
        self.settings = settings or get_settings()
        self._external_client = http_client

    def _active_api_key(self) -> str:
        return self.settings.groq_api_key.strip()

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._active_api_key()}",
            "Content-Type": "application/json",
        }

    def _ensure_key(self) -> None:
        if not self._active_api_key():
            raise OpenRouterNotConfiguredError(
                "GROQ_API_KEY is not configured on the backend."
            )

    async def _post_single(
        self,
        url: str,
        payload: dict[str, Any],
        timeout_seconds: float,
    ) -> dict[str, Any]:
        self._ensure_key()

        async def _execute(client: httpx.AsyncClient) -> dict[str, Any]:
            try:
                resp = await client.post(
                    url,
                    headers=self._headers(),
                    json=payload,
                    timeout=timeout_seconds,
                )
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                raise OpenRouterUnavailableError("Network error contacting Groq API.") from exc

            if resp.status_code == 402:
                raise OpenRouterCreditsError("AI provider credits exhausted.")
            if resp.status_code == 429:
                raise OpenRouterRateLimitError("AI provider rate limit reached.")
            if resp.status_code in (502, 503, 504):
                raise OpenRouterUnavailableError("Groq API temporarily unavailable.")
            if resp.status_code == 413:
                raise OpenRouterRateLimitError("Groq request payload/TPM limit exceeded for this model.")
            if resp.status_code == 400:
                detail = resp.text[:400]
                raise OpenRouterInvalidResponseError(f"Groq rejected request: {detail}")
            if resp.status_code >= 400:
                raise OpenRouterUnavailableError(
                    f"Groq returned status {resp.status_code}."
                )
            return resp.json()

        if self._external_client is not None:
            return await _execute(self._external_client)
        async with httpx.AsyncClient() as client:
            return await _execute(client)

    async def generate_structured_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema_name: str,
        json_schema: dict[str, Any],
        messages: list[dict[str, Any]] | None = None,
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = 4500,
    ) -> ChatCompletionResult:
        """
        Alternates between configured Groq models (e.g. openai/gpt-oss-120b and qwen/qwen3.8-27b)
        and executes a 5-attempt tryback loop if retrieval or JSON parsing fails.
        """
        global _MODEL_TURN_INDEX
        models = [model] if model else self.settings.groq_model_list
        start_idx = _MODEL_TURN_INDEX % len(models)
        _MODEL_TURN_INDEX += 1

        url = f"{self.settings.groq_base_url.rstrip('/')}/chat/completions"

        base_messages: list[dict[str, Any]] = (
            list(messages)
            if messages is not None
            else [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]
        )

        last_err: Exception | None = None
        for attempt in range(5):
            chosen_model = models[(start_idx + attempt) % len(models)]
            payload: dict[str, Any] = {
                "model": chosen_model,
                "messages": base_messages,
                "temperature": temperature,
                "response_format": {"type": "json_object"},
            }
            if max_tokens is not None:
                payload["max_tokens"] = max_tokens
            if "gpt-oss" in chosen_model:
                payload["reasoning_effort"] = "low"

            started = time.perf_counter()
            try:
                data = await self._post_single(url, payload, timeout_seconds=45.0)
            except OpenRouterInvalidResponseError as exc:
                # If a model rejects response_format/reasoning_effort, retry immediately on plain JSON prompt
                if "response_format" in str(exc) or "reasoning_effort" in str(exc):
                    plain_payload: dict[str, Any] = {
                        "model": chosen_model,
                        "messages": base_messages,
                        "temperature": temperature,
                    }
                    if max_tokens is not None:
                        plain_payload["max_tokens"] = max_tokens
                    try:
                        data = await self._post_single(url, plain_payload, timeout_seconds=45.0)
                    except (OpenRouterCreditsError, OpenRouterNotConfiguredError):
                        raise
                    except OpenRouterError as retry_exc:
                        last_err = retry_exc
                        logger.warning("Groq attempt %d/5 (%s) failed: %s", attempt + 1, chosen_model, retry_exc)
                        if attempt < 4:
                            await asyncio.sleep(0.4)
                            continue
                        raise
                else:
                    last_err = exc
                    logger.warning("Groq attempt %d/5 (%s) failed: %s", attempt + 1, chosen_model, exc)
                    if attempt < 4:
                        await asyncio.sleep(0.4)
                        continue
                    raise
            except (OpenRouterCreditsError, OpenRouterNotConfiguredError):
                raise
            except OpenRouterError as exc:
                last_err = exc
                logger.warning("Groq attempt %d/5 (%s) failed: %s", attempt + 1, chosen_model, exc)
                if attempt < 4:
                    await asyncio.sleep(0.4)
                    continue
                raise

            latency_ms = int((time.perf_counter() - started) * 1000)
            choices = data.get("choices") or []
            if not choices:
                last_err = OpenRouterInvalidResponseError("No completion choices returned.")
                if attempt < 4:
                    continue
                raise last_err

            message = choices[0].get("message") or {}
            raw_content = message.get("content", "")
            if isinstance(raw_content, list):
                raw_content = "".join(
                    part.get("text", "") for part in raw_content if isinstance(part, dict)
                )
            raw_text = raw_content.strip() if isinstance(raw_content, str) else ""

            if not raw_text:
                last_err = OpenRouterInvalidResponseError("Empty completion content returned.")
                logger.warning("Groq attempt %d/5 (%s) returned empty content", attempt + 1, chosen_model)
                if attempt < 4:
                    await asyncio.sleep(0.3)
                    continue
                raise last_err

            try:
                parsed = _extract_json_object(raw_text)
            except OpenRouterInvalidResponseError as exc:
                last_err = exc
                logger.warning("Groq attempt %d/5 (%s) invalid JSON: %s", attempt + 1, chosen_model, exc)
                if attempt < 4:
                    await asyncio.sleep(0.3)
                    continue
                raise

            usage = data.get("usage") or {}
            return ChatCompletionResult(
                content_json=parsed,
                raw_content=raw_text,
                reasoning_details=None,
                model=str(data.get("model") or chosen_model),
                prompt_tokens=int(usage.get("prompt_tokens") or 0),
                completion_tokens=int(usage.get("completion_tokens") or 0),
                total_tokens=int(usage.get("total_tokens") or 0),
                latency_ms=latency_ms,
            )

        raise last_err or OpenRouterUnavailableError("Failed after 5 Groq tryback attempts.")


# Backwards-compatible symbol alias for imports/tests
OpenRouterClient = GroqClient
