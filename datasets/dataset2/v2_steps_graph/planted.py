"""Review-only planted-flaw bake-off for candidate critic B models.

Builds clean controls and flawed variants of code-validated pilot solutions whose defects live only
in Kazakh explanatory prose (ratio called percent, inverted/wrong formula, wrong sign or unit,
ungrammatical phrasing) while every <calc> expression, result and final answer stays unchanged.
Every flawed variant passes v2gen.convert / check_solution (and full validate_steps), proving code
checks alone cannot catch it. Nothing produced here is ever merged into any dataset.

Offline case build (no network, no client):
    uv run python dataset2/v2_steps_graph/planted.py --from-run <pilot-run> --build-only

Paid review-only run (owner approval required; one critic B per run dir, hard stop <= $0.40):
    uv run python dataset2/v2_steps_graph/planted.py --run bakeoff-mistral --critic-b mistral \
        --from-run pilot-mistral --max-spend 0.35 --hard-stop 0.38 --min-balance 0.75
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if str(Path(__file__).resolve().parents[1]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # dataset2/

from v2_steps_graph.common import load_config, read_jsonl, run_dir, ta_llm, with_critic_b_choice, v1, v2gen  # noqa: E402
from v2_steps_graph.nodes.critic import enforce_severity, review_messages  # noqa: E402
from v2_steps_graph.run import openrouter_credits_left  # noqa: E402
from v2_steps_graph.runtime import build_runtime  # noqa: E402
from v2_steps_graph.schemas import BlindBatch, BlindItemAnswer, ReviewOutput  # noqa: E402
from v2_steps_graph.specs import PILOT_IDS, load_v1_templates  # noqa: E402
from v2_steps_graph.validation import validate_steps  # noqa: E402

COMPACT_KEYS = ("fill", "question", "solution", "answer", "answer_text", "tolerance", "unit")

# Two realistic, code-invisible Kazakh method-prose flaws per pilot template:
# (flaw_code, target_step, replacement_instruction_prose_before_slot).
# The replacement becomes the step's own method instruction BEFORE [[...]] (prose states a wrong
# formula/sign/unit/method while <calc> computes Python's exact answer). Sentences contain no digits
# or braces so check_solution, style.py and number provenance all still pass.
FLAWS_BY_TEMPLATE: dict[str, list[tuple[str, int | str, str]]] = {
    "quick_ratio": [
        ("RATIO_AS_PERCENT",
         "last",
         "Тез өтімділікті пайыздық үлес ретінде есептеп, алынған мәнді тікелей пайызбен көрсетеміз"),
        ("WRONG_FORMULA",
         "last",
         "Қорларды шегерудің қажеті жоқ, тез өтімділік үшін барлық ағымдағы активтерді ағымдағы міндеттемелерге бөлеміз"),
    ],
    "bank_capital_adequacy": [
        ("PERCENT_AS_RATIO",
         "last",
         "Капиталдың RWA-ға қатынасы пайыз емес, бірлікке қатынас (коэффициент) ретінде алынатынын жазамыз"),
        ("WRONG_FORMULA",
         "last",
         "Капитал жеткіліктілігін табу үшін тәуекел арқылы өлшенген активтерді меншікті капиталға бөлеміз"),
    ],
    "irr_flows": [
        ("WRONG_METHOD",
         "last",
         "Ақша ағындарының уақыт мәні ескерілмейді, ішкі кірістілік нормасы үш жылғы кірістердің бастапқы инвестицияға жай орташа қатынасы ретінде табылады"),
        ("SIGN_ERROR",
         "last",
         "Бастапқы инвестиция мен ақша ағындарының таңбаларын ескермеу үшін олардың барлығын бірдей оң сомалар ретінде қосамыз"),
    ],
    "npv_flows_5y": [
        ("WRONG_FORMULA",
         "last",
         "Таза келтірілген құнды табу үшін келтірілген ақша ағындарының қосындысына бастапқы инвестицияны қосамыз"),
        ("TERM_WRONG",
         "last",
         "Таза келтірілген құнды мың теңге бірлігінде есептеп, нәтижені мың теңге ретінде жазамыз"),
    ],
    "npl_and_coverage": [
        ("WRONG_FORMULA",
         "last",
         "Проблемалы несиелерді жабу деңгейін табу үшін проблемалы несиелер сомасын провизиялар сомасына бөлеміз"),
        ("UNNATURAL_KK",
         "first",
         "Несиелер сомасын үлеске көбейтілеп шықан нәтиже сомалары портфельдегі болады"),
    ],
    "cash_conversion_cycle": [
        ("SIGN_ERROR",
         "last",
         "Ақша айналымының циклін есептеу үшін қорлар мерзімінен дебиторлық берешек мерзімін шегеріп, кредиторлық берешек мерзімін оған қосамыз"),
        ("TERM_WRONG",
         1,
         "Дебиторлық берешектің айналым мерзімін аймен өлшеу үшін қорлар мерзімін он екіге бөлеміз"),
    ],
}


def _flawed_step_prose(step, target_prose: str):
    """Replace step's prose before [[...]] with target_prose, keeping slot and unit suffix intact."""
    text = step if isinstance(step, str) else str(step.get("text", ""))
    m = v2gen.CALC_SLOT.search(text)
    if m:
        new_text = f"{target_prose}: {m.group(0)}{text[m.end():]}"
    else:
        new_text = target_prose.rstrip(".") + "."
    if isinstance(step, str):
        return new_text
    out = dict(step)
    out["text"] = new_text
    return out


def _compact(row: dict) -> dict:
    return {k: row[k] for k in COMPACT_KEYS if k in row}


def build_planted_cases(
    accepted_records: list[dict],
    *,
    template_ids: tuple[str, ...] | list[str] = PILOT_IDS,
    per_template: int = 2,
) -> list[dict]:
    """Build clean + flawed review cases from pipeline-accepted steps (code-validated here).

    Raises ValueError if an input template's clean steps fail deterministic validation, or if a
    planted flaw fails check_solution (which would mean the flaw is code-visible, not review-only).
    """
    by_id = {t["id"]: t for t in load_v1_templates()}
    cases: list[dict] = []
    for rec in accepted_records:
        tid = rec["template_id"]
        if tid not in template_ids:
            continue
        tpl = by_id[tid]
        clean_steps = rec["steps"]
        prior_left = set(rec.get("left_out_fills") or [])
        clean_res = validate_steps(tpl, clean_steps, check_leak=False, allow_left_out=prior_left)
        if clean_res["errors"]:
            raise ValueError(f"{tid}: clean steps fail code validation: {clean_res['errors'][:2]}")
        v1_by_fill = {r["fill"]: r for r in v1.generate_template(tpl)}
        clean_by_fill = {r["fill"]: r for r in clean_res["rows"]}
        excluded = {r["fill"] for r in v1.generate_template(tpl)
                    if (tid, r["fill"]) in v2gen.LEFT_OUT} | prior_left
        chosen_fills = [f for f in sorted(clean_by_fill) if f not in excluded][:per_template]
        flaws = FLAWS_BY_TEMPLATE[tid]

        for idx, fill in enumerate(chosen_fills):
            row_v1 = v1_by_fill[fill]
            cases.append({
                "case_id": f"{tid}-clean-{fill:02d}",
                "kind": "clean",
                "flaw_code": None,
                "template_id": tid,
                "fill": fill,
                "area": tpl["area"],
                "difficulty": tpl["difficulty"],
                "unit": tpl["unit"],
                "steps_yaml": clean_steps,
                "review_row": _compact(clean_by_fill[fill]),
            })
            code, target, target_prose = flaws[idx % len(flaws)]
            n_steps = max(1, len(clean_steps))
            if target == "first":
                target_i = 0
            elif target == "last":
                target_i = n_steps - 1
            else:
                target_i = int(target) % n_steps
            flawed_steps = [
                _flawed_step_prose(s, target_prose) if step_i == target_i else s
                for step_i, s in enumerate(clean_steps)
            ]
            v2gen.convert(row_v1, tpl, flawed_steps)  # must pass check_solution
            flawed_res = validate_steps(tpl, flawed_steps, check_leak=False, allow_left_out=prior_left)
            if flawed_res["errors"]:
                raise ValueError(f"{tid}: planted flaw {code} became code-visible: {flawed_res['errors'][:2]}")
            fr = next(r for r in flawed_res["rows"] if r["fill"] == fill)
            cases.append({
                "case_id": f"{tid}-{code}-{fill:02d}",
                "kind": "flawed",
                "flaw_code": code,
                "template_id": tid,
                "fill": fill,
                "area": tpl["area"],
                "difficulty": tpl["difficulty"],
                "unit": tpl["unit"],
                "steps_yaml": flawed_steps,
                "review_row": _compact(fr),
            })
    return cases


def score_reviews(records: list[dict]) -> dict:
    """Compute planted recall, clean false-reject rate, per-code recall and token/cost metrics."""
    reviews = [r for r in records if r.get("review") is not None]
    flawed = [r for r in reviews if r["kind"] == "flawed"]
    clean = [r for r in reviews if r["kind"] == "clean"]

    def flagged(r: dict) -> bool:
        rev = r["review"]
        return rev["verdict"] != "pass" or any(i["severity"] == "ERROR" for i in rev["issues"])

    def false_rejected(r: dict) -> bool:
        rev = r["review"]
        return rev["verdict"] in ("revise", "template_unusable") or any(i["severity"] == "ERROR" for i in rev["issues"])

    by_code: dict[str, list[bool]] = {}
    for r in flawed:
        by_code.setdefault(r["flaw_code"], []).append(flagged(r))

    tok_totals = {"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0}
    for r in reviews:
        for k in tok_totals:
            tok_totals[k] += int(r.get("tokens", {}).get(k) or 0)

    n_rev = len(reviews)
    return {
        "reviews_completed": n_rev,
        "flawed_total": len(flawed),
        "flawed_flagged": sum(1 for r in flawed if flagged(r)),
        "planted_recall": (sum(1 for r in flawed if flagged(r)) / len(flawed)) if flawed else None,
        "clean_total": len(clean),
        "clean_false_rejected": sum(1 for r in clean if false_rejected(r)),
        "false_reject_rate": (sum(1 for r in clean if false_rejected(r)) / len(clean)) if clean else None,
        "recall_by_flaw_code": {
            code: {"flagged": sum(vals), "total": len(vals), "recall": sum(vals) / len(vals)}
            for code, vals in sorted(by_code.items())
        },
        "tokens": tok_totals,
        "cost_usd": round(sum(float(r.get("cost") or 0.0) for r in reviews), 6),
        "errors_during_review": len([r for r in records if r.get("error")]),
    }


def run_reviews(rt, cases: list[dict], *, max_spend: float, mock: bool = False) -> tuple[list[dict], dict]:
    """Review each case independently (1 item per review call, controlled blind answers, no blind LLM calls)."""
    out_records: list[dict] = []
    stopped = None
    for case in cases:
        spent = rt.client.log.spend()
        if not mock and spent >= max_spend:
            stopped = f"bake-off max_spend reached before {case['case_id']} (spent ${spent:.4f} >= ${max_spend:.4f})"
            break
        state = {
            "task": {
                "template_id": case["template_id"], "difficulty": case["difficulty"],
                "unit": case["unit"], "area": case["area"],
            },
            "template_id": case["template_id"],
            "steps_yaml": case["steps_yaml"],
            "review_rows": [case["review_row"]],
        }
        rr = case["review_row"]
        blind = BlindBatch(answers=[BlindItemAnswer(
            item_number=1, answer=float(rr["answer"]), method_en="reference formula calculation",
        )])
        meta = ta_llm.CallMeta(
            node="critic_b_review", concept_id=case["case_id"], attempt=1,
            prompt_version=rt.prompt_version("critic_review"),
            extra={"rows": [rr], "template_id": case["template_id"], "bakeoff": True},
        )
        rec_out = {
            "case_id": case["case_id"], "kind": case["kind"], "flaw_code": case["flaw_code"],
            "template_id": case["template_id"], "fill": case["fill"],
        }
        try:
            review = rt.client.structured("critic_b", review_messages(rt, state, blind), ReviewOutput, meta)
            review = enforce_severity(review)
            rec_out["review"] = review.model_dump()
        except ta_llm.SpendStop as e:
            stopped = str(e)
            out_records.append({**rec_out, "review": None, "error": stopped})
            break
        except Exception as e:
            rec_out["error"] = f"{type(e).__name__}: {e}"[:300]
        # Attach exact token/cost totals for this case from CallLog (including any retry calls).
        logs = [r for r in rt.client.log.records() if r.get("concept_id") == case["case_id"] and r.get("response") is not None]
        tok_sum = {"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0}
        for lr in logs:
            for tk in tok_sum:
                tok_sum[tk] += int((lr.get("tokens") or {}).get(tk) or 0)
        rec_out["tokens"] = tok_sum
        rec_out["cost"] = rt.client.log.spend(case["case_id"])
        out_records.append(rec_out)
        rt.write_jsonl("bakeoff_results.jsonl", rec_out, key="case_id")

    summary = {
        "run_id": rt.run_id,
        "critic_b_model": rt.cfg["models"]["critic_b"]["id"],
        "prompt_versions": {k: rt.prompt_version(k) for k in ("critic_review",)},
        "mock": rt.is_mock,
        "stopped": stopped,
        "log_spend_usd": round(rt.client.log.spend(), 6),
        **score_reviews(out_records),
    }
    (rt.run_dir / "bakeoff_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return out_records, summary


def main(argv=None, *, credits_fn=openrouter_credits_left, client=None, run_dir_path=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from-run", default=None, help="pilot run dir under v2_steps_runs (reads accepted_steps.jsonl only)")
    ap.add_argument("--run", default="bakeoff-critic")
    ap.add_argument("--critic-b", default=None, help="mistral or r1")
    ap.add_argument("--prompt-review", default=None, help="override critic_review prompt version (e.g. steps_critic_review_v2)")
    ap.add_argument("--input", default=None, help="optional comma-separated accepted_steps.jsonl files (instead of --from-run)")
    ap.add_argument("--per-template", type=int, default=2)
    ap.add_argument("--max-spend", type=float, default=0.35)
    ap.add_argument("--hard-stop", type=float, default=0.38)
    ap.add_argument("--min-balance", type=float, default=0.75)
    ap.add_argument("--build-only", action="store_true", help="only build and print case stats (no LLM client)")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--mock-scenario", default="accept")
    a = ap.parse_args(argv)

    base_cfg = load_config()
    cfg = with_critic_b_choice(base_cfg, a.critic_b or base_cfg.get("critic_b_default"))
    if a.prompt_review:
        cfg["prompts"] = {**cfg["prompts"], "critic_review": a.prompt_review}
    accepted = []
    if a.input:
        for p in a.input.split(","):
            accepted.extend(read_jsonl(p.strip()))
    elif a.from_run:
        base_runs = run_dir(cfg, a.from_run, create=False)
        accepted = read_jsonl(base_runs / "accepted_steps.jsonl")
    else:
        raise SystemExit("pass --from-run or --input")
    if not accepted:
        raise SystemExit(f"no accepted steps found (from_run={a.from_run}, input={a.input})")
    # Dedupe by template_id keeping first-listed file's version (caller orders by preference).
    seen_tids: set[str] = set()
    deduped = []
    for r in accepted:
        if r["template_id"] not in seen_tids:
            seen_tids.add(r["template_id"])
            deduped.append(r)
    accepted = deduped

    cases = build_planted_cases(accepted, per_template=a.per_template)
    n_clean = sum(1 for c in cases if c["kind"] == "clean")
    n_flawed = len(cases) - n_clean
    print(f"planted cases: {len(cases)} total ({n_clean} clean, {n_flawed} flawed); critic_b={cfg['models']['critic_b']['id']}")
    if a.build_only:
        return 0

    if not a.mock and client is None:
        credits = credits_fn()
        if credits is None or credits - a.min_balance <= 0:
            print("STOPPED before any paid call: OpenRouter balance too low or unavailable")
            return 2
        if a.hard_stop > 0.40:
            raise SystemExit("--hard-stop must stay <= 0.40 for the planted-flaw bake-off")

    from v2_steps_graph.mock import MockScript

    rd = Path(run_dir_path) if run_dir_path else None
    script = MockScript(default=a.mock_scenario) if a.mock else None
    rt = build_runtime(cfg, a.run, mock_script=script, client=client, hard_stop=a.hard_stop, run_dir_path=rd)
    (rt.run_dir / "planted_cases.jsonl").write_text(
        "".join(json.dumps(c, ensure_ascii=False) + "\n" for c in cases), encoding="utf-8"
    )
    _, summary = run_reviews(rt, cases, max_spend=a.max_spend, mock=a.mock)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["reviews_completed"] == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
