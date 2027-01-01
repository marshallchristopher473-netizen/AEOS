"""Small client for SGLang's OpenAI-compatible endpoint."""

from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass
from typing import Any, Protocol

import httpx


@dataclass(frozen=True)
class Completion:
    text: str
    prompt_tokens: int
    cached_tokens: int
    completion_tokens: int
    ttft_s: float  # time to first token: close to prefill time when the server is idle
    latency_s: float
    finish_reason: str | None

    def usage(self) -> dict[str, Any]:
        record = asdict(self)
        del record["text"]
        return record


class ServingError(RuntimeError):
    """The model server failed or sent an unusable reply."""


class LLMClient(Protocol):
    def complete(
        self, messages: list[dict[str, str]], *, schema: dict[str, Any] | None, max_tokens: int, seed: int = 0
    ) -> Completion: ...


class SGLangClient:
    def __init__(self, base_url: str, model: str, *, timeout_s: float = 300.0,
                 transport: httpx.BaseTransport | None = None) -> None:
        self.model = model
        # trust_env=False: a proxy setting must not reroute prompts to another host.
        self._http = httpx.Client(base_url=base_url.rstrip("/"), trust_env=False, transport=transport,
                                  timeout=httpx.Timeout(timeout_s, connect=5.0))

    @classmethod
    def from_env(cls) -> SGLangClient:
        return cls(os.environ["SGLANG_BASE_URL"], os.environ["MODEL_NAME"])

    def close(self) -> None:
        self._http.close()

    def flush_cache(self) -> None:
        self._http.post("/flush_cache").raise_for_status()

    def complete(
        self, messages: list[dict[str, str]], *, schema: dict[str, Any] | None, max_tokens: int, seed: int = 0
    ) -> Completion:
        body: dict[str, Any] = {
            "model": self.model, "messages": messages, "max_tokens": max_tokens,
            "temperature": 0, "seed": seed, "stream": True, "stream_options": {"include_usage": True},
        }
        if schema is not None:
            body["response_format"] = {
                "type": "json_schema", "json_schema": {"name": "stage_output", "schema": schema, "strict": True}
            }
        started = time.perf_counter()
        first: float | None = None
        parts: list[str] = []
        usage: dict[str, Any] | None = None
        finish: str | None = None
        try:
            with self._http.stream("POST", "/v1/chat/completions", json=body) as response:
                if response.status_code != 200:
                    raise ServingError(f"model server returned HTTP {response.status_code}")
                for line in response.iter_lines():
                    if not line.startswith("data: ") or line == "data: [DONE]":
                        continue
                    chunk = json.loads(line[6:])
                    if "error" in chunk:
                        raise ServingError("model server reported an error mid-stream")
                    usage = chunk.get("usage") or usage
                    for choice in chunk.get("choices", []):
                        text = choice["delta"].get("content")
                        if text:
                            first = first if first is not None else time.perf_counter()
                            parts.append(text)
                        finish = choice.get("finish_reason") or finish
        except (httpx.HTTPError, json.JSONDecodeError) as exc:
            raise ServingError(f"model request failed: {type(exc).__name__}") from exc
        ended = time.perf_counter()
        if usage is None:
            raise ServingError("model server sent no usage data")
        details = usage.get("prompt_tokens_details")
        if details is None:
            # Without this, a missing flag would look like a 0% hit rate.
            raise ServingError("no cached-token count: start SGLang with --enable-cache-report")
        return Completion(
            text="".join(parts), prompt_tokens=usage["prompt_tokens"],
            cached_tokens=details["cached_tokens"], completion_tokens=usage["completion_tokens"],
            ttft_s=(first or ended) - started, latency_s=ended - started, finish_reason=finish,
        )
