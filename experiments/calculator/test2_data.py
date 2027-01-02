# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pyyaml>=6"]
# ///
"""Data for test 2: ten dataset2 question types with <calc>...</calc> in the solution.

    uv run test2_data.py        # writes out/test2_train.jsonl and out/test2_fresh.jsonl, shows samples

Questions, given lines and answers come from dataset2's own templates and solvers. Only the steps are
new: words choose the formula, the calculator writes every number that has to be computed.

In a step, {x} is shown as in the question, and [[name|expression]] becomes
<calc>expression with plain numbers</calc> = result. Later steps can use {name}.
"""
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "datasets/dataset2"))

import generate as d2                                       # noqa: E402
from calculator import calculate, show                      # noqa: E402
from solvers import CONSTANTS                               # noqa: E402

TRAIN, FRESH = 40, 6        # examples per question type; fresh ones are only for testing
SEED = 20261227

RATE = "Айлық мөлшерлеме: i = жылдық мөлшерлеме / 100 / 12 = [[i|{rate}/100/12]]."
PAYMENT = "Айлық төлем: A = P × i / (1 − (1 + i)^(−n)) = [[A|{P}*{i}/(1-(1+{i})^-{n})]] теңге."
STEPS = {
    "annuity_overpayment": [
        RATE, PAYMENT,
        "Барлық төлемдердің жиыны: A × n = [[total|{A}*{n}]] теңге.",
        "Пайыз түріндегі артық төлем: төлемдер жиыны − P = [[end|{total}-{P}]] теңге.",
    ],
    "loan_outstanding_after_k": [
        RATE, PAYMENT,
        "{k} айдағы өсу коэффициенті: (1 + i)^k = [[g|(1+{i})^{k}]].",
        "Төлемдерсіз {k} айда пайызбен өскен бастапқы борыш: P × (1 + i)^k = [[grown|{P}*{g}]] теңге.",
        "Жасалған төлемдердің {k}-айдың соңындағы жинақталған құны: A × ((1 + i)^k − 1) / i = "
        "[[paid|{A}*({g}-1)/{i}]] теңге.",
        "Негізгі борыштың қалдығы: өскен борыш − төлемдердің жинақталған құны = [[end|{grown}-{paid}]] теңге.",
    ],
    "differentiated_payment_month_k": [
        "Ай сайын өтелетін негізгі борыш бөлігі: P / n = [[princ|{P}/{n}]] теңге.",
        "{k}-айға дейін жасалған төлемдер саны: k − 1 = [[km|{k}-1]].",
        "{k}-айдың басындағы борыш қалдығы: P − (k − 1) × ай сайынғы бөлік = [[bal|{P}-{km}*{princ}]] теңге.",
        "{k}-айдың пайызы: борыш қалдығы × жылдық мөлшерлеме / 100 / 12 = [[int|{bal}*{rate}/100/12]] теңге.",
        "{k}-айдағы төлем: негізгі борыш бөлігі + пайыз = [[end|{princ}+{int}]] теңге.",
    ],
    "monthly_saving_for_goal": [
        RATE,
        "Жарналар саны: n = {years} × 12 = [[n|{years}*12]].",
        "Аннуитеттің болашақ құнының коэффициенті: ((1 + i)^n − 1) / i = [[f|((1+{i})^{n}-1)/{i}]].",
        "Айлық жарна: мақсатты сома / коэффициент = [[end|{goal}/{f}]] теңге.",
    ],
    "vat_payable_period": [
        "Екі сома да ҚҚС-сыз берілген, сондықтан ҚҚС = сома × {vat_rate} / 100.",
        "Есептелген ҚҚС (сату бойынша): [[out|{sales}*{vat_rate}/100]] теңге.",
        "Есепке жатқызылатын ҚҚС (сатып алу бойынша): [[inp|{purch}*{vat_rate}/100]] теңге.",
        "Бюджетке төленетін ҚҚС: есептелген ҚҚС − есепке жатқызылатын ҚҚС = [[end|{out}-{inp}]] теңге.",
    ],
    "iit_progressive_annual": [
        "Шекті сома: {iit_threshold_mrp} АЕК = [[thr|{iit_threshold_mrp}*{mrp}]] теңге.",
        "Шекке дейінгі бөліктің салығы: шекті сома × {iit_rate} / 100 = [[lo|{thr}*{iit_rate}/100]] теңге.",
        "Шектен асатын бөлік: кіріс − шекті сома = [[above|{inc}-{thr}]] теңге.",
        "Шектен асатын бөліктің салығы: асатын бөлік × {iit_high_rate} / 100 = "
        "[[hi|{above}*{iit_high_rate}/100]] теңге.",
        "Жылдық ЖТС: екі салықтың қосындысы = [[end|{lo}+{hi}]] теңге.",
    ],
    "npv_from_revenue_costs": [
        "Жылдық амортизация: инвестиция / 4 = [[dep|{inv}/4]] млн теңге.",
        "Салық салынғанға дейінгі пайда: түсім − операциялық шығыстар − амортизация = "
        "[[ebt|{rev}-{opex}-{dep}]] млн теңге.",
        "Корпоративтік табыс салығы: пайда × {cit_rate} / 100 = [[tax|{ebt}*{cit_rate}/100]] млн теңге.",
        "Жылдық таза ақша ағыны: пайда − салық + амортизация = [[cf|{ebt}-{tax}+{dep}]] млн теңге.",
        "Төрт жылдың дисконттау коэффициенттерінің қосындысы: (1 − (1 + r)^(−4)) / r = "
        "[[af|(1-(1+{rate}/100)^-4)/({rate}/100)]].",
        "Ақша ағындарының келтірілген құны: жылдық ағын × коэффициенттер қосындысы = [[pv|{cf}*{af}]] млн теңге.",
        "NPV = келтірілген құн − инвестиция = [[end|{pv}-{inv}]] млн теңге.",
    ],
    "sum_of_years_dep": [
        "Жылдар сандарының қосындысы: 1 + 2 + … + {life} = [[syd|{life}*({life}+1)/2]].",
        "{k}-жылды қоса алғанда қалған жылдар саны: {life} − {k} + 1 = [[left|{life}-{k}+1]].",
        "Амортизацияланатын сома: бастапқы құн − тарату құны = [[base|{cost}-{res}]] теңге.",
        "{k}-жылдың амортизациясы: амортизацияланатын сома × қалған жылдар саны / жылдар сандарының қосындысы = "
        "[[end|{base}*{left}/{syd}]] теңге.",
    ],
    "cash_conversion_cycle": [
        "Қорлардың айналым кезеңі: қорлар / өзіндік құн × 365 = [[dio|{inv}/{cogs}*365]] күн.",
        "Дебиторлық берешектің айналым кезеңі: дебиторлық берешек / түсім × 365 = [[dso|{ar}/{rev}*365]] күн.",
        "Кредиторлық берешектің айналым кезеңі: кредиторлық берешек / өзіндік құн × 365 = "
        "[[dpo|{ap}/{cogs}*365]] күн.",
        "Ақша айналымының циклі: қорлар + дебиторлық берешек − кредиторлық берешек кезеңдері = "
        "[[end|{dio}+{dso}-{dpo}]] күн.",
    ],
    "asset_disposal_result": [
        "Жылдық амортизация: (бастапқы құн − тарату құны) / мерзім = [[ann|({cost}-{res})/{life}]] теңге.",
        "{n} жылдағы жинақталған амортизация: жылдық амортизация × {n} = [[acc|{ann}*{n}]] теңге.",
        "Сату күнгі баланстық құн: бастапқы құн − жинақталған амортизация = [[bv|{cost}-{acc}]] теңге.",
        "GAIN_OR_LOSS",
        "Қаржылық нәтиже: сату бағасы − баланстық құн = [[end|{sale}-{bv}]] теңге.",
    ],
}
GAIN = "Сату бағасы баланстық құннан жоғары, сондықтан нәтиже – пайда (оң сан)."
LOSS = "Сату бағасы баланстық құннан төмен, сондықтан нәтиже – залал (теріс сан)."


def solution(tpl, wording, values, answer):
    """The worked solution: dataset2's given lines and answer, with the steps above."""
    plain = {k: show(v) for k, v in {**CONSTANTS, **values}.items() if isinstance(v, (int, float))}

    def fill(text):
        return re.sub(r"\{(\w+)\}", lambda m: plain[m[1]], text)

    def calculated(m):
        expression = fill(m[2])
        plain[m[1]] = show(calculate(expression))
        return f"<calc>{expression}</calc> = {plain[m[1]]}"

    lines = []
    for n, step in enumerate(STEPS[tpl["id"]], 1):
        if step == "GAIN_OR_LOSS":
            step = GAIN if values["sale"] > float(plain["bv"]) else LOSS
        parts = re.split(r"(\[\[.*?\]\])", step)
        text = "".join(re.sub(r"\[\[(\w+)\|(.*?)\]\]", calculated, p) if p.startswith("[[") else
                       d2.render(p, tpl, values) if p else "" for p in parts)
        lines.append(f"{n}-қадам. {text}")
    # The last result, as shown, has to round to the answer of the dataset2 solver
    assert d2.rounded_float(float(plain["end"]), tpl["round"]) == answer, (tpl["id"], values, plain["end"], answer)
    raw, steps = d2.solve(tpl, values)
    old = d2.build_solution(tpl, wording, values, steps, answer, raw)
    before, rest = old.split("**Шешуі:**\n")
    return before + "**Шешуі:**\n" + "\n".join(lines) + "\n\n**Жауабы:**" + rest.split("**Жауабы:**")[1]


def build():
    templates = {t["id"]: t for t in d2.load_templates()}
    dev = [json.loads(x) for x in (REPO / "datasets/dataset2/out/dev.jsonl").read_text("utf-8").split("\n") if x]
    train, fresh = [], []
    for name in STEPS:
        tpl = templates[name]
        rng = random.Random(f"{SEED}:{name}")
        hidden = {n for n, s in (tpl.get("vars") or {}).items() if s.get("hidden")}
        # Never repeat the numbers of a dev question
        seen = {tuple(sorted((k, v) for k, v in q["params"].items() if k not in hidden))
                for q in dev if q["template_id"] == name}
        for f in range(TRAIN + FRESH):
            values = d2.sample_valid(tpl, rng, seen)
            row = d2.make_example(tpl, f % len(tpl["wordings"]), values)
            keep = {k: row[k] for k in ("template_id", "wording", "difficulty", "question", "answer", "tolerance")}
            keep["solution"] = solution(tpl, row["wording"], values, row["answer"])
            (train if f < TRAIN else fresh).append(
                {"id": f"T2-{'train' if f < TRAIN else 'fresh'}-{name}-{f:02d}", **keep})
    questions = [r["question"] for r in train + fresh] + [q["question"] for q in dev]
    assert len(set(questions)) == len(questions), "a question appears twice"
    random.Random(SEED).shuffle(train)
    random.Random(SEED).shuffle(fresh)
    return train, fresh


if __name__ == "__main__":
    train, fresh = build()
    (HERE / "out").mkdir(exist_ok=True)
    for name, rows in (("train", train), ("fresh", fresh)):
        text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        (HERE / f"out/test2_{name}.jsonl").write_text(text, encoding="utf-8")
    print(len(train), "training examples,", len(fresh), "fresh test questions")
    shown = set()
    for r in train:
        if r["template_id"] not in shown:
            shown.add(r["template_id"])
            print(f"\n===== {r['id']}\n{r['question']}\n\n{r['solution']}")
