"""Scripted fake LLM for --mock runs and tests: schema-valid canned outputs, no network.

Scenarios (per concept):
  accept              both critics pass on attempt 1
  revise_then_accept  critic A asks for a revision on attempt 1, then both pass
  give_up_max         critic A asks for a revision on every attempt (gives up after 3)
  concept_unusable    both critics say concept_unusable
  validation_failure  attempt 1 has a quote that isn't in the passage; attempt 2 is fine
  blind_mismatch      critic B answers a wrong letter blind on attempt 1, then right
  malformed_json      critic B's first review is not JSON; the retry is valid
"""

from __future__ import annotations

import hashlib
import json
import re

from llm import CallMeta
from tools.passages import WORD, normalize_ws, split_sentences

SCENARIOS = (
    "accept", "revise_then_accept", "give_up_max", "concept_unusable", "validation_failure", "blind_mismatch",
    "malformed_json",
)
ORDINALS = ["Бірінші", "Екінші", "Үшінші", "Төртінші"]


def _tool_call(name: str, args: dict, n: int) -> dict:
    return {"id": f"call_{name}_{n}", "type": "function", "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}


def _draft(concept: dict, passage_text: str, bad_quote: bool) -> dict:
    span = None
    if concept["subtype"] == "interpret_in_context":
        sents = split_sentences(passage_text)
        ok = [i for i, s in enumerate(sents) if len(WORD.findall(s)) <= 60]
        span = {"start": ok[0], "end": ok[0]} if ok else {"start": 0, "end": 0}
    # term_implication options state two effects, comma-separated (tools/checks.py)
    tail = ", пайда өзгермейді" if concept["subtype"] == "term_implication" else ""
    return {
        "concept_id": concept["concept_id"],
        "subtype": concept["subtype"],
        "question_kk": f"«{concept['term_kk']}» ұғымы нені білдіреді?",
        "correct_option_kk": f"{ORDINALS[0]} қаржылық түсіндірме{tail}",
        "distractors": [{"text_kk": f"{o} қаржылық түсіндірме{tail}", "why_wrong": "mock distractor"} for o in ORDINALS[1:]],
        "key_terms_kk": [concept["term_kk"]],
        "evidence_quote": "ойдан шығарылған дәйексөз" if bad_quote else concept["evidence_quote"],
        "excerpt_span": span,
        "rationale": "mock rationale",
        "changes": [],
    }


def _review(verdict: str, error: bool) -> dict:
    issues = []
    if error:
        issues.append({"code": "AMBIGUOUS_QUESTION", "severity": "ERROR", "location": "question",
                       "explanation": "mock: the question is ambiguous", "suggested_fix": None})
    return {"verdict": verdict, "term_dependent": True, "issues": issues,
            "scores": {"correctness": 3, "single_answer": 3, "naturalness": 2, "term_dependence": 3}}


def _wrong(letter: str) -> str:
    return "ABCD"[("ABCD".index(letter) + 1) % 4]


def miner_output(text: str) -> dict:
    words = normalize_ws(text).split()
    quote = " ".join(words[:30])
    cyr = [w.strip("«»,.;:()") for w in words[:30] if re.fullmatch(r"[«(]?[а-яәғқңөұүһі]{6,}[»),.;:]*", w, re.I)]
    terms = sorted(dict.fromkeys(cyr), key=lambda w: (-len(w), w))[:2]
    return {"candidates": [
        {"term_kk": t, "concept_en": "mock concept", "evidence_quote": quote,
         "confusable_terms_kk": ["таза пайда", "түсім"],
         "suitable_subtypes": ["pick_instrument", "interpret_in_context", "term_implication", "near_synonyms"],
         "why_testable": "mock", "is_company_specific": False}
        for t in terms
    ]}


class MockScript:
    def __init__(self, scenarios: dict[str, str] | None = None, default: str = "accept", rotate: bool = False):
        self.scenarios = scenarios or {}
        self.default = default
        self.rotate = rotate

    def scenario(self, concept_id: str | None) -> str:
        if concept_id in self.scenarios:
            return self.scenarios[concept_id]
        if self.rotate and concept_id:
            return SCENARIOS[int(hashlib.sha256(concept_id.encode()).hexdigest(), 16) % len(SCENARIOS)]
        return self.default

    def __call__(self, role: str, messages: list[dict], meta: CallMeta, request: dict) -> dict:
        sc = self.scenario(meta.concept_id)
        attempt = meta.attempt or 1
        if role == "miner":
            text = messages[-1]["content"].split("<passage>\n", 1)[1].rsplit("\n</passage>", 1)[0]
            return {"content": json.dumps(miner_output(text), ensure_ascii=False)}
        if role == "writer":
            if messages[-1]["role"] == "user" and "submit_draft now" not in str(messages[-1]["content"]):
                return {"content": None, "tool_calls": [_tool_call("search_passages", {"query": meta.extra["concept"]["term_kk"], "topic": None, "k": 2}, attempt)],
                        "reasoning_details": [{"type": "reasoning.encrypted", "data": f"mock-signature-{attempt}"}]}
            bad = sc == "validation_failure" and attempt == 1
            draft = _draft(meta.extra["concept"], meta.extra["passage_text"], bad)
            return {"content": None, "tool_calls": [_tool_call("submit_draft", draft, attempt)]}
        gold = meta.extra["answer"]
        if meta.node.endswith("_blind"):
            ans = gold
            if sc == "blind_mismatch" and role == "critic_b" and attempt == 1:
                ans = _wrong(gold)
            return {"content": json.dumps({"answer": ans, "reason": "mock blind reason"})}
        # review
        retry = "failed validation" in str(messages[-1].get("content"))
        if sc == "malformed_json" and role == "critic_b" and attempt == 1 and not retry:
            return {"content": "{not valid json"}
        if sc == "concept_unusable" and role != "reference":
            return {"content": json.dumps(_review("concept_unusable", False))}
        if role == "critic_a" and ((sc == "revise_then_accept" and attempt == 1) or sc == "give_up_max"):
            return {"content": json.dumps(_review("revise", True))}
        return {"content": json.dumps(_review("pass", False))}
