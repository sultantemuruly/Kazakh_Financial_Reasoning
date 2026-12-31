# /// script
# requires-python = ">=3.11"
# dependencies = ["torch==2.14.1", "transformers==5.24.1", "accelerate==1.16.0",
#                 "bitsandbytes==0.51.0", "pandas", "ipython", "jinja2"]
# ///
"""CPU checks for eval_calc_t4.ipynb. Runs the notebook's own cells on a tiny random model.

    uv run eval/check_eval_calc_t4.py

A temporary folder stands in for Google Drive. Downloads tokenizer files and the public question
files, never weights. Prints no question. Not covered: 4-bit loading, fp16, and T4 memory and speed.
"""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import torch
from transformers import Qwen3Config, Qwen3ForCausalLM

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "datasets/dataset2"))    # the v2 calculator


def cells(path):
    return {c["id"]: "".join(c["source"]) for c in json.loads(path.read_text(encoding="utf-8"))["cells"]}


CELLS = cells(HERE / "eval_calc_t4.ipynb")
OLD = cells(HERE / "eval_t4.ipynb")
TEST2 = cells(REPO / "experiments/calculator/test2_t4.ipynb")


def ok(text):
    print("ok  ", text, flush=True)


def raises(error, function, *args):
    try:
        function(*args)
    except error as e:
        return str(e)
    raise AssertionError(f"expected {error.__name__}")


def quiet(function, *args):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        function(*args)
    return out.getvalue()


def session(root):
    """A new namespace = a new Colab session. The same folder = the same Drive."""
    root.mkdir(exist_ok=True)
    ns = {"__name__": "nb"}
    exec(CELLS["settings"], ns)
    ns.update(DRIVE_ROOT=root, EVAL_DIR=root / "evals/qwen_calc1", OLD_EVAL=root / "evals/qwen_eval1")
    exec(CELLS["helpers"], ns)
    ns.update(display=lambda x: ns.update(shown=x.data))
    quiet(exec, CELLS["data"], ns)
    torch.manual_seed(0)
    ns["model"] = ns["prepare"](Qwen3ForCausalLM(Qwen3Config(
        vocab_size=len(ns["tokenizer"]), hidden_size=32, intermediate_size=64, num_hidden_layers=2,
        num_attention_heads=4, num_key_value_heads=2, head_dim=8, max_position_embeddings=4096)))
    return ns


def shorten(ns):
    ns["CFG"].update(max_new_tokens=12, batch_size=4)
    ns["QUESTIONS"] = {"new": ns["QUESTIONS"]["new"][:10], "B": ns["QUESTIONS"]["B"][:9]}
    return ns


def check_text(ns):
    import calculator
    source = Path(calculator.__file__).read_text("utf-8").strip()
    assert CELLS["calculator"].split("\n", 1)[1].strip() == source
    old, test2 = {}, {}
    exec(OLD["settings"], old)
    exec(TEST2["settings"], test2)
    cfg, old_cfg = ns["CFG"], old["CFG"]
    assert cfg["prompts"]["plain"] == old["PROMPTS"]["B"]
    assert cfg["prompts"]["calc"].replace(" sqrt(x),", "") == test2["PROMPT"] and ns["EXAMPLES"] == test2["EXAMPLES"]
    assert all(cfg[k] == old_cfg[k] for k in ("model", "quantization", "template", "batch_size", "seed"))
    assert cfg["max_new_tokens"] == old_cfg["max_new_tokens"]["B"]
    assert cfg["questions"]["B"]["sha256"] == old_cfg["benchmark_sha256"]["B"]
    documented = (REPO / "docs/prompts/evaluation.md").read_text("utf-8")
    assert all(p in documented for p in cfg["prompts"].values())
    assert all(q in documented and a in documented for q, a in ns["EXAMPLES"])
    ok("calculator, prompts and settings are those of the repository and of the earlier tests")

    for _, a in ns["EXAMPLES"]:
        for text, rest in zip(ns["CALC"].findall(a), a.split("</calc> = ")[1:]):
            assert rest.startswith(ns["show"](ns["calculate"](text)))
    longest = max(len(ns["to_ids"](ns["make_prompt"](q["question"], c)))
                  for c in ns["CONFIGS"] for rows in ns["QUESTIONS"].values() for q in rows)
    ok(f"worked examples agree with the calculator, longest prompt {longest} tokens")

    order = [json.loads(line) for line in ns["download"]("B").decode("utf-8").split("\n") if line]
    order = [r for r in order if r["split"] == "test"]
    import random
    random.Random(old_cfg["seed"]).shuffle(order)      # as in load_questions() of eval_t4.ipynb
    assert [q["id"] for q in ns["QUESTIONS"]["B"]] == [r["id"] for r in order]
    texts = {r["id"]: r["answer"] for r in order}
    rows = [json.loads(line) for line in ns["download"]("new").decode("utf-8").split("\n") if line]
    texts |= {r["id"]: r["answer_text"] for r in rows}
    for q in ns["QUESTIONS"]["B"] + ns["QUESTIONS"]["new"]:
        assert ns["is_right"](q, {"reply": f"Жауабы: {texts[q['id']]}", "finished": True}), q["id"]
        assert not ns["is_right"](q, {"reply": "Жауабы: 987654321987", "finished": True}), q["id"]
    # The calculator in the notebook gives every worked line of the new test
    for r, q in ((r, q) for r in rows for q in ns["QUESTIONS"]["new"] if r["id"] == q["id"]):
        for line in r["calc"]:
            assert line["pick"] or ns["show"](ns["calculate"](line["expr"])) == line["result"]
    ok("all 350 correct answers score as right, and Track B has the order of the earlier test")


class Scripted:
    """Writes given tokens, whatever it is fed. Shows what answer_batch() does with them."""
    device = torch.device("cpu")

    def __init__(self, scripts, vocab):
        self.scripts, self.vocab, self.step = scripts, vocab, 0

    def __call__(self, input_ids, **kwargs):
        logits = torch.zeros(len(self.scripts), 1, self.vocab)
        for i, script in enumerate(self.scripts):
            for rank, token in enumerate(script[self.step] if self.step < len(script) else [0]):
                logits[i, 0, token] = 9 - rank
        self.step += 1
        return SimpleNamespace(logits=logits, cache=None)


def check_calculator_loop(ns):
    real, vocab, to_ids = ns["model"], len(ns["tokenizer"]), ns["to_ids"]
    end, noise = ns["tokenizer"].convert_tokens_to_ids("<|im_end|>"), to_ids(" қате")[0]

    def play(calculator, *scripts):
        """Parts: text to write, or a list of tokens in order of preference."""
        built = []
        for parts in scripts:
            tokens = []
            for p in parts:
                tokens += [p] if isinstance(p, list) else [[t] for t in to_ids(p)]
            built.append(tokens + [[end]])
        ns["model"] = Scripted(built, vocab)
        return ns["answer_batch"](["x"] * len(scripts), calculator)

    # While the result is written, the model "wants" something else
    skip = lambda text: [[noise]] * (len(to_ids("> = " + text)) - 1)
    two, word = to_ids("2")[0], to_ids(" OK")[0]
    a, b = play(True, ("<calc>300+70</calc>", *skip("370"), [two, word]),
                ("Түбір: <calc>sqrt(144)</calc>", *skip("12"), " теңге"))
    assert a["reply"] == "<calc>300+70</calc> = 370 OK" and a["calls"] == [("300+70", "370")]
    assert b["reply"] == "Түбір: <calc>sqrt(144)</calc> = 12 теңге"
    [zero] = play(True, ("<calc>822-476.8-244.4-100.8</calc>", *skip("0"), [word]))
    assert zero["reply"].endswith("= 0 OK")
    [bad] = play(True, ("<calc>x*2</calc>", *skip("ҚАТЕ"), [word]))
    assert bad["calls"] == [("x*2", "ҚАТЕ")]
    text = "<calc>300+70</calc> = 999 теңге"
    [off] = play(False, (text,))
    assert off == {"reply": text, "finished": True, "calls": []}
    ns["model"] = real
    ok("the calculator fills in results when it is on, and inserts nothing when it is off")


def check_run(tmp):
    one = shorten(session(tmp / "one"))
    # Without a calculator the loop must equal transformers' generate(), which gave the copied answers
    prompts = [one["make_prompt"](q["question"], "plain") for q in one["QUESTIONS"]["B"][:4]]
    tokenizer = one["tokenizer"]
    tokenizer.padding_side = "left"
    batch = tokenizer(prompts, return_tensors="pt", padding=True, add_special_tokens=False)
    with torch.no_grad():
        out = one["model"].generate(**batch, max_new_tokens=12, do_sample=False,
                                    eos_token_id=tokenizer.convert_tokens_to_ids("<|im_end|>"),
                                    pad_token_id=tokenizer.pad_token_id)[:, batch["input_ids"].shape[1]:]
    expected = [tokenizer.decode(row[row != tokenizer.pad_token_id]).strip() for row in out]
    assert [a["reply"] for a in one["answer_batch"](prompts, False)] == expected
    ok("without a calculator the answers equal those of transformers' generate()")

    assert "312" in quiet(one["try_out"]) and not one["EVAL_DIR"].exists()
    for config in one["CONFIGS"]:
        quiet(one["answer"], config, "new", 4)
        assert len(one["load_answers"](config, "new")) == 4
        quiet(one["answer"], config, "new")
        assert "nothing to do" in quiet(one["answer"], config, "new")
    path = one["EVAL_DIR"] / "calc_new.jsonl"
    whole = path.read_text("utf-8")
    path.write_bytes(whole.encode()[:len(whole.encode()) // 2])    # cut by a disconnect
    two = shorten(session(tmp / "one"))
    quiet(two["answer"], "calc", "new")
    assert two["load_answers"]("calc", "new") == {r["id"]: r for r in map(json.loads, whole.splitlines())}
    ok("stopping, a cut file and a new session give the same answers")

    # The old test: same settings are reused, other settings are not
    old = {}
    exec(OLD["settings"], old)
    two["OLD_EVAL"].mkdir(parents=True)
    saved = json.loads(json.dumps(old["CFG"]))
    saved.update(batch_size=4)
    saved["max_new_tokens"]["B"] = 12
    ids = [q["id"] for q in two["QUESTIONS"]["B"]]
    (two["OLD_EVAL"] / "raw_B.jsonl").write_text("".join(
        json.dumps({"id": i, "reply": "Жауабы: 1", "finished": True}, ensure_ascii=False) + "\n" for i in ids), "utf-8")
    before = (two["OLD_EVAL"] / "raw_B.jsonl").read_bytes()
    (two["OLD_EVAL"] / "config.json").write_text(json.dumps({**saved, "seed": 1}))
    assert "not reused" in quiet(two["reuse_old_answers"]) and not (two["EVAL_DIR"] / "plain_B.jsonl").exists()
    (two["OLD_EVAL"] / "config.json").write_text(json.dumps(saved))
    text = quiet(two["answer"], "plain", "B")
    assert "Copied 9 answers" in text and "nothing to do" in text, text
    assert (two["OLD_EVAL"] / "raw_B.jsonl").read_bytes() == before
    ok("answers of the earlier test are copied only if the settings match, and never changed")

    two["CFG"]["seed"] = 7
    assert "seed" in raises(ValueError, two["answer"], "calc", "new")
    two["CFG"]["seed"] = 42
    two["DRIVE_ROOT"] = tmp / "gone"
    assert "Drive is not connected" in raises(RuntimeError, two["results"])
    two["DRIVE_ROOT"] = tmp / "one"
    sha = two["CFG"]["questions"]["new"].pop("sha256")
    two["CFG"]["questions"]["new"]["sha256"] = "0" * 64
    assert "frozen" in raises(ValueError, two["load_questions"], "new")
    two["CFG"]["questions"]["new"]["sha256"] = sha
    ok("changed settings, a missing Drive and changed question files are refused")

    # Known answers: plain gets every second question right, calc all of them
    def write(config, name, right, call="2"):
        two["write_answers"](two["EVAL_DIR"] / f"{config}_{name}.jsonl", {q["id"]: {
            "id": q["id"], "finished": True, "calls": [["1+1", call]],
            "reply": f"<calc>1+1</calc> Жауабы: {q['answer'] if right(i) else 'жоқ'}"}
            for i, q in enumerate(two["QUESTIONS"][name])})
    write("plain", "new", lambda i: i % 2 == 0)
    write("calc", "new", lambda i: True, "ҚАТЕ")
    text = quiet(two["results"])
    assert "5 of 10" in text and "10 of 10" in text and "New test: calc minus plain = +50.0 points" in text, text
    assert "NOT finished: calc B (0 of 9), calc_off B (0 of 9)" in text, text
    write("calc", "B", lambda i: True)
    write("calc_off", "B", lambda i: True)
    text = quiet(two["results"])
    assert "NOT finished" not in text and "Track B: calc minus calc_off = +0.0 points" in text
    summary = json.loads((two["EVAL_DIR"] / "results.json").read_text("utf-8"))
    assert summary["scores"]["calc new"]["rejected"] == 10 and summary["scores"]["calc new"]["used_tag"] == 10
    two["show_answers"]("new", 3)
    assert two["shown"].count("<tr>") == 4
    ok("results table, differences and results.json")


if __name__ == "__main__":
    torch.set_num_threads(4)
    with tempfile.TemporaryDirectory() as folder:
        full = session(Path(folder) / "full")
        check_text(full)
        check_calculator_loop(full)
        check_run(Path(folder))
    print("All checks passed")
