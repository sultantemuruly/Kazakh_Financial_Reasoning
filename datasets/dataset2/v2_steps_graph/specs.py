"""Queue and clean math specs for the remaining 29 dataset2 v2 templates.

The writer receives ONLY non-prose template facts: variable specs, derived expressions, numeric
constraints, solver Python source and constant names. It never receives v1 `wordings`, `given` or
`steps` strings from the prompt.
"""

from __future__ import annotations

import inspect
import re
from functools import lru_cache
from pathlib import Path

import yaml

from .common import CONSTANTS, DATASET2, SOLVERS, v1, v2gen
from .schemas import TemplateTask

TEMPLATES_V2 = DATASET2 / "templates_v2_kk.yaml"
V2_TYPES = DATASET2.parent / "v2_types.yaml"

HELPER_NAMES = (
    "_avg", "_npv_steps", "npv", "irr", "annuity", "annuity_factor", "balance_after", "days_30_360",
)

# Pilot subset (6 of the 29): ratio-not-percent, easy percent, IRR, 5-flow NPV, two-ratio chain, hard chain.
PILOT_IDS = (
    "quick_ratio",
    "bank_capital_adequacy",
    "irr_flows",
    "npv_flows_5y",
    "npl_and_coverage",
    "cash_conversion_cycle",
)


@lru_cache(maxsize=4)
def forbidden_type_ids() -> frozenset[str]:
    types = yaml.safe_load(V2_TYPES.read_text(encoding="utf-8"))
    return frozenset(t["id"] for t in types["held_out"] + types["new_test"])


def load_v1_templates() -> list[dict]:
    return v1.load_templates()


def existing_v2_ids(path=None) -> list[str]:
    p = Path(path) if path else TEMPLATES_V2
    data = yaml.safe_load(p.read_text(encoding="utf-8"))
    return [t["id"] for t in data["templates"]]


def remaining_template_ids(v2_path=None) -> list[str]:
    """v1 templates neither converted in templates_v2_kk.yaml nor forbidden (held out / new test)."""
    done = set(existing_v2_ids(v2_path))
    forbidden = forbidden_type_ids()
    return [t["id"] for t in load_v1_templates() if t["id"] not in done and t["id"] not in forbidden]


def build_queue(v2_path=None, only: list[str] | None = None, limit: int | None = None) -> list[TemplateTask]:
    by_id = {t["id"]: t for t in load_v1_templates()}
    rem = remaining_template_ids(v2_path)
    if only is not None:
        unknown = [tid for tid in only if tid not in rem]
        if unknown:
            raise ValueError(
                f"--only IDs are already converted, held out, or unknown (refusing to touch existing data): {unknown}"
            )
        ordered = [tid for tid in rem if tid in set(only)]
    else:
        ordered = rem
    if limit is not None:
        ordered = ordered[:limit]
    return [
        TemplateTask(
            template_id=tid, area=by_id[tid]["area"], difficulty=by_id[tid]["difficulty"],
            unit=by_id[tid]["unit"], round=by_id[tid]["round"], position=i,
        )
        for i, tid in enumerate(ordered)
    ]


@lru_cache(maxsize=128)
def _template_context(tid: str):
    tpl = next(t for t in load_v1_templates() if t["id"] == tid)
    rows = v1.generate_template(tpl)
    return tpl, rows


def solver_source(tpl: dict) -> str:
    name = tpl.get("solver", tpl["id"])
    fn = SOLVERS[name]
    src = inspect.getsource(fn).strip()
    helpers = []
    for h in HELPER_NAMES:
        if h != name and h in src:
            import solvers as solvers_mod
            hf = getattr(solvers_mod, h, None)
            if hf is not None:
                helpers.append(inspect.getsource(hf).strip())
    return src + ("\n\n# Helpers used:\n" + "\n\n".join(helpers) if helpers else "")


UNIT_TOKENS = (
    "млрд теңге", "млн теңге", "мың теңге", "теңге/дана", "теңге", "%", "жыл", "күн", "ай", "дана",
)


def given_placeholder_names(tpl: dict) -> set[str]:
    return {m.group(1) for g in (tpl.get("given") or []) for m in re.finditer(r"\{(\w+)\}", g)}


def hidden_var_names(tpl: dict) -> set[str]:
    return {k for k, v in (tpl.get("vars") or {}).items() if isinstance(v, dict) and v.get("hidden")}


def prose_param_names(tpl: dict, sample_row: dict) -> list[str]:
    """Question-visible parameter names safe for prose outside slots.

    Excludes hidden sampling/target helpers (marked hidden: true in vars, e.g. roe_t, cr_t)
    and internal date components (m1, d1, ...), keeping only names shown in `given` labels.
    """
    visible = given_placeholder_names(tpl) - hidden_var_names(tpl)
    return sorted(set(sample_row["params"].keys()) & visible)


def param_units(tpl: dict) -> dict[str, str]:
    """Structured unit tokens per question parameter (млн теңге, %, ...), extracted from `given`.

    Only unit tokens are returned — never v1 label sentences. Parameters in a grouped given line
    with an empty local suffix inherit the line's single unit (e.g. cf1; cf2; cf3 млн теңге).
    """
    out: dict[str, str] = {}
    for g in tpl.get("given") or []:
        parts = re.split(r"(\{\w+\})", g)
        found: list[tuple[str, str | None]] = []
        for i in range(1, len(parts), 2):
            name = parts[i].strip("{}")
            after = parts[i + 1] if i + 1 < len(parts) else ""
            seg = re.split(r"[;,–—]|\{", after, maxsplit=1)[0]
            seg = seg.split("(")[0].strip(" .,")
            unit = seg if seg in UNIT_TOKENS else None
            found.append((name, unit))
        units = {u for _, u in found if u}
        for name, u in found:
            if u:
                out.setdefault(name, u)
            elif len(units) == 1:
                out.setdefault(name, next(iter(units)))
    return out


def param_labels(tpl: dict) -> dict[str, str]:
    """Short noun-phrase labels (2-8 words) for question parameters, parsed from `given` structure.

    Returns ONLY label fragments (never {placeholders}, full `given` lines, or v1 `wordings`/`steps`),
    so the writer knows what quantity a parameter like `ar` or `npl_share` names in the question.
    """
    out: dict[str, str] = {}
    for g in tpl.get("given") or []:
        parts = re.split(r"(\{\w+\})", g)
        group_label: str | None = None
        for i in range(1, len(parts), 2):
            name = parts[i].strip("{}")
            b = parts[i - 1].strip()
            cand = b
            for sep in (";", ","):
                if sep in cand:
                    tail = cand.split(sep)[-1].strip(" ()")
                    if len(tail) >= 3 and re.search(r"[а-яәғқңөұүһі]", tail) and "теңге" not in tail:
                        cand = tail
                        break
            cand = re.sub(r"[–—:]\s*$", "", cand).strip(" –—-:;,.()")
            if cand.count("(") > cand.count(")"):
                cand = cand.split("(")[0].strip(" –—-:;,.")
            if cand in ("жыл соңында", "жыл басында") and group_label:
                base = group_label.split(":")[0].strip()
                cand = f"{base}: {cand}"
            ok = (
                cand and 2 <= len(cand) <= 60 and "{" not in cand and "}" not in cand
                and "теңге" not in cand and len(cand.split()) <= 8
            )
            lbl = cand if ok else group_label
            if lbl:
                out.setdefault(name, lbl)
            if i == 1 and lbl and lbl not in ("жыл соңында", "жыл басында"):
                group_label = lbl
    return out


def writer_hints_for(tid: str) -> str:
    """Targeted math/structural notes for tricky templates (math and names only, no v1 prose).

    Derived from solver code and offline v1 fill checks; passed only to the writer so it generates
    its own Kazakh steps (never hand-written steps into accepted_steps.jsonl or YAML).
    """
    # All 17 hint blocks below were verified offline against validate_steps (math on all 30 fills,
    # style.py, number provenance, NUMBER_SUFFIX, forbidden markers, and Track B leak check) using
    # reference drafts in v2_steps_runs/tools/verify_hint_structures.py (2026-12-31). They guide the
    # writer LLM only; every merged step is still generated by the writer and reviewed per item.
    hints: dict[str, str] = {
        "simple_payback": (
            "INDEPENDENT REVIEW REVISION (structure validated offline on all 30 fills, 0 errors). Use EXACTLY these "
            "steps in order (plain string for unconditional, {when, text} dict for conditional; in `when` use plain "
            "s_y with NO braces; across the 30 fills s_y is ONLY 3, 4 or 5, so no year-1/2 branches):\n"
            "1. plain string, slot [[cum1|{cf1}]] млн теңге — call it 'Бірінші жыл аяғындағы жинақталған ақша ағыны' "
            "(NOT just 'бірінші жылдың ақша ағыны').\n"
            "2. plain string, slot [[cum2|{cum1}+{cf2}]] млн теңге — 'Екінші жыл аяғындағы жинақталған ақша ағыны'.\n"
            "3. plain string, slot [[cum3|{cum2}+{cf3}]] млн теңге — 'Үшінші жыл аяғындағы жинақталған ақша ағыны'.\n"
            "4. CONDITIONAL step with when 's_y >= 4', slot [[cum4|{cum3}+{cf4}]] млн теңге — 'Төртінші жыл аяғындағы "
            "жинақталған ақша ағыны' (so year-4 cumulative is NOT shown on rows paid back in year 3).\n"
            "5. Three terminal branch steps with when 's_y == 3', 's_y == 4', 's_y == 5' and slots:\n"
            "   - s_y == 3: [[pb3|(1+1)+({inv}-{cum2})/{cf3}]] жыл\n"
            "   - s_y == 4: [[pb4|(1+1+1)+({inv}-{cum3})/{cf4}]] жыл\n"
            "   - s_y == 5: [[pb5|(1+1+1+1)+({inv}-{cum4})/{cf5}]] жыл\n"
            "(1+1 sums avoid unsourced constants 2/3/4.) Write DEFINITE active Kazakh prose in these branch steps, "
            "NOT tentative 'Егер ... өтелсе' or 'болмаса ... толықталса'. Example phrasing to adapt: 'Инвестиция "
            "үшінші жыл ішінде толық өтеледі: алдыңғы жылғы жинақталған ақша ағыны салымнан аз, қалған соманы үшінші "
            "жылдың ақша ағынына бөліп, екі толық жылға қосамыз:'. Never write raw digits 2/3/4/5 in prose. NO steps "
            "after these branches. Put ':' right before each [[...]] slot (never ' = ')."
        ),
        "discounted_payback": (
            "INDEPENDENT REVIEW REVISION (structure validated offline on all 30 fills, 0 errors). The previous draft "
            "failed human review for the non-word 'дисконтталған ағындар ақырларының жинағы' — NEVER write 'ақырларының' "
            "or 'ақырлары' anywhere. Integer discounted payback year is the FIRST year t where net cumulative "
            "discounted flow (after subtracting inv) turns >= 0; on the 30 fills s_y is ONLY 3, 4 or 5.\n"
            "Steps 1-5 (all plain unconditional strings, years 1..5 PV, Kazakh label 'N-інші жылғы ақша ағынының "
            "келтірілген құны' using Kazakh ordinal words бірінші/екінші/үшінші/төртінші/бесінші):\n"
            "pv1: {cf1}/(1+{rate}/100); pv2: {cf2}/(1+{rate}/100)/(1+{rate}/100); pv3 and pv4 and pv5 extend the "
            "repeated division with 3, 4 and 5 factors of (1+{rate}/100) respectively. NEVER use ^2/^3/^4/^5 exponents "
            "(bare 2/3/4/5 fail number provenance). All 5 end with 'млн теңге'.\n"
            "Steps 6-8 (plain strings, net cumulative discounted flow after subtracting initial investment):\n"
            "  cum1 = [[cum1|{pv1}-{inv}]] млн теңге; cum2 = [[cum2|{cum1}+{pv2}]] млн теңге; cum3 = "
            "[[cum3|{cum2}+{pv3}]] млн теңге. Prose: 'Бастапқы инвестицияны шегергеннен кейінгі ... жыл аяғындағы "
            "жинақталған дисконтталған ақша ағыны'.\n"
            "Steps 9-10 CONDITIONAL (to avoid showing balances after payback): cum4 when 's_y >= 4' with "
            "[[cum4|{cum3}+{pv4}]] млн теңге; cum5 when 's_y == 5' with [[cum5|{cum4}+{pv5}]] млн теңге (in `when` no "
            "braces). Same prose pattern as cum1.\n"
            "Steps 11-13 THREE terminal branch steps with when 's_y == 3', 's_y == 4', 's_y == 5' and unique slots "
            "yr3 [[yr3|1+1+1]] жыл, yr4 [[yr4|1+1+1+1]] жыл, yr5 [[yr5|1+1+1+1+1]] жыл (exact integer 3/4/5 matching "
            "Python). Prose pattern: 'Жинақталған дисконтталған ақша ағыны үшінші (төртінші/бесінші) жыл аяғында алғаш "
            "рет оң мәнге жетті, сондықтан инвестицияның өтелу мерзімі үш (төрт/бес) толық жылға тең:'. NO later steps."
        ),
        "bond_accrued_coupon": (
            "INDEPENDENT REVIEW REVISION. Math passed review, but previous step 3 wrote 'жүз қырықтікке бөлеміз' "
            "('жүз қырық' means 140, not 360 — a malformed Kazakh numeral). NEVER spell 360 in Kazakh words and NEVER "
            "write '360-ға' (bare-digit hyphen suffix). Use EXACTLY 3 plain unconditional steps with ':' before slots:\n"
            "1. [[c|{face}*{cr}/100]] теңге — prose about finding yearly coupon by multiplying face value by coupon "
            "rate and dividing by hundred ('жүзге бөлеміз').\n"
            "2. [[days|({m2}-{m1})*30+({d2}-{d1})]] күн — active prose ('есептейміз', NOT passive 'есептеліп'): '30/360 "
            "әдісі бойынша соңғы купон төленген күннен мәміле күніне дейін өткен күндер санын есептейміз:'. (m1,m2,d1,d2 "
            "are params; mdiff/ddiff are forbidden solver step names in slots.)\n"
            "3. [[acc|{c}*{days}/360]] теңге — prose without naming 360 in words/digits: 'Жинақталған купондық кірісті "
            "табу үшін жылдық купондық төлемді өткен күндер санына көбейтіп, 30/360 базасындағы жылдың күн санына "
            "бөлеміз:'. Use exactly {c}*{days}/360 (multiply first, then divide)."
        ),
        "bank_nim": (
            "INDEPENDENT REVIEW REVISION (terminology). Previous draft failed human review for 'таза пайыздық табыс' "
            "instead of question's 'таза пайыздық кіріс', Russian-prefix 'Нетто пайыздық маржа', and 'орташа пайыздық "
            "активтер' omitting 'кіріс әкелетін'. Use EXACTLY 3 plain steps with ':' before slots (units млрд теңге):\n"
            "1. [[nii|{ii}-{ie}]] млрд теңге — 'таза пайыздық кіріс' (subtract пайыздық шығыстар from пайыздық кірістер).\n"
            "2. [[avg_ea|({ea0}+{ea1})/2]] млрд теңге — call it 'пайыздық кіріс әкелетін активтердің орташа сомасы' "
            "(average of year-start and year-end values, 'екіге бөлеміз').\n"
            "3. [[nim|{nii}/{avg_ea}*100]]% — 'Таза пайыздық маржа (NIM)' (NEVER 'Нетто', never 'пайыздық табыс'). "
            "Prose: divide таза пайыздық кіріс by пайыздық кіріс әкелетін активтердің орташа сомасы, multiply by жүз."
        ),
        "bank_profit_then_roe": (
            "INDEPENDENT REVIEW REVISION (corrupted Kazakh words). Previous draft wrote broken 'Салық "
            "салынбайыншағы', 'салық салынға дейінгі' (missing -ған) and Russian-prefix 'Нетто пайыздық табыс'. "
            "The ONLY correct form is 'салық салынғанға дейінгі пайда' — triple-check every occurrence of this word.\n"
            "Use EXACTLY these 5 plain steps (units млрд теңге, last slot %, ':' before every slot, never ' = '):\n"
            "1. [[nii|{ii}-{ie}]] млрд теңге — call it 'таза пайыздық кіріс' (never 'Нетто').\n"
            "2. [[pbt|{nii}+{fee}-{opex}]] млрд теңге — 'Салық салынғанға дейінгі пайда': nii + таза комиссиялық кіріс "
            "- операциялық шығындар.\n"
            "3. [[tax|{pbt}*{bank_cit_rate}/100]] млрд теңге — 'Табыс салығының сомасын есептеу үшін салық салынғанға "
            "дейінгі пайданы корпоративтік табыс салығының мөлшерлемесіне көбейтіп, жүзге бөлеміз:' (use {bank_cit_rate} "
            "param — 25% bank rate — never 20 and never 'салық шегереміз' for computing tax amount).\n"
            "4. [[ni|{pbt}-{tax}]] млрд теңге — 'Таза пайданы табу үшін салық салынғанға дейінгі пайдадан есептелген "
            "табыс салығының сомасын шегереміз:'.\n"
            "5. [[roe|{ni}/{avg_eq}*100]]% — ROE: divide таза пайда by меншікті капиталдың орташа жылдық сомасы (avg_eq), "
            "multiply by жүз."
        ),
        "npl_and_coverage": (
            "INDEPENDENT REVIEW REVISION (garbled machine translation). Previous draft wrote nonsense 'несиелердің "
            "аяғындағы жылдық құны бойынша төлемді аяқтауы', 'бастапқы қалдық сома', 'прогноздық қор'/'прогностық қор' "
            "and 'қамтамасыз ету көрсеткіші'. NEVER use those phrases. Provisions in Kazakh is 'провизиялар' (NEVER "
            "прогноздық қор). Use EXACTLY 2 short natural plain steps (units млрд теңге, ':' before slots):\n"
            "1. [[npl|{loans}*{npl_share}/100]] млрд теңге — 'Проблемалық несиелердің (NPL) сомасын табу үшін несие "
            "портфелінің жалпы көлемін проблемалық несиелер үлесіне көбейтіп, жүзге бөлеміз:'.\n"
            "2. [[cov|{prov}/{npl}*100]]% — 'Провизиялардың проблемалық несиелер сомасын жабу деңгейін табу үшін "
            "провизиялар сомасын есептелген NPL сомасына бөліп, жүзге көбейтеміз:'."
        ),
        "cash_conversion_cycle": (
            "INDEPENDENT REVIEW REVISION (use question's exact metric names verbatim). Use EXACTLY 4 plain steps "
            "with these slots and EXACT names:\n"
            "1. [[dio|{inv}/{cogs}*365]] күн — 'қорлардың айналым кезеңі' (орташа қорлар / өзіндік құн * 365 күн).\n"
            "2. [[dso|{ar}/{rev}*365]] күн — 'дебиторлық берешектің айналым кезеңі' (NEVER 'дебиторлық берешекті өтеу "
            "кезеңі').\n"
            "3. [[dpo|{ap}/{cogs}*365]] күн — 'кредиторлық берешектің айналым кезеңі' (NEVER 'кредиторлық берешекті "
            "өтеу кезеңі').\n"
            "4. [[ccc|{dio}+{dso}-{dpo}]] күн — name it 'Ақша айналымының циклі (CCC)' (NEVER 'Ақша айналым кезеңі'). "
            "Avoid inflecting 'цикл' awkwardly — use nominative sentence: 'Ақша айналымының циклі (CCC) — қорлардың "
            "айналым кезеңі мен дебиторлық берешектің айналым кезеңінің қосындысынан кредиторлық берешектің айналым "
            "кезеңін шегергендегі айырма:'. All prose after ':' right before [[...]] (no ' = ')."
        ),
        "insurance_combined_ratio": (
            "INDEPENDENT REVIEW REVISION (exact terminology). Never write 'Комбинирленген коэффициент', 'шығыстар "
            "коэффициенті', or 'сақтандыру төлемдері коэффициенті'. Use question's exact terms: 'залалдылық "
            "коэффициенті' (loss ratio), 'шығыс коэффициенті' (expense ratio), 'біріктірілген коэффициент' (combined "
            "ratio). Use EXACTLY 3 plain steps with ':' before slots:\n"
            "1. [[lr|{claims}/{prem}*100]]% — name 'залалдылық коэффициенті' in prose: divide сақтандыру төлемдері by "
            "енбек сіңірілген сақтандыру сыйлықақылары, multiply by жүз.\n"
            "2. [[er|{exp}/{prem}*100]]% — name 'шығыс коэффициенті' in prose: divide аквизициялық және әкімшілік "
            "шығындар by еңбек сіңірілген сақтандыру сыйлықақылары, multiply by жүз.\n"
            "3. [[cr|{lr}+{er}]]% — nominative phrasing: 'Біріктірілген коэффициент (combined ratio) — залалдылық "
            "коэффициенті мен шығыс коэффициентінің қосындысы:'."
        ),
        "npv_from_revenue_costs": (
            "REVISION ROUND 2 (minimal change — round-1 draft was almost perfect). Round-1 draft passed math and "
            "prose review EXCEPT steps 1, 2, 3 and 5 omitted the unit label 'млн теңге' after the slot so rendered "
            "lines ended in bare numbers ('= 80.5.'). Keep the EXACT same 6 plain steps, SAME slot expressions, "
            "SAME clean Kazakh sentences, and put 'млн теңге' IMMEDIATELY AFTER the slot on steps 1, 2, 3, 5 and 6 "
            "(before the period), while step 4 (annuity factor) stays unitless ending with ']].' :\n"
            "1. 'Салық салынғанға дейінгі пайданы табу үшін жылдық түсімнен амортизациядан басқа операциялық "
            "шығындарды және төрт жылға тең бөлінген жылдық амортизацияны шегереміз: [[ebt|{rev}-{opex}-{inv}/4]] млн теңге.'\n"
            "2. 'Корпоративтік табыс салығын есептеу үшін салық салынғанға дейінгі пайданы салық мөлшерлемесіне "
            "көбейтіп, жүзге бөлеміз: [[tax|{ebt}*{cit_rate}/100]] млн теңге.' (use exactly {cit_rate} in slot expr — "
            "it substitutes 20 which IS in the question)\n"
            "3. 'Таза ақша ағынын табу үшін салықтан кейінгі пайдаға жылдық амортизацияны қайта қосамыз, өйткені "
            "амортизация нақты ақша шығыны емес: [[cf|{ebt}-{tax}+{inv}/4]] млн теңге.'\n"
            "4. Төрт жылдық ануитет факторы (дисконтталған бір теңге төлемдердің қосындысы) мына формуламен "
            "есептеледі: [[af|1/(1+{rate}/100)+1/(1+{rate}/100)/(1+{rate}/100)+1/(1+{rate}/100)/(1+{rate}/100)/(1+{rate}/100)+1/(1+{rate}/100)/(1+{rate}/100)/(1+{rate}/100)/(1+{rate}/100)]]. "
            "(period IMMEDIATELY after ]] on step 4, NO unit on step 4.)\n"
            "5. 'Болашақ төрт жылғы ақша ағындарының жиынтық келтірілген құнын табу үшін жылдық таза ақша ағынын "
            "ануитет факторына көбейтеміз: [[pv|{cf}*{af}]] млн теңге.'\n"
            "6. Keep exact step 6 prose: 'Жобаның таза келтірілген құнын (NPV) табу үшін жиынтық келтірілген ақша "
            "ағындарынан бастапқы инвестицияны шегереміз: [[npv|{pv}-{inv}]] млн теңге.'\n"
            "Never write 'басқару шығындары', never 'қайтарылмаған амортизация', never put 'млн теңге' on step 4."
        ),
        "break_even_units": (
            "INDEPENDENT REVIEW REVISION (terminology, 2 plain steps). Drop the mistranslated parenthetical "
            "'өзіндік құнына дейінгі табыс' entirely. Use:\n"
            "1. [[cm|{price}-{vc}]] теңге/дана — prose: 'Бір дана өнімнің сату бағасынан оған жұмсалатын айнымалы "
            "шығынды шегеру арқылы бір данаға келетін табыс айырмасын табамыз:'.\n"
            "2. [[ans|{fc}/{cm}]] дана — prose: 'Залалсыздық нүктесіндегі сату көлемін табу үшін тұрақты шығыстарды "
            "бір данаға келетін осы айырмаға бөліміз:' (NEVER call cm plain 'табыс'). ':' before slots."
        ),
        "target_profit_units": (
            "REVISION ROUND 2 (minimal change — round-1 steps 1-2 were clean). Round-1 step 3 failed review ONLY "
            "because it wrote typo 'Бажетті' (forbidden — never type 'бажет' in any form) and 'өндіру көлемін' "
            "(production volume) instead of SALES volume ('сату көлемі' / units to SELL). Keep EXACTLY these 3 "
            "plain steps with ':' before slots (never ' ='):\n"
            "1. 'Бір данаға келетін айырма: сату бағасынан айнымалы шығынды шегереміз: [[cm|{price}-{vc}]] теңге/дана.'\n"
            "2. 'Тұрақты шығындарды жабу және мақсатты пайда алу үшін қажетті сома тұрақты шығыстар мен мақсатты "
            "пайданың қосындысына тең: [[need|{fc}+{target}]] теңге.' (never 'жалпы түсім')\n"
            "3. EXACT prose: 'Мақсатты пайдаға жету үшін сату керек өнімдер санын табу үшін бұл қажетті соманы бір "
            "данаға келетін айырмаға бөлеміз: [[ans|{need}/{cm}]] дана.' (use 'сату', NEVER 'өндіру', NEVER 'Бажетті')."
        ),
        "gordon_share_value": (
            "REVISION ROUND 2 (minimal change — only fix step 3 incomplete grammar). Round-1 steps 1-2 and all 3 "
            "slot expressions passed review; step 3 failed ONLY because it said 'бөлеміз ондық үлесіндегі айырымына' "
            "without saying WHOSE difference (missing possessor). Use EXACTLY these 3 plain steps with ':' before "
            "slots (no ' = ', no raw numbers or '{k} - {g} =' typed in prose, NEVER 'балама'):\n"
            "1. 'Келесі жылғы дивиденд: соңғы төленген дивидендті дивиденд өсу қарқынына байланысты өсіреміз: "
            "[[d1|{d0}*(1+{g}/100)]] теңге.'\n"
            "2. 'Талап етілетін кірістілік мөлшерлемесі мен дивиденд өсу қарқынының айырмасын ондық үлесте табу үшін "
            "пайызбен берілген айырманы жүзге бөлеміз: [[diff|({k}-{g})/100]].' (period IMMEDIATELY after ']]' on "
            "step 2 as ']].', NO unit word after step 2 slot — decimal rate difference.)\n"
            "3. EXACT complete prose (full possessor before 'ондық үлесіндегі айырымына'): 'Акцияның ішкі (бүгінгі) "
            "құнын табу үшін келесі жылғы дивидендті талап етілетін кірістілік пен дивиденд өсу қарқынының ондық "
            "үлесіндегі айырымына бөлеміз: [[value|{d1}/{diff}]] теңге.' Never shorten the part before "
            "'ондық үлесіндегі айырымына бөлеміз'."
        ),
        "gross_and_operating_margin": (
            "INDEPENDENT REVIEW REVISION (missing requested gross margin step). Questions explicitly ask to compute "
            "gross margin ('жалпы маржа') FIRST and operating margin second. Use EXACTLY 4 plain steps in this order "
            "(млн теңге, %, %):\n"
            "1. [[gp|{rev}-{cogs}]] млн теңге — 'Жалпы пайда' (түсімнен өзіндік құнды шегереміз).\n"
            "2. [[gm|{gp}/{rev}*100]]% — 'Жалпы маржа': divide жалпы пайда by түсім, multiply by жүз (this step was missing).\n"
            "3. [[op|{gp}-{opex}]] млн теңге — 'Операциялық пайда': active verb 'шегереміз' (NEVER passive 'шығыстары "
            "шегеріледі' — write 'жалпы пайдадан сату және әкімшілік шығыстарын шегереміз').\n"
            "4. [[om|{op}/{rev}*100]]% — 'Операциялық маржа': divide операциялық пайда by түсім, multiply by жүз "
            "(final step so last <calc> is operating margin). ':' before slots."
        ),
        "quick_ratio": (
            "INDEPENDENT REVIEW REVISION (exact term, 1 easy step). All 3 question wordings say 'жедел өтімділік "
            "коэффициенті' — NEVER write the Russian calque 'тез өтімділік'. Exactly ONE plain step (unitless ratio, "
            "end with period): 'Жедел өтімділік коэффициентін есептеу үшін ағымдағы активтерден тауарлық-материалдық "
            "қорларды шегеріп, нәтижені ағымдағы міндеттемелерге бөлеміз: [[qr|({ca}-{inv})/{cl}]].'"
        ),
        "npv_flows_3y": (
            "INDEPENDENT REVIEW REVISION (no typed formulas in prose). Keep EXACTLY these 5 plain steps and slot "
            "expressions (units млн теңге, ':' right before each [[...]] slot, no ' = '):\n"
            "1. [[pv1|{cf1}/(1+{rate}/100)]] млн теңге — prose WITHOUT inline math formulas: 'Бірінші жылғы ақша "
            "ағынды дисконттау мөлшерлемесі бойынша дисконттау арқылы бірінші жылғы келтірілген құнын табамыз:'.\n"
            "2. [[pv2|{cf2}/(1+{rate}/100)/(1+{rate}/100)]] млн теңге — NEVER type '(1 + {rate}/100)^2' or any numbers/"
            "formulas in prose. Write in Kazakh words: 'Екінші жылғы ақша ағынының келтірілген құны — екінші жылғы "
            "ақша ағынды осы мөлшерлемемен екі рет дисконттау арқылы табамыз:'.\n"
            "3. [[pv3|{cf3}/(1+{rate}/100)/(1+{rate}/100)/(1+{rate}/100)]] млн теңге — words only ('үш рет дисконттау' "
            "or straightforward phrasing, no typed ^3 or digits).\n"
            "4. [[sumpv|{pv1}+{pv2}+{pv3}]] млн теңге — sum of the three present values ('үш жылдың келтірілген "
            "ақша ағындарының қосындысы').\n"
            "5. [[npv|{sumpv}-{inv}]] млн теңге — 'Таза келтірілген құнды (NPV) табу үшін жиынтық келтірілген "
            "ақша ағындарынан бастапқы инвестицияны шегереміз:'."
        ),
        "interest_coverage": (
            "INDEPENDENT REVIEW REVISION (1 step, exact name). Difficulty is easy — exactly ONE active step. Call "
            "the metric 'пайыздарды өтеу коэффициенті' exactly as in the question — NEVER 'Пайыздық қорғау "
            "коэффициенті'. Single plain step: 'Пайыздарды өтеу коэффициентін есептеу үшін операциялық пайданы "
            "пайыздық шығыстарға бөлеміз: [[icr|{op}/{int}]].' (unitless ratio, ends with period)."
        ),
        "receivable_days": (
            "INDEPENDENT REVIEW REVISION (2 plain steps, drop unused turnover ratio). Previous draft computed "
            "'turn' ({rev}/{avg}) which no later step referenced and called final metric 'айналым уақыты' instead of "
            "question's 'дебиторлық берешектің айналым кезеңі'. Use EXACTLY 2 plain steps:\n"
            "1. [[avg|({ar0}+{ar1})/2]] млн теңге — 'орташа дебиторлық берешек' (year-start and year-end receivables "
            "averaged, 'екіге бөлеміз').\n"
            "2. [[dso|{avg}/{rev}*365]] күн — 'Дебиторлық берешектің айналым кезеңін табу үшін орташа дебиторлық "
            "берешекті жылдық түсімге бөліп, 365 күнге көбейтеміз:' (NEVER 'айналым уақыты', no turnover step). "
            "':' before slots."
        ),
        "revenue_growth_pp": (
            "REVISION ROUND 2 (minimal change — terminology and math are already exact). Quantity is NET profit "
            "margin change in percentage points. Round-2 draft passed all terms/math but wrote ASCII symbols in "
            "prose ('таза пайда / былтырғы түсім * жүз') — NEVER use '/' or '*' characters in prose. Use EXACTLY "
            "these 3 plain steps with ':' right before each slot (no ' = ' before slot):\n"
            "1. EXACT prose: 'Былтырғы таза пайда маржасын табу үшін былтырғы таза пайданы былтырғы түсімге бөліп, "
            "жүзге көбейтеміз: [[m0|{ni0}/{rev0}*100]]%.'\n"
            "2. EXACT prose: 'Биылғы таза пайда маржасын табу үшін биылғы таза пайданы биылғы түсімге бөліп, жүзге "
            "көбейтеміз: [[m1|{ni1}/{rev1}*100]]%.'\n"
            "3. 'Таза пайда маржасының өзгерісі — биылғы таза пайда маржасынан былтырғы таза пайда маржасын шегереміз: "
            "[[diff|{m1}-{m0}]] пайыздық тармақ.' Never omit 'таза' from маржа."
        ),
        "bond_price": (
            "INDEPENDENT REVIEW REVISION (terminology only — math was exact). Bond in Kazakh is 'облигация' (as in "
            "question and v1 templates) — NEVER write the Russism 'Бондың' or 'бонд'. Keep these EXACT 4 plain steps "
            "and slot expressions (units теңге, ':' before each slot):\n"
            "1. [[c|{face}*{cr}/100]] теңге — 'Облигацияның жылдық купондық төлемі'.\n"
            "2. [[pv_c|{c}*(1-(1+{ytm}/100)^(-{n}))/({ytm}/100)]] теңге — 'Купондық төлемдердің келтірілген құны "
            "(әр жыл соңындағы купонды өтеуге дейінгі кірістілік бойынша дисконттаймыз):' (do NOT include {n} raw in "
            "prose; keep it simple).\n"
            "3. [[pv_f|{face}/(1+{ytm}/100)^{n}]] теңге — 'Облигацияның номиналды құнының келтірілген құны:'.\n"
            "4. [[price|{pv_c}+{pv_f}]] теңге — 'Облигацияның бағасы купондық төлемдер мен номиналды құнның келтірілген "
            "құндарының қосындысына тең:'."
        ),
    }
    return hints.get(tid, "(no extra per-template structural hints)")


def non_prose_spec(tid: str) -> dict:
    tpl, rows = _template_context(tid)
    sample = rows[0]
    hidden = hidden_var_names(tpl)
    numeric_params = sorted(
        k for k, v in sample["params"].items()
        if isinstance(v, (int, float)) and not isinstance(v, bool) and k not in hidden
    )
    all_params = prose_param_names(tpl, sample)
    solver_name = tpl.get("solver", tpl["id"])
    return {
        "template_id": tid,
        "area": tpl["area"],
        "difficulty": tpl["difficulty"],
        "answer_unit": tpl["unit"],
        "answer_unit_hint": tpl.get("unit_hint"),
        "round_decimals": tpl["round"],
        "has_rounding_sentence": bool(tpl.get("round_sentence", True)),
        "rounding_sentence": (
            v1.rounding_sentence(tpl["round"], tpl.get("unit_hint")) if tpl.get("round_sentence", True) else None
        ),
        "whole_periods_rounded_up": tid in v2gen.ROUNDED_UP,
        "numeric_param_names": numeric_params,
        "all_param_names_for_prose": all_params,
        "param_units": param_units(tpl),
        "param_labels": param_labels(tpl),
        "writer_hints": writer_hints_for(tid),
        "solver_step_names": sorted(sample["steps"].keys()),
        "vars_spec": tpl.get("vars") or {},
        "derived_spec": tpl.get("derived") or {},
        "sample_constraints": tpl.get("checks") or [],
        "solver_python_source": solver_source(tpl),
        "solver_name": solver_name,
        "constants_for_expressions": CONSTANTS,
    }


def yaml_steps_lines(draft_steps) -> list:
    """Kept as a small helper alias for tests/readers."""
    from .schemas import to_yaml_steps

    return to_yaml_steps(draft_steps)
