"""llm.py: cost summing, replay cache, flex-tier stop, structured-output retry, back-off."""

import json

import httpx
import openai
import pytest

from llm import CallLog, CallMeta, FlexTierError, MockClient, OpenRouterClient, OutputValidationError
from runtime import load_config
from schemas import BlindAnswer

MODELS = load_config()["models"]


def mk(tmp_path, script, cost=0.01):
    return MockClient(MODELS, CallLog(tmp_path / "llm_calls.jsonl"), "t", script, cost_per_call=cost)


def blind_ok(role, messages, meta, req):
    return {"content": json.dumps({"answer": "B", "reason": "r"})}


def test_cost_sum_and_replay(tmp_path):
    c = mk(tmp_path, blind_ok, cost=0.02)
    msgs = [{"role": "user", "content": "сұрақ"}]
    m = CallMeta(node="x", concept_id="c1", attempt=1, prompt_version="v1")
    r1 = c.chat("critic_a", msgs, m)
    r2 = c.chat("critic_a", msgs, m)  # identical request -> replayed, not sent
    assert not r1.replayed and r2.replayed and c.calls == 1
    c.chat("critic_b", msgs, CallMeta(node="x", concept_id="c2", attempt=1, prompt_version="v1"))
    assert c.log.spend() == pytest.approx(0.04)
    assert c.log.spend("c1") == pytest.approx(0.02)
    # a fresh client on the same log replays from disk without paying
    c2 = mk(tmp_path, lambda *a: pytest.fail("should replay"))
    assert c2.chat("critic_a", msgs, m).replayed
    assert c2.log.spend() == pytest.approx(0.04)
    recs = c.log.records()
    assert {"ts", "node", "concept_id", "attempt", "model", "provider", "service_tier", "prompt_version",
            "request_hash", "tokens", "cost", "latency_s"} <= set(recs[0])
    assert recs[0]["tokens"]["cached_tokens"] == 0 and recs[0]["tokens"]["reasoning_tokens"] == 50


def test_prompt_version_changes_hash(tmp_path):
    c = mk(tmp_path, blind_ok)
    msgs = [{"role": "user", "content": "x"}]
    a = c.chat("critic_a", msgs, CallMeta(node="x", prompt_version="v1"))
    b = c.chat("critic_a", msgs, CallMeta(node="x", prompt_version="v2"))
    assert a.request_hash != b.request_hash and not b.replayed


def test_non_flex_writer_stops_and_is_logged(tmp_path):
    models = json.loads(json.dumps(MODELS))
    c = MockClient(models, CallLog(tmp_path / "l.jsonl"), "t", lambda *a: {"content": "hi"})
    c.chat("writer", [{"role": "user", "content": "a"}], CallMeta(node="generate"))  # flex: fine
    models["writer"]["extra_body"]["service_tier"] = "standard"  # simulate a non-flex response
    with pytest.raises(FlexTierError):
        c.chat("writer", [{"role": "user", "content": "b"}], CallMeta(node="generate"))
    recs = c.log.records()
    assert recs[-1]["service_tier"] == "standard" and recs[-1]["cost"] > 0


def test_structured_retry_then_success(tmp_path):
    seen = []

    def script(role, messages, meta, req):
        seen.append(messages)
        if len(seen) == 1:
            return {"content": "{bad json"}
        assert "failed validation" in messages[-1]["content"]
        return {"content": "```json\n" + json.dumps({"answer": "A", "reason": "r"}) + "\n```"}

    c = mk(tmp_path, script)
    out = c.structured("critic_a", [{"role": "user", "content": "q"}], BlindAnswer, CallMeta(node="b"))
    assert out.answer == "A" and len(seen) == 2
    assert any(r.get("parse_error") for r in c.log.records())
    req = c.log.records()[0]["request"]
    assert req["response_format"]["json_schema"]["strict"] is True


def test_structured_fails_twice(tmp_path):
    c = mk(tmp_path, lambda *a: {"content": json.dumps({"answer": "Z", "reason": "r"})})
    with pytest.raises(OutputValidationError):
        c.structured("critic_a", [{"role": "user", "content": "q"}], BlindAnswer, CallMeta(node="b"))


def _resp(tier="flex"):
    return {"id": "x", "model": "m", "provider": "Google", "service_tier": tier,
            "choices": [{"index": 0, "message": {"role": "assistant", "content": "ok"}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cost": 0.003,
                      "prompt_tokens_details": {"cached_tokens": 4}}}


class FakeCompletions:
    def __init__(self, outcomes):
        self.outcomes, self.kwargs = list(outcomes), []

    def create(self, **kw):
        self.kwargs.append(kw)
        o = self.outcomes.pop(0)
        if isinstance(o, Exception):
            raise o

        class R:
            def model_dump(self_inner):
                return o

        return R()


def _client(tmp_path, outcomes):
    sleeps = []
    c = OpenRouterClient(MODELS, CallLog(tmp_path / "l.jsonl"), "t", api_key="k", sleep=sleeps.append)
    fake = FakeCompletions(outcomes)
    c.client = type("C", (), {"chat": type("Ch", (), {"completions": fake})()})()
    return c, fake, sleeps


def _rate_limited():
    req = httpx.Request("POST", "https://openrouter.ai/api/v1/chat/completions")
    return openai.RateLimitError("flex capacity", response=httpx.Response(429, request=req), body=None)


def test_openrouter_backoff_keeps_flex(tmp_path):
    c, fake, sleeps = _client(tmp_path, [_rate_limited(), _rate_limited(), _resp()])
    r = c.chat("writer", [{"role": "user", "content": "a"}], CallMeta(node="generate"))
    assert r.cost == 0.003 and r.service_tier == "flex"
    assert sleeps == [4.0, 8.0]
    assert all(k["extra_body"]["service_tier"] == "flex" for k in fake.kwargs)
    assert c.log.records()[-1]["tokens"]["cached_tokens"] == 4


def test_openrouter_gives_up_after_five_retries(tmp_path):
    c, fake, sleeps = _client(tmp_path, [_rate_limited()] * 6)
    with pytest.raises(RuntimeError):
        c.chat("writer", [{"role": "user", "content": "a"}], CallMeta(node="generate"))
    assert len(sleeps) == 5 and c.log.records()[-1]["error"]


def test_openrouter_non_flex_stops(tmp_path):
    c, _, _ = _client(tmp_path, [_resp(tier="standard")])
    with pytest.raises(FlexTierError):
        c.chat("writer", [{"role": "user", "content": "a"}], CallMeta(node="generate"))


def test_hard_stop_blocks_paid_calls_but_not_replays(tmp_path):
    from llm import SpendStop

    c = mk(tmp_path, blind_ok, cost=0.02)
    c.hard_stop = 0.04
    m = lambda cid: CallMeta(node="x", concept_id=cid, attempt=1, prompt_version="v1")
    c.chat("critic_a", [{"role": "user", "content": "1"}], m("c1"))
    c.chat("critic_a", [{"role": "user", "content": "2"}], m("c1"))  # spend now $0.04
    with pytest.raises(SpendStop):
        c.chat("critic_a", [{"role": "user", "content": "3"}], m("c2"))
    assert c.calls == 2 and c.log.spend() == pytest.approx(0.04)
    assert c.chat("critic_a", [{"role": "user", "content": "1"}], m("c1")).replayed  # replay is free


def test_spend_counts_every_paid_call_and_survives_reload(tmp_path):
    # a structured call whose output fails to parse twice is still paid twice
    c = mk(tmp_path, lambda *a: {"content": "not json"}, cost=0.01)
    with pytest.raises(OutputValidationError):
        c.structured("critic_a", [{"role": "user", "content": "q"}], BlindAnswer, CallMeta(node="b", concept_id="c1"))
    assert c.log.spend() == pytest.approx(0.02) and c.log.spend("c1") == pytest.approx(0.02)
    assert CallLog(tmp_path / "llm_calls.jsonl").spend() == pytest.approx(0.02)  # same total read back from disk


def test_missing_usage_cost_falls_back_to_price_estimate(tmp_path):
    resp = _resp()
    del resp["usage"]["cost"]
    resp["usage"].update(prompt_tokens=1_000_000, completion_tokens=100_000)
    c, _, _ = _client(tmp_path, [resp])
    r = c.chat("writer", [{"role": "user", "content": "a"}], CallMeta(node="generate"))
    p = MODELS["writer"]["price"]
    assert r.cost == pytest.approx(p["in"] + 0.1 * p["out"])
    rec = c.log.records()[-1]
    assert rec["cost_source"] == "price_estimate" and c.log.spend() == pytest.approx(r.cost)


def test_check_key_limit():
    from report import check_key_limit

    assert check_key_limit(5.0, lambda: {"limit": 5, "limit_remaining": 4.98, "usage": 0.02}) is None
    assert "no spend limit" in check_key_limit(5.0, lambda: {"limit": None, "limit_remaining": None})
    assert "> $5.00" in check_key_limit(5.0, lambda: {"limit": 30, "limit_remaining": 5.65})
    assert "could not read" in check_key_limit(5.0, lambda: (_ for _ in ()).throw(RuntimeError("net")))
