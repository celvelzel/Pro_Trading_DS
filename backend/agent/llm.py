"""Provider protocol plus deterministic fake and OpenAI-compatible adapter."""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from deployment import ai_api_key, ai_base_url, ai_model
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class ModelProviderError(RuntimeError):
    def __init__(self, code: str, message: str, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable


class ModelResponse(BaseModel):
    kind: str
    payload: dict[str, Any] = Field(default_factory=dict)
    latency_ms: int = 0
    token_usage: dict[str, Any] = Field(default_factory=dict)
    provider_request_id: str | None = None


class ModelProvider(Protocol):
    async def complete(self, messages: list[dict[str, str]], *, request_id: str | None = None) -> ModelResponse:
        ...


class ScriptedFakeModel:
    """No-network model used by unit and deterministic evaluation tests."""

    def __init__(self, responses: list[ModelResponse | dict[str, Any]]) -> None:
        self.responses = [response if isinstance(response, ModelResponse) else ModelResponse(**response) for response in responses]
        self.calls: list[list[dict[str, str]]] = []

    async def complete(self, messages: list[dict[str, str]], *, request_id: str | None = None) -> ModelResponse:
        self.calls.append(messages)
        if not self.responses:
            raise ModelProviderError("internal_error", "Fake model script is exhausted")
        response = self.responses.pop(0)
        return response.model_copy(update={"provider_request_id": request_id or str(uuid.uuid4())})


@dataclass
class OpenAICompatibleModel:
    """Minimal adapter; the response is normalized before entering the Agent."""

    base_url: str
    api_key: str
    model: str
    timeout_seconds: float = 60.0

    @classmethod
    def from_env(cls) -> OpenAICompatibleModel:
        return cls(
            base_url=ai_base_url().rstrip("/"),
            api_key=ai_api_key(),
            model=ai_model(),
        )

    async def complete(self, messages: list[dict[str, str]], *, request_id: str | None = None) -> ModelResponse:
        if not self.api_key:
            raise ModelProviderError("permission_denied", "AI provider is not configured")
        started = time.perf_counter()
        body = response = None
        for attempt in range(3):
            try:
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    response = await client.post(
                        f"{self.base_url}/chat/completions",
                        headers={"Authorization": f"Bearer {self.api_key}", "X-Request-ID": request_id or str(uuid.uuid4())},
                        json={"model": self.model, "messages": messages, "response_format": {"type": "json_object"}},
                    )
                    response.raise_for_status()
                    body = response.json()
                break
            except httpx.TimeoutException as exc:
                raise ModelProviderError("dependency_timeout", "AI provider timed out", True) from exc
            except httpx.HTTPStatusError as exc:
                retryable = exc.response.status_code in {429, 500, 502, 503, 504}
                code = "rate_limited" if exc.response.status_code == 429 else "internal_error"
                error = ModelProviderError(code, "AI provider request failed", retryable)
                if not retryable or attempt == 2:
                    raise error from exc
                retry_after = exc.response.headers.get("Retry-After", "")
                try:
                    delay = max(float(retry_after), 5.0 * 2 ** attempt)
                except ValueError:
                    delay = 5.0 * 2 ** attempt
                logger.warning("AI provider %s; retrying in %.0fs (attempt %d/3)", code, delay, attempt + 1)
                await asyncio.sleep(delay)
            except httpx.HTTPError as exc:
                error = ModelProviderError("internal_error", "AI provider request failed", True)
                if attempt == 2:
                    raise error from exc
                logger.warning("AI provider connection error; retrying in %.0fs (attempt %d/3)", 5.0 * 2 ** attempt, attempt + 1)
                await asyncio.sleep(5.0 * 2 ** attempt)
        try:
            content = body["choices"][0]["message"]["content"]
            import json

            payload = json.loads(content) if isinstance(content, str) else content
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ModelProviderError("internal_error", "AI provider returned an invalid response") from exc
        return ModelResponse(
            kind=payload.get("kind", "final"),
            payload=payload.get("payload", payload),
            latency_ms=round((time.perf_counter() - started) * 1000),
            token_usage=body.get("usage", {}),
            provider_request_id=response.headers.get("x-request-id") or request_id,
        )
