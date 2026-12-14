"""Independent recomputation of Track B answers from the stem text alone.

Uses the template wording only as a parsing scaffold (to find where each number sits in the
stem). Never reads `params` for computing, never imports solvers.py. Formulas written fresh.
Written for the Track B audit (docs/archive/audits/track_b_audit.md).

Usage, from benchmark/:
    uv run python track_b/verify.py                  # all items
    uv run python track_b/verify.py --kept           # only items with selection == "keep"
    uv run python track_b/verify.py --out rows.json  # also dump per-item rows
Exits 1 if any item fails to parse or its recomputed answer differs from answer_numeric.
"""
import argparse, json, re, sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import yaml

ap = argparse.ArgumentParser()
ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
ap.add_argument("--kept", action="store_true", help="check only items with selection == keep")
ap.add_argument("--out", help="write per-item rows as JSON here")
args = ap.parse_args()
ROOT = args.root
items = [json.loads(l) for l in open(f"{ROOT}/track_b/items.jsonl", encoding="utf-8")]
if args.kept:
    items = [it for it in items if it.get("selection") == "keep"]
tpl = {t["id"]: t for t in yaml.safe_load(open(f"{ROOT}/track_b/templates_kk.yaml", encoding="utf-8"))["templates"]}
real = {r["id"]: r for r in yaml.safe_load(open(f"{ROOT}/track_b/real_data.yaml", encoding="utf-8"))["items"]}

NUM = r"(-?\d{1,3}(?:[  ]\d{3})*(?:,\d+)?)"
CONST = {"vat_rate", "cit_rate", "bank_cit_rate", "iit_rate", "pension_rate"}


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def to_num(s):
    return float(s.replace(" ", "").replace(" ", "").replace(",", "."))


def build_regex(wording, labels):
    w = norm(wording)
    parts = re.split(r"(\{\w+\})", w)
    rx, names, seen = "", [], {}
    for p in parts:
        m = re.fullmatch(r"\{(\w+)\}", p)
        if not m:
            rx += re.escape(p).replace(r"\ ", r"\s+")
            continue
        n = m.group(1)
        if n in seen:  # repeated placeholder: backreference
            rx += f"(?P={n})"
            continue
        seen[n] = True
        names.append(n)
        if n in labels:
            rx += "(?P<%s>%s)" % (n, "|".join(re.escape(v) for v in labels[n].values()))
        else:
            rx += "(?P<%s>%s)" % (n, NUM[1:-1])
    return re.compile("^" + rx + "$"), names


def parse(item):
    if item["source"].startswith("template:"):
        t = tpl[item["template_id"]]
        wording = t["wordings"][item["wording"]]
        labels = {k: v["labels"] for k, v in t["variables"].items() if isinstance(v, dict) and "labels" in v}
    else:
        r = next(r for r in real.values() if r["source_id"] in item["source"] and r["solver"] == item["template_id"]
                 and _match_real(r, item))
        wording, labels = r["question"], {}
    rx, names = build_regex(wording, labels)
    m = rx.match(norm(item["question"]))
    if not m:
        return None
    out = {}
    for n in names:
        v = m.group(n)
        if n in labels:
            inv = {lab: k for k, lab in labels[n].items()}
            out[n] = inv[v]
        else:
            out[n] = to_num(v)
    return out


def _match_real(r, item):
    rx, _ = build_regex(r["question"], {})
    return bool(rx.match(norm(item["question"])))


# ----------------------------------------------------------------- formulas (written fresh)
def annuity(P, annual, n):
    i = annual / 1200
    return P * i / (1 - (1 + i) ** -n)


def npv(I, cfs, r):
    return -I + sum(c / (1 + r / 100) ** t for t, c in enumerate(cfs, 1))


def irr(I, cfs):
    lo, hi = -0.99, 10.0
    f = lambda r: -I + sum(c / (1 + r) ** t for t, c in enumerate(cfs, 1))
    for _ in range(300):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2 * 100


def fv_annuity(c, i, n):
    return c * ((1 + i) ** n - 1) / i


def solve(tid, p):
    g = p.get
    if tid == "roe":
        return g("net_income") / g("equity") * 100
    if tid == "roe_avg_equity":
        return g("net_income") / ((g("equity_start") + g("equity_end")) / 2) * 100
    if tid == "roa":
        return g("net_income") / ((g("assets_start") + g("assets_end")) / 2) * 100
    if tid == "capital_adequacy":
        return g("capital") / g("rwa") * 100
    if tid == "loan_to_deposit":
        return g("loans") / g("deposits") * 100
    if tid == "net_interest_margin":
        return (g("interest_income") - g("interest_expense")) / g("earning_assets") * 100
    if tid == "roe_from_income_statement":
        pbt = g("interest_income") - g("interest_expense") + g("fee_income") - g("opex")
        ni = pbt * (1 - g("bank_cit_rate") / 100)
        return ni / ((g("equity_start") + g("equity_end")) / 2) * 100
    if tid == "annuity_payment":
        return annuity(g("principal"), g("rate"), g("months"))
    if tid == "annuity_total_interest":
        return annuity(g("principal"), g("rate"), g("months")) * g("months") - g("principal")
    if tid == "loan_refinance":
        P, r, n, k = g("principal"), g("rate"), g("months"), g("k")
        i = r / 1200
        A = annuity(P, r, n)
        bal = P * (1 + i) ** k - A * ((1 + i) ** k - 1) / i
        assert abs(g("remaining") - (n - k)) < 1e-9, "remaining inconsistent"
        return annuity(bal, g("new_rate"), n - k)
    if tid == "differentiated_payment":
        P, n, k, i = g("principal"), g("months"), g("k"), g("rate") / 1200
        return P / n + (P - P / n * (k - 1)) * i
    if tid == "effective_annual_rate":
        m = g("m")
        return ((1 + g("rate") / 100 / m) ** m - 1) * 100
    if tid in ("npv_3_years", "npv_4_years", "npv_5_years"):
        cfs = [g(f"cf{t}") for t in range(1, 6) if g(f"cf{t}") is not None]
        return npv(g("investment"), cfs, g("rate"))
    if tid == "irr_4_years":
        return irr(g("investment"), [g("cf1"), g("cf2"), g("cf3"), g("cf4")])
    if tid == "payback_period":
        cum, I = 0.0, g("investment")
        for t in range(1, 6):
            cf = g(f"cf{t}")
            if cum + cf >= I:
                return (t - 1) + (I - cum) / cf
            cum += cf
        return float("nan")
    if tid == "current_ratio":
        return g("current_assets") / g("current_liabilities")
    if tid == "debt_to_equity":
        return g("liabilities") / g("equity")
    if tid == "ebitda_margin":
        pbt = g("net_income") / (1 - g("cit_rate") / 100)
        return (pbt + g("interest") + g("da")) / g("revenue") * 100
    if tid == "npv_derived_cf_3_years":
        dep = g("investment") / 3
        cf = (g("revenue") - g("opex") - dep) * (1 - g("cit_rate") / 100) + dep
        return npv(g("investment"), [cf] * 3, g("rate"))
    if tid == "vat_from_gross":
        return g("price") * g("vat_rate") / (100 + g("vat_rate"))
    if tid == "cit_basic":
        return g("taxable_income") * g("cit_rate") / 100
    if tid == "vat_payable":
        v = g("vat_rate")
        return (g("sales_gross") - g("purchases_gross")) * v / (100 + v)
    if tid == "iit_salary":
        return g("salary") * (1 - g("pension_rate") / 100) * g("iit_rate") / 100
    if tid == "vat_chain":
        net_buy = g("quantity") * g("unit_price")
        net_sell = net_buy * (1 + g("markup") / 100)
        return (net_sell - net_buy) * g("vat_rate") / 100
    if tid == "cit_with_depreciation":
        return (g("revenue") - g("expenses") - g("equipment_cost") / g("life")) * g("cit_rate") / 100
    if tid == "cit_then_roe":
        ni = (g("revenue") - g("expenses")) * (1 - g("cit_rate") / 100)
        return ni / ((g("equity_start") + g("equity_end")) / 2) * 100
    if tid == "depreciation_straight_line":
        return (g("cost") - g("residual")) / g("life")
    if tid == "depreciation_declining_balance":
        d = g("db_rate") / 100
        return g("cost") * (1 - d) ** (g("k") - 1) * d
    if tid == "book_value_straight_line":
        return g("cost") - g("n") * (g("cost") - g("residual")) / g("life")
    if tid == "asset_sale_result":
        return g("sale_price") - g("cost") * (1 - g("db_rate") / 100) ** g("n")
    if tid == "pension_contributions_total":
        return g("salary") * g("pension_rate") / 100 * 12 * g("years")
    if tid == "pension_savings_growth":
        return g("balance") * (1 + g("return_rate") / 1200) ** (12 * g("years")) / 1e6
    if tid == "pension_fv_contributions":
        c = g("salary") * g("pension_rate") / 100
        return fv_annuity(c, g("return_rate") / 1200, 12 * g("years")) / 1e6
    if tid == "pension_fv_total":
        i, n = g("return_rate") / 1200, 12 * g("years")
        c = g("salary") * g("pension_rate") / 100
        return (g("balance") * (1 + i) ** n + fv_annuity(c, i, n)) / 1e6
    if tid == "pension_real_value":
        i, n = g("return_rate") / 1200, 12 * g("years")
        c = g("salary") * g("pension_rate") / 100
        return fv_annuity(c, i, n) / (1 + g("inflation") / 100) ** g("years") / 1e6
    if tid == "compound_interest":
        m = g("m")
        return g("deposit") * (1 + g("rate") / 100 / m) ** (m * g("years"))
    if tid == "present_value":
        return g("goal") / (1 + g("rate") / 100) ** g("years")
    if tid == "compound_vs_simple":
        P, r, N = g("deposit"), g("rate") / 100, g("years")
        return P * (1 + r / 12) ** (12 * N) - P * (1 + r * N)
    if tid == "real_return":
        return ((1 + g("nominal") / 100) / (1 + g("inflation") / 100) - 1) * 100
    if tid == "deposit_real_value":
        n = 12 * g("years")
        return g("deposit") * (1 + g("rate") / 1200) ** n / (1 + g("inflation") / 100) ** g("years")
    if tid == "savings_goal_monthly":
        i, n = g("rate") / 1200, 12 * g("years")
        return g("goal") * i / ((1 + i) ** n - 1)
    if tid == "equity_to_assets":
        return g("equity") / g("assets") * 100
    if tid == "interest_coverage":
        return (g("profit_before_tax") + g("finance_costs")) / g("finance_costs")
    raise KeyError(tid)


def half_up(x, nd):
    return float(Decimal(repr(x)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


ROUND_WORDS = {0: "бүтін санға", 1: "ондық үлеске", 2: "жүздік үлеске", 3: "мыңдық үлеске"}

rows = []
for it in items:
    p = parse(it)
    rec = {"id": it["id"], "tid": it["template_id"], "w": it["wording"], "diff": it["difficulty"], "topic": it["topic"]}
    if p is None:
        rec["status"] = "PARSE_FAIL"
        rows.append(rec)
        continue
    # sanity: parsed stem values vs stored params (only to detect render drift, not to compute)
    drift = {k: (v, it["params"].get(k)) for k, v in p.items() if k in it["params"] and abs(v - it["params"][k]) > 1e-9}
    raw = solve(it["template_id"], p)
    mine = half_up(raw, it["round"])
    # distance of the raw value from a rounding boundary, in units of the last digit
    scaled = raw * 10 ** it["round"]
    frac = abs(scaled - int(scaled))
    near_half = abs(frac - 0.5) < 1e-4
    rec.update(raw=raw, mine=mine, stored=it["answer_numeric"], match=abs(mine - it["answer_numeric"]) < 1e-9,
               within_tol=abs(raw - it["answer_numeric"]) <= it["tolerance"] + 1e-9, drift=drift, near_half=near_half,
               rounding_sentence_ok=("Жауапты" in it["question"] and ROUND_WORDS[it["round"]] in it["question"]),
               tol_ok=abs(it["tolerance"] - 0.5 * 10 ** -it["round"]) < 1e-12, parsed=p)
    rec["status"] = "OK" if rec["match"] else "MISMATCH"
    rows.append(rec)

if args.out:
    json.dump(rows, open(args.out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
from collections import Counter
n_ok = sum(r["status"] == "OK" for r in rows)
print(f"{n_ok}/{len(rows)} match", dict(Counter(r["status"] for r in rows)))
for r in rows:
    if r["status"] != "OK" or r.get("drift") or r.get("near_half") or not r.get("rounding_sentence_ok", True) or not r.get("tol_ok", True):
        print({k: r.get(k) for k in ("id", "tid", "w", "status", "raw", "mine", "stored", "drift", "near_half", "rounding_sentence_ok", "tol_ok")})
sys.exit(0 if n_ok == len(rows) else 1)
