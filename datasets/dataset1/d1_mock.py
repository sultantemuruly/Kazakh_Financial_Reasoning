"""Scripted fake LLM for dataset1 --mock runs and tests: schema-valid outputs, no network.

Used with Track A's llm.MockClient: `MockScript()(role, messages, meta, request)` returns an
assistant message. Per term (queue position):
  position % 5 == 3   the writer's first task carries lettered options (code check rejects it)
  position % 5 == 4   the critic rejects the first task it sees (NOT_SUPPORTED)
  otherwise           every task passes
"""

from __future__ import annotations

import json
import random
import re

from llm import CallMeta

KK_WORD = re.compile(r"[а-яәғқңөұүһі]{5,}", re.I)


def _words(text: str, seed: str, n: int) -> list[str]:
    ws = sorted(set(w.lower() for w in KK_WORD.findall(text)))
    rng = random.Random(seed)
    rng.shuffle(ws)
    return ws[:n] or ["қаржы"]


class MockScript:
    def __call__(self, role: str, messages: list[dict], meta: CallMeta, request: dict) -> dict:
        if role == "miner":
            return {"content": json.dumps(self.miner(meta.extra["passage"]), ensure_ascii=False)}
        if role == "writer":
            return {"content": json.dumps(self.writer(meta.extra["queue"]), ensure_ascii=False)}
        if role == "critic":
            return {"content": json.dumps(self.critic(meta.extra["queue"], meta.extra["tasks"]), ensure_ascii=False)}
        raise ValueError(role)

    @staticmethod
    def miner(p: dict) -> dict:
        ws = sorted({w.lower() for w in KK_WORD.findall(p["text"]) if len(w) >= 8}, key=lambda w: (-len(w), w))[:2]
        return {"terms": [{"term_kk": w, "field": "banking"} for w in ws]}

    @staticmethod
    def writer(q: dict) -> dict:
        term = q["term_kk"]
        ctx = _words(" ".join(e["text"] for e in q["excerpts"]), q["term_id"], 12)
        tasks = []
        for i, tt in enumerate(q["task_types"]):
            body = " ".join(ctx[(i * 3) % len(ctx):][:6] or ctx[:6])
            t2 = None
            if tt == "distinguish":
                t2 = q.get("term2_kk") or "өзге міндеттеме"
                user = f"«{term}» мен «{t2}» ұғымдарының айырмашылығы неде?"
                ans = f"{term} {body} дегенді білдіреді. Ал {t2} мүлде басқа жағдайға қатысты."
            elif tt == "name_term":
                user = f"Мына сипаттамаға қандай ұғым сәйкес келеді: {' '.join(ctx[:3])} байланысты төлем?"
                user = user if not any(w in user.lower() for w in term.lower().split()) else "Бұл ұғым қалай аталады?"
                ans = f"Бұл – {term}. Ол {body} байланысты."
            elif tt == "explain_in_context":
                user = f"Мәтінде «{term}» нені білдіреді?"
                ans = f"Мұнда {term} {body} дегенді білдіреді."
            elif tt == "passage_question":
                user = f"Мәтін бойынша {term} не үшін қажет?"
                ans = f"{term} {body} үшін қажет."
            else:
                user = f"{term.capitalize()} деген не?"
                ans = f"{term.capitalize()} – {body}."
            if i == 0 and q["position"] % 5 == 3:
                user += " A) бірінші B) екінші"
            tasks.append({"task_type": tt, "term2_kk": t2, "user": user, "assistant": ans})
        return {"term_kk": term, "tasks": tasks}

    @staticmethod
    def critic(q: dict, tasks: list[dict]) -> dict:
        out = []
        for j, t in enumerate(tasks):
            if j == 0 and q["position"] % 5 == 4:
                out.append({"task_index": t["task_index"], "verdict": "reject", "code": "NOT_SUPPORTED",
                            "reason": "mock: unsupported figure"})
            else:
                out.append({"task_index": t["task_index"], "verdict": "accept", "code": None, "reason": "mock: fine"})
        return {"verdicts": out}
