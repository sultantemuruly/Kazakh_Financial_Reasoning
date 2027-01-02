"""Scripted fake LLM for `--mock` runs and offline tests. Never touches network or real data files."""

from __future__ import annotations

import hashlib
import json

SCENARIOS = (
    "accept", "revise_then_accept", "give_up_max", "template_unusable",
    "validation_failure", "blind_mismatch", "malformed_json",
)

# Minimal, clean step templates used ONLY by mock runs so tests can exercise the accept path.
KNOWN_STEPS = {
    "quick_ratio": [
        {"text": "Тез өтімділік коэффициенті: тез өтімді активтерді ағымдағы міндеттемелерге бөлеміз = [[qr|({ca}-{inv})/{cl}]].", "when": None}
    ],
    "bank_capital_adequacy": [
        {"text": "Капиталдың салымдық активтерге қатынасы (пайызбен): [[car|{cap}/{rwa}*100]]%.", "when": None}
    ],
    "irr_flows": [
        {"text": "Ішкі өтімділік мөлшерлемесі: [[irr|irr(-{inv}, {cf1}, {cf2}, {cf3})]]%.", "when": None}
    ],
    "gordon_share_value": [
        {"text": "Акцияның теориялық бағасы: келесі жылғы күтілетін дивидендтің талап етілетін кірістілік пен өсу айырмасына қатынасы = [[value|{d0}*(1+{g}/100)/(({k}-{g})/100)]] теңге.", "when": None}
    ],
}

BAD_STEPS = [{"text": "Есептеу нәтижесі: [[tmp|1+1]]", "when": None}]


def _draft(tid: str, attempt: int, bad_first: bool) -> dict:
    steps = [dict(s) for s in (BAD_STEPS if (bad_first and attempt == 1) else KNOWN_STEPS.get(tid, BAD_STEPS))]
    if attempt > 1 and tid == "quick_ratio":
        # Writer actually rephrases on revision so critic request hashes are new (no replay of old verdict).
        steps[0]["text"] = "Тез өтімділік коэффициенті: тез өтімді активтерді ағымдағы міндеттемелерге бөлу = [[qr|({ca}-{inv})/{cl}]]."
    return {
        "template_id": tid,
        "steps": steps,
        "rationale": "mock writer rationale",
        "changes": ["mock fix"] if attempt > 1 else [],
    }


def _review(verdict: str, code: str | None = None) -> dict:
    issues = []
    if code:
        issues.append({
            "code": code, "severity": "ERROR", "fill": None, "step_number": 1,
            "explanation": "mock issue for testing routing", "suggestion_en": None,
        })
    return {
        "analysis_en": "mock step check: MATCH",
        "verdict": verdict, "issues": issues,
        "scores": {"method": 3, "language": 3, "clarity": 3},
    }


class MockScript:
    def __init__(self, scenarios: dict[str, str] | None = None, default: str = "accept", rotate: bool = False):
        self.scenarios = scenarios or {}
        self.default = default
        self.rotate = rotate

    def scenario(self, tid: str) -> str:
        if tid in self.scenarios:
            return self.scenarios[tid]
        if self.rotate:
            return SCENARIOS[int(hashlib.sha256(tid.encode()).hexdigest(), 16) % len(SCENARIOS)]
        return self.default

    def __call__(self, role: str, messages: list[dict], meta, request: dict) -> dict:
        tid = meta.concept_id or (meta.extra or {}).get("template_id") or ""
        sc = self.scenario(tid)
        attempt = meta.attempt or 1

        if role == "writer":
            d = _draft(tid, attempt, sc == "validation_failure")
            return {"content": json.dumps(d, ensure_ascii=False)}

        rows = (meta.extra or {}).get("rows", [])
        if meta.node.endswith("_blind"):
            answers = [
                {"item_number": i, "answer": float(r["answer"]), "method_en": "mock exact formula"}
                for i, r in enumerate(rows, start=1)
            ]
            if sc == "blind_mismatch" and role == "critic_b" and attempt == 1 and answers:
                answers[0]["answer"] = answers[0]["answer"] + max(1.0, abs(answers[0]["answer"]) * 0.05)
                answers[0]["method_en"] = "mock wrong method"
            return {"content": json.dumps({"answers": answers}, ensure_ascii=False)}

        # review
        retry = "failed validation" in str(messages[-1].get("content", ""))
        if sc == "malformed_json" and role == "critic_b" and attempt == 1 and not retry:
            return {"content": "{not valid json"}
        if sc == "template_unusable" and role in ("critic_a", "critic_b"):
            return {"content": json.dumps(_review("template_unusable", "AMBIGUOUS_METHOD"), ensure_ascii=False)}
        if role == "critic_a" and ((sc == "revise_then_accept" and attempt == 1) or sc == "give_up_max"):
            return {"content": json.dumps(_review("revise", "WRONG_METHOD"), ensure_ascii=False)}
        return {"content": json.dumps(_review("pass"), ensure_ascii=False)}
