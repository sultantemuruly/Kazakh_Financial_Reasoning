"""LLM access for Track A: OpenRouter through the official openai SDK, a call log, a replay
cache, cost tracking, structured-output parsing and a scripted mock client.

Every request and response goes to runs/<run_id>/llm_calls.jsonl. A request is keyed by a hash of
(model, prompt version, messages, tools, response format, extra body); if the same request is
already in the log, its response is replayed and nothing is paid. OpenRouter-specific fields
(service_tier, reasoning, provider, cache_control) travel in `extra_body` or in the messages.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from pydantic import BaseModel, ValidationError

from schemas import response_format as schema_format

BASE_URL = "https://openrouter.ai/api/v1"
RETRY_STATUS = {408, 409, 425, 429, 500, 502, 503, 504, 529}
MAX_RETRIES = 5


class FlexTierError(RuntimeError):
    """The writer was served at a tier other than the required one (billed at a higher price)."""


class OutputValidationError(RuntimeError):
    """A structured output failed Pydantic validation twice."""


class SpendStop(RuntimeError):
    """The run's paid spend reached the hard stop: no further paid call is sent."""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class CallMeta:
    node: str
    concept_id: str | None = None
    attempt: int | None = None
    prompt_version: str | None = None
    extra: dict = field(default_factory=dict)  # not logged; lets the mock see the concept/item


@dataclass
class LLMResult:
    message: dict
    usage: dict
    cost: float
    model: str
    provider: str | None
    service_tier: str | None
    request_hash: str
    replayed: bool


def request_hash(payload: dict) -> str:
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class CallLog:
    """Append-only JSONL log of calls; also the replay cache. Thread-safe."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._cache: dict[str, dict] = {}
        self._spent: dict[str | None, float] = {}  # concept_id -> paid cost; running sum, no re-reads
        if self.path.exists():
            for rec in self.records():
                self._count(rec)
                if not rec.get("replayed") and rec.get("response") is not None and not rec.get("error"):
                    self._cache.setdefault(rec["request_hash"], rec["response"])

    def _count(self, rec: dict) -> None:
        if not rec.get("replayed") and rec.get("cost"):
            k = rec.get("concept_id")
            self._spent[k] = self._spent.get(k, 0.0) + float(rec["cost"])

    def records(self) -> list[dict]:
        if not self.path.exists():
            return []
        with open(self.path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def lookup(self, h: str) -> dict | None:
        with self._lock:
            return self._cache.get(h)

    def append(self, rec: dict) -> None:
        line = json.dumps(rec, ensure_ascii=False)
        with self._lock:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
            self._count(rec)
            if not rec.get("replayed") and rec.get("response") is not None and not rec.get("error"):
                self._cache.setdefault(rec["request_hash"], rec["response"])

    def spend(self, concept_id: str | None = None) -> float:
        """Sum of usage.cost over calls actually paid (replays cost nothing), mining included."""
        with self._lock:
            if concept_id is None:
                return sum(self._spent.values())
            return self._spent.get(concept_id, 0.0)


def _usage_summary(usage: dict | None) -> dict:
    u = usage or {}
    pd = u.get("prompt_tokens_details") or {}
    cd = u.get("completion_tokens_details") or {}
    return {
        "prompt_tokens": u.get("prompt_tokens"),
        "completion_tokens": u.get("completion_tokens"),
        "cached_tokens": pd.get("cached_tokens"),
        "cache_write_tokens": pd.get("cache_write_tokens"),
        "reasoning_tokens": cd.get("reasoning_tokens"),
        "total_tokens": u.get("total_tokens"),
    }


def price_estimate(price: dict | None, usage: dict) -> float:
    """Upper-bound cost from token counts at uncached list prices, for a paid response that came
    back without usage.cost. Reasoning tokens are billed as output and included in completion_tokens."""
    p = price or {}
    return ((usage.get("prompt_tokens") or 0) * p.get("in", 0) + (usage.get("completion_tokens") or 0) * p.get("out", 0)) / 1e6


class BaseClient:
    """Shared logic: hashing, replay, logging, structured output. Subclasses implement `_send`.

    `hard_stop`: once the log's paid spend reaches it, every further paid call raises SpendStop
    before it is sent (replays still work). This is the mid-concept abort."""

    def __init__(self, models: dict, log: CallLog, run_id: str, hard_stop: float | None = None):
        self.models = models
        self.log = log
        self.run_id = run_id
        self.hard_stop = hard_stop

    # -- subclasses
    def _send(self, role: str, kwargs: dict, extra_body: dict, meta: CallMeta) -> dict:
        raise NotImplementedError

    # -- public
    def chat(
        self,
        role: str,
        messages: list[dict],
        meta: CallMeta,
        *,
        tools: list[dict] | None = None,
        tool_choice: Any = None,
        response_format: dict | None = None,
    ) -> LLMResult:
        mcfg = self.models[role]
        kwargs: dict[str, Any] = {"model": mcfg["id"], "messages": messages}
        if mcfg.get("max_tokens"):
            kwargs["max_tokens"] = mcfg["max_tokens"]
        if tools:
            kwargs["tools"] = tools
        if tool_choice is not None:
            kwargs["tool_choice"] = tool_choice
        if response_format is not None:
            kwargs["response_format"] = response_format
        extra_body = json.loads(json.dumps(mcfg.get("extra_body") or {}))
        h = request_hash({"kwargs": kwargs, "extra_body": extra_body, "prompt_version": meta.prompt_version})

        cached = self.log.lookup(h)
        replayed = cached is not None
        t0 = time.monotonic()
        error = None
        if replayed:
            resp = cached
        else:
            if self.hard_stop is not None and self.log.spend() >= self.hard_stop:
                raise SpendStop(f"hard stop: spent ${self.log.spend():.4f} >= ${self.hard_stop:.2f}; "
                                f"{role} call for {meta.concept_id or meta.node} not sent")
            try:
                resp = self._send(role, kwargs, extra_body, meta)
            except FlexTierError:
                raise
            except Exception as e:  # logged, then re-raised
                error = f"{type(e).__name__}: {e}"
                resp = None
        latency = round(time.monotonic() - t0, 3)

        usage = (resp or {}).get("usage") or {}
        cost = float(usage.get("cost") or 0.0)
        cost_source = "usage.cost"
        if resp is not None and not replayed and usage.get("cost") is None:
            cost, cost_source = price_estimate(mcfg.get("price"), usage), "price_estimate"
        tier = (resp or {}).get("service_tier")
        rec = {
            "ts": now_iso(),
            "run_id": self.run_id,
            "node": meta.node,
            "role": role,
            "concept_id": meta.concept_id,
            "attempt": meta.attempt,
            "model": mcfg["id"],
            "model_served": (resp or {}).get("model"),
            "provider": (resp or {}).get("provider"),
            "service_tier": tier,
            "prompt_version": meta.prompt_version,
            "request_hash": h,
            "replayed": replayed,
            "tokens": _usage_summary(usage),
            "cost": 0.0 if replayed else cost,
            "cost_source": cost_source,
            "latency_s": latency,
            "error": error,
            "request": {**kwargs, "extra_body": extra_body},
            "response": resp,
        }
        self.log.append(rec)
        if error:
            raise RuntimeError(f"{role} call failed: {error}")

        need = mcfg.get("require_service_tier")
        if need and tier != need and not replayed:
            raise FlexTierError(
                f"{role} ({mcfg['id']}) was served with service_tier={tier!r}, not {need!r}; "
                "it was billed at that tier. Stopping the run."
            )
        choice = (resp.get("choices") or [{}])[0]
        return LLMResult(
            message=choice.get("message") or {},
            usage=usage,
            cost=cost,
            model=mcfg["id"],
            provider=resp.get("provider"),
            service_tier=tier,
            request_hash=h,
            replayed=replayed,
        )

    def structured(
        self, role: str, messages: list[dict], model_cls: type[BaseModel], meta: CallMeta, name: str | None = None
    ) -> BaseModel:
        """Call with a strict json_schema response format and validate with Pydantic. On failure,
        retry once with the validation error appended; then raise OutputValidationError."""
        fmt = schema_format(model_cls, name)
        msgs = list(messages)
        last_err = None
        for _ in range(2):
            res = self.chat(role, msgs, meta, response_format=fmt)
            content = res.message.get("content") or ""
            try:
                return model_cls.model_validate_json(strip_fences(content))
            except (ValidationError, ValueError) as e:
                last_err = e
                self.log.append(
                    {"ts": now_iso(), "run_id": self.run_id, "node": meta.node, "role": role,
                     "concept_id": meta.concept_id, "attempt": meta.attempt, "replayed": True, "cost": 0.0,
                     "parse_error": str(e)[:2000], "request_hash": res.request_hash}
                )
                msgs = msgs + [
                    {"role": "assistant", "content": content},
                    {"role": "user", "content": f"Your output failed validation:\n{str(e)[:1500]}\nReturn corrected JSON only."},
                ]
        raise OutputValidationError(f"{role}/{meta.node} output invalid twice: {last_err}")


def strip_fences(s: str) -> str:
    s = s.strip()
    m = re.match(r"^```(?:json)?\s*(.*?)\s*```$", s, re.S)
    return m.group(1) if m else s


class OpenRouterClient(BaseClient):
    def __init__(self, models: dict, log: CallLog, run_id: str, api_key: str | None = None, sleep=time.sleep,
                 hard_stop: float | None = None, timeout_s: float = 240):
        super().__init__(models, log, run_id, hard_stop)
        from openai import OpenAI

        key = api_key or os.environ.get("OPENROUTER_API_KEY")
        if not key:
            raise RuntimeError("OPENROUTER_API_KEY is not set (put it in the repo's .env)")
        self.client = OpenAI(base_url=BASE_URL, api_key=key, max_retries=0, timeout=timeout_s)
        self.sleep = sleep

    def _send(self, role: str, kwargs: dict, extra_body: dict, meta: CallMeta) -> dict:
        import openai

        delay = 4.0
        for attempt in range(MAX_RETRIES + 1):
            try:
                resp = self.client.chat.completions.create(**kwargs, extra_body=extra_body)
                data = resp.model_dump()
                if data.get("error") or not data.get("choices"):
                    raise openai.APIError(f"empty or error response: {data.get('error')}", request=None, body=data)
                return data
            except (openai.APIConnectionError, openai.APITimeoutError, openai.APIError) as e:
                status = getattr(e, "status_code", None)
                retryable = status is None or status in RETRY_STATUS
                if not retryable or attempt == MAX_RETRIES:
                    raise
                self.sleep(delay)
                delay *= 2
        raise AssertionError("unreachable")


# ---------------------------------------------------------------- mock

Script = Callable[[str, list[dict], CallMeta, dict], dict]


class MockClient(BaseClient):
    """No network. `script(role, messages, meta, request)` returns an assistant message dict
    (content and/or tool_calls). Each call costs `cost_per_call` so spend logic can be tested."""

    def __init__(self, models: dict, log: CallLog, run_id: str, script: Script, cost_per_call: float = 0.001):
        super().__init__(models, log, run_id)
        self.script = script
        self.cost_per_call = cost_per_call
        self.calls = 0

    def _send(self, role: str, kwargs: dict, extra_body: dict, meta: CallMeta) -> dict:
        self.calls += 1
        msg = self.script(role, kwargs["messages"], meta, kwargs)
        msg = {"role": "assistant", "content": None, **msg}
        tier = (extra_body or {}).get("service_tier") or "standard"
        return {
            "id": f"mock-{self.calls}",
            "model": kwargs["model"],
            "provider": "mock",
            "service_tier": tier,
            "choices": [{"index": 0, "finish_reason": "stop", "message": msg}],
            "usage": {
                "prompt_tokens": 1000,
                "completion_tokens": 200,
                "total_tokens": 1200,
                "cost": self.cost_per_call,
                "prompt_tokens_details": {"cached_tokens": 0},
                "completion_tokens_details": {"reasoning_tokens": 50},
            },
        }
