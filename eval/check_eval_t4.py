# /// script
# requires-python = ">=3.11"
# dependencies = ["torch==2.14.1", "transformers==5.24.1", "peft==0.22.0", "accelerate==1.16.0",
#                 "bitsandbytes==0.51.0", "pandas", "ipython", "jinja2"]
# ///
"""CPU checks for eval_t4.ipynb. Runs the notebook's own cells on tiny random models.

    uv run eval/check_eval_t4.py            # all parts
    uv run eval/check_eval_t4.py scoring    # one part: scoring, qwen3 or llama

A temporary folder stands in for Google Drive. Downloads tokenizer files and the public benchmark
files, never weights. Not covered: 4-bit loading, fp16, and T4 memory and speed.
"""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import LlamaConfig, LlamaForCausalLM, Qwen3Config, Qwen3ForCausalLM

HERE = Path(__file__).resolve().parent
CELLS = {c["id"]: "".join(c["source"]) for c in json.loads((HERE / "eval_t4.ipynb").read_text())["cells"]}
# KazLLM is gated, so an open copy of the Llama 3.1 tokenizer stands in for its own
TOKENIZERS = {"qwen": "Qwen/Qwen3-8B", "kazllm": "unsloth/Meta-Llama-3.1-8B-Instruct"}


def ok(text):
    print("ok  ", text, flush=True)


def raises(error, function, *args):
    try:
        function(*args)
    except error as e:
        return str(e)
    raise AssertionError(f"expected {error.__name__}")


def notebook(tmp, name, key="qwen"):
    """Run the settings, helper and question cells in a fresh namespace with temporary folders."""
    ns = {"__name__": "nb"}
    exec(CELLS["settings"].replace('MODEL_KEY = "qwen"', f'MODEL_KEY = "{key}"'), ns)
    root = Path(tmp) / name
    root.mkdir(exist_ok=True)
    ns.update(DRIVE_ROOT=root, EVAL_DIR=root / "evals/test", ADAPTER=root / "adapter")
    exec(CELLS["helpers"], ns)
    ns.update(get_token=lambda: False, display=lambda x: ns.update(shown=x.data))
    ns["MODEL"]["name"] = TOKENIZERS[key]
    exec(CELLS["data"], ns)
    return ns


def check_scoring():
    with tempfile.TemporaryDirectory() as tmp:
        ns = notebook(tmp, "scoring")
    number, letter = ns["find_number"], ns["find_letter"]
    for text, value in {
        "**Жауабы:** 21,6%.": 21.6, "Жауабы: 1 234 567 теңге": 1234567, "Жауабы: \u22125,2%": -5.2,
        "Жауабы: -12\u00a0500,75 теңге": -12500.75, "Жауабы: 1\u202f234": 1234, "**Жауабы**: 0.5": 0.5,
        "Жауабы: ROE \u2013 21,6%": 21.6, "Жауабы: 1. Соңғы Жауабы: 0.5": 0.5, "Жауап: 1,234,567.5": 1234567.5,
        "Жауабы: 1.234,5": 1234.5, "Жауабы: 1'234'567": 1234567, "Жауабы: $\\boxed{21{,}6\\%}$": 21.6,
        "Жауабы: 1\\,234\\,567": 1234567, "Жауабы:\n\n**906 780 теңге**": 906780,
        "Жауабы: 177,2 / 1 266 = 14,0%": 14, "Жауабы: белгісіз": None, "": None,
        "ROE = 10 / 50 = 20%": 20, "Жауабы: 12 млн теңге (2 жылда)": 12,
    }.items():
        assert number(text) == value, (text, number(text))
    assert number("1-қадам: 15 + 3", finished=False) is None    # cut off: a step is not an answer
    for text, value in {
        "Жауабы: B": "B", "**Жауабы:** C) Лизинг": "C", "D": "D", "Жауабы: В": "B", "Жауабы: С.": "C",
        "Жауабы: A немесе B": None, "A) және B)": None, "Білмеймін": None, "Жауабы: ": None,
        "Дұрыс жауап – D нұсқасы": "D", "Жауабы: **A**\n\nB нұсқасы қате": "A", "Жауабы:\nB": "B",
        "Жауабы: ROA": None, "Акция": None,
    }.items():
        assert letter(text) == value, (text, letter(text))
    for q in ns["QUESTIONS"]["B"]:
        assert abs(number("Жауабы: " + q["answer"]) - q["answer_numeric"]) <= 1e-9, q["id"]
        assert abs(number("Шешуі: 5 + 5 = 10\n**Жауабы:** " + q["answer"] + ".") - q["answer_numeric"]) <= 1e-9
    ok("number and letter parsers, and the correct answers of all 250 Track B questions")

    # Hidden fields must not change the prompt
    shown = {"track", "question", "question_kk", "context_kk", "options_kk"}
    for q in ns["QUESTIONS"]["A"] + ns["QUESTIONS"]["B"]:
        assert ns["question_text"](q) == ns["question_text"]({k: v for k, v in q.items() if k in shown})
    longest = max(len(ns["tokenizer"](ns["make_prompt"](q))["input_ids"]) for t in "AB" for q in ns["QUESTIONS"][t])
    ok(f"prompts use the question fields only, longest {longest} tokens")
    text = (HERE.parent / "docs/prompts/evaluation.md").read_text(encoding="utf-8")
    assert all(p in text for p in ns["PROMPTS"].values())
    ok("docs/prompts/evaluation.md has the same prompts")

    low, high = ns["wilson"](50, 100)
    assert round(low, 3) == 0.404 and round(high, 3) == 0.596
    assert ns["mcnemar"](5, 5) == 1 and abs(ns["mcnemar"](10, 0) - 2 / 1024) < 1e-12 and ns["mcnemar"](0, 0) == 1
    change, low, high = ns["difference"]([False] * 50 + [True] * 50, [True] * 100)
    assert change == 0.5 and 0.38 < low < 0.42 and 0.58 < high < 0.62
    ok("confidence intervals and significance test")


def tiny_model(kind, vocab):
    torch.manual_seed(0)
    size = dict(vocab_size=vocab, hidden_size=32, intermediate_size=64, num_hidden_layers=2,
                num_attention_heads=4, num_key_value_heads=2, max_position_embeddings=2048)
    return Qwen3ForCausalLM(Qwen3Config(head_dim=8, **size)) if kind == "qwen3" \
        else LlamaForCausalLM(LlamaConfig(**size))


def session(tmp, name, kind):
    """A new namespace with a new model = a new Colab session."""
    ns = notebook(tmp, name, "qwen" if kind == "qwen3" else "kazllm")
    ns["CFG"]["max_new_tokens"] = {"A": 4, "B": 6}
    ns["QUESTIONS"] = {"A": ns["QUESTIONS"]["A"][:20], "B": ns["QUESTIONS"]["B"][:30]}
    vocab = len(ns["tokenizer"])
    if not ns["ADAPTER"].exists():
        torch.manual_seed(1)
        trained = get_peft_model(tiny_model(kind, vocab), LoraConfig(
            r=16, lora_alpha=32, target_modules="all-linear", task_type="CAUSAL_LM"))
        trained.save_pretrained(ns["ADAPTER"])
        raises(ValueError, ns["add_adapter"], tiny_model(kind, vocab))    # untrained: lora_B is zero
        for n, p in trained.named_parameters():
            if "lora_B" in n:
                torch.nn.init.normal_(p, std=0.5)
        trained.save_pretrained(ns["ADAPTER"])
    ns["model"] = ns["add_adapter"](tiny_model(kind, vocab))
    ns["check_versions"]()
    return ns


def check_run(kind):
    with tempfile.TemporaryDirectory() as tmp:
        one = session(tmp, "one", kind)
        for version in ("raw", "tuned"):
            for track in "AB":
                one["answer"](version, track)
        files = {f.name: f.read_text() for f in one["EVAL_DIR"].glob("*.jsonl")}
        assert len(files) == 4 and files["raw_B.jsonl"] != files["tuned_B.jsonl"]

        # The raw version must be the plain model without any adapter
        plain = session(tmp, "plain", kind)
        plain["model"] = tiny_model(kind, len(plain["tokenizer"])).eval()
        plain["use"] = lambda version: plain["nullcontext"]()
        plain["answer"]("raw", "B")
        assert (plain["EVAL_DIR"] / "raw_B.jsonl").read_text() == files["raw_B.jsonl"]
        ok(f"{kind}: raw = the plain model, tuned = a different model")

        parts = session(tmp, "parts", kind)
        path = parts["EVAL_DIR"] / "raw_B.jsonl"
        parts["answer"]("raw", "B", 8)
        parts["answer"]("raw", "B", 16)
        assert len(path.read_text().splitlines()) == 16
        good = path.read_bytes()
        cuts = {"in a letter": good + '{"id": "B-0001", "reply": "Ж'.encode()[:-1],
                "before the line break": good[:-1], "in the last answer": good[:-9]}
        for name, data in cuts.items():    # what a disconnect can leave behind
            path.write_bytes(data)
            parts["answer"]("raw", "B", 24)
            assert path.read_text() == "".join(files["raw_B.jsonl"].splitlines(True)[:24]) or \
                name == "in the last answer" and len(parts["load_answers"]("raw", "B")) == 24, name
        path.write_text("")
        odd = {"id": "x", "reply": "бір\u2028екі\u0085үш", "finished": True}
        path.write_text(json.dumps(odd, ensure_ascii=False) + "\n", encoding="utf-8")
        assert parts["load_answers"]("raw", "B") == {"x": odd}
        path.write_bytes(good)
        parts = session(tmp, "parts", kind)
        parts["answer"]("raw", "B")
        assert path.read_text() == files["raw_B.jsonl"]
        ok(f"{kind}: stopping, cut lines and a new session give the same file as one go")

        changed = path.stat().st_mtime_ns
        parts["answer"]("raw", "B")
        parts["answer"]("raw", "B", 8)
        assert path.stat().st_mtime_ns == changed
        parts["CFG"]["batch_size"] = 4
        assert "batch_size" in raises(ValueError, parts["answer"], "raw", "B")
        parts["DRIVE_ROOT"] = Path(tmp) / "gone"
        assert "Drive is not connected" in raises(RuntimeError, parts["results"])
        ok(f"{kind}: finished cells do nothing, changed settings and a missing Drive are refused")

        # Put known answers in the files: raw gets every third question right, tuned all of them
        for version in ("raw", "tuned"):
            for track in "AB":
                (one["EVAL_DIR"] / f"{version}_{track}.jsonl").write_text("".join(json.dumps(
                    {"id": q["id"], "finished": True, "reply": "Жауабы: " + (
                        q["answer"] if version == "tuned" or i % 3 == 0 else "жоқ")}, ensure_ascii=False) + "\n"
                    for i, q in enumerate(one["QUESTIONS"][track])), encoding="utf-8")
        one["results"]()
        saved = json.loads((one["EVAL_DIR"] / "results.json").read_text())
        assert (saved["A"]["raw"]["correct"], saved["A"]["tuned"]["correct"], saved["A"]["gained"]) == (7, 20, 13)
        assert (saved["B"]["raw"]["correct"], saved["B"]["tuned"]["correct"], saved["B"]["lost"]) == (10, 30, 0)
        assert saved["B"]["raw"]["no_answer"] == 20 and saved["B"]["change_ci95"][0] > 0
        one["show"]("A", 3)
        assert one["shown"].count("<tr>") == 4
        ok(f"{kind}: results table")

        # Letter check: raw always says A, tuned always knows the answer
        rotated = session(tmp, "rotated", kind)
        for version in ("raw", "tuned"):
            rotated["answer"](version, "A")
        exec(CELLS["rotate"], rotated)
        paths = sorted(rotated["EVAL_DIR"].glob("*_A*.jsonl"))
        before = {p.name: p.read_text() for p in paths}
        assert len(paths) == 8 and all(len(rotated["load_answers"](*p.stem.split("_", 1))) == 20 for p in paths)
        first = rotated["EVAL_DIR"] / "tuned_A_shift2.jsonl"
        first.write_text("".join(before[first.name].splitlines(True)[:8]))
        rotated["letter_check"]()
        assert {p.name: p.read_text() for p in paths} == before
        for q in rotated["QUESTIONS"]["A"]:
            turned = [rotated["reorder"](q, s) for s in range(4)]
            assert turned[0] == q and sorted(r["answer"] for r in turned) == list("ABCD")
            assert {r["options_kk"][r["answer"]] for r in turned} == {q["options_kk"][q["answer"]]}
        for p in paths:
            shift = int(p.stem[-1]) if "shift" in p.stem else 0
            p.write_text("".join(json.dumps({"id": q["id"], "finished": True, "reply": "Жауабы: " + (
                rotated["reorder"](q, shift)["answer"] if p.name.startswith("tuned") else "A")},
                ensure_ascii=False) + "\n" for q in rotated["QUESTIONS"]["A"]), encoding="utf-8")
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            rotated["letter_check"]()
        assert "raw: 25.0% correct, 0 of 20" in text.getvalue() and "tuned: 100.0% correct, 20 of 20" in text.getvalue()
        assert "tuned minus raw = +75.0 points (+75.0 to +75.0), better" in text.getvalue()
        ok(f"{kind}: letter check")


if __name__ == "__main__":
    torch.set_num_threads(2)
    parts = sys.argv[1:] or ["scoring", "qwen3", "llama"]
    for part in parts:
        check_scoring() if part == "scoring" else check_run(part)
    print("All checks passed:", ", ".join(parts))
