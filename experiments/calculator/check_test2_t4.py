# /// script
# requires-python = ">=3.11"
# dependencies = ["torch==2.14.1", "transformers==5.24.1", "peft==0.22.0", "accelerate==1.16.0",
#                 "bitsandbytes==0.51.0", "pandas", "ipython", "jinja2"]
# ///
"""CPU checks for test2_t4.ipynb. Runs the notebook's own cells on a tiny random model.

    uv run test2_data.py && uv run check_test2_t4.py

A temporary folder stands in for Google Drive. Downloads tokenizer files, never weights.
Not covered: 4-bit loading, fp16, and T4 memory and speed.
"""
import contextlib
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path
from types import ModuleType, SimpleNamespace

import torch
from transformers import Qwen3Config, Qwen3ForCausalLM

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CELLS = {c["id"]: "".join(c["source"]) for c in json.loads((HERE / "test2_t4.ipynb").read_text("utf-8"))["cells"]}


def ok(text):
    print("ok  ", text, flush=True)


def raises(error, function, *args):
    try:
        function(*args)
    except error as e:
        return str(e)
    raise AssertionError(f"expected {error.__name__}")


def notebook(root):
    """A new namespace = a new Colab session. The same folder = the same Drive."""
    ns = {"__name__": "nb"}
    exec(CELLS["settings"], ns)
    run = root / "calc_test2"
    if not run.exists():
        run.mkdir(parents=True)
        (root / "dataset2").mkdir()
        shutil.copy(REPO / "datasets/dataset2/out/dev.jsonl", root / "dataset2/dev.jsonl")
        for name in ("train", "fresh"):
            shutil.copy(HERE / f"out/test2_{name}.jsonl", run)
    ns.update(DRIVE_ROOT=root, RUN_DIR=run)
    exec(CELLS["helpers"], ns)
    ns.update(display=lambda x: ns.update(shown=x.data))
    with contextlib.redirect_stdout(io.StringIO()):
        exec(CELLS["data"], ns)
    return ns


def session(root, train=16, fresh=10, other=9):
    """A session with a tiny model and a few questions."""
    ns = notebook(root)
    torch.manual_seed(0)
    base = Qwen3ForCausalLM(Qwen3Config(
        vocab_size=len(ns["tokenizer"]), hidden_size=32, intermediate_size=64, num_hidden_layers=2,
        num_attention_heads=4, num_key_value_heads=2, head_dim=8, max_position_embeddings=4096))
    ns["CFG"].update(max_new_tokens=12, batch_size=4, save_every=2)
    ns["train_rows"] = ns["train_rows"][:train]
    ns["QUESTIONS"] = {"fresh": ns["QUESTIONS"]["fresh"][:fresh], "other": ns["QUESTIONS"]["other"][:other]}
    ns["model"] = ns["prepare"](base)
    return ns


def check_text(ns):
    assert CELLS["calculator"].split("\n", 1)[1].strip() == (HERE / "calculator.py").read_text("utf-8").strip()
    # common.py and test2.py import MLX, which these text checks do not need
    for name in ("mlx", "mlx.core", "mlx.nn", "mlx.optimizers", "mlx.utils", "mlx_lm", "mlx_lm.generate",
                 "mlx_lm.models", "mlx_lm.models.cache"):
        module = sys.modules[name] = ModuleType(name)
        module.__getattr__ = lambda attribute: None if not attribute.startswith("__") else (_ for _ in ()).throw(AttributeError)
    import common
    import test2
    questions = ns["QUESTIONS"]["fresh"] + ns["QUESTIONS"]["other"]
    for q in questions:
        chat = common.messages(q["question"], "calc")
        assert ns["to_ids"](ns["make_prompt"](q["question"])) == common.encode_prompt(ns["tokenizer"], chat)
        for text in (q["solution"], "Жауабы: -12\u00a0500,75 теңге", "15 + 3"):
            assert ns["find_number"](text, False) == common.find_number(text, False)
        assert ns["is_right"](q, {"reply": q["solution"], "finished": True}), q["id"]
    learned = 0
    for i, row in enumerate(ns["train_rows"]):
        ids, learn, start = ns["encode"](row, i % 4 == 0)
        assert (ids, learn, start) == test2.encode(ns["tokenizer"], row, i % 4 == 0)
        assert not any(learn[:start]) and learn[-1]
        hidden = ns["tokenizer"].decode([t for t, l in zip(ids[start:], learn[start:]) if not l])
        assert hidden == "".join(f" = {ns['show'](ns['calculate'](e))}" for e in ns["CALC"].findall(row["solution"]))
        learned += sum(learn)
    ok(f"calculator, prompts, scoring and training tokens are those of the local version ({learned} learned tokens)")
    ok("only the calculator's results are hidden from training, and all 210 reference solutions score as right")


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
    tokenizer, vocab = ns["tokenizer"], len(ns["tokenizer"])
    rows, noise = ns["train_rows"][:6], ns["to_ids"](" қате")[0]
    encoded = [ns["encode"](r) for r in rows]
    # Where the calculator writes, the model "wants" something else: the result must still be right
    scripts = [[[t if l else noise] for t, l in zip(ids[start:], learn[start:])] for ids, learn, start in encoded]
    ns["model"] = Scripted(scripts, vocab)
    replies = ns["answer_batch"]([ns["make_prompt"](r["question"]) for r in rows])
    for r, a in zip(rows, replies):
        assert a["reply"] == r["solution"] and a["finished"], a["reply"]
        assert [c[0] for c in a["calls"]] == ns["CALC"].findall(r["solution"])
    ok("the calculator fills in every result, with rows of different lengths in one batch")

    def play(*parts):
        """Parts: text to write, or a list of tokens in order of preference."""
        script = []
        for p in parts:
            script += [p] if isinstance(p, list) else [[t] for t in ns["to_ids"](p)]
        ns["model"] = Scripted([script + [[tokenizer.convert_tokens_to_ids("<|im_end|>")]]], vocab)
        return ns["answer_batch"](["x"])[0]

    two, dot, comma, word = (ns["to_ids"](t)[0] for t in ("2", ".", ",", " OK"))
    skip = lambda text: [[noise]] * (len(ns["to_ids"]("> = " + text)) - 1)
    assert play("<calc>300+70</calc>", *skip("370"), [two, word])["reply"] == "<calc>300+70</calc> = 370 OK"
    assert play("<calc>300+70</calc>", *skip("370"), [dot], [two, word])["reply"] == "<calc>300+70</calc> = 370. OK"
    assert play("<calc>300+70</calc>", *skip("370"), [comma], [word], [two])["reply"].endswith("= 370, OK2")
    bad = play("<calc>x*2</calc>", *skip("ҚАТЕ"), [word])
    assert bad["reply"] == "<calc>x*2</calc> = ҚАТЕ OK" and bad["calls"] == [("x*2", "ҚАТЕ")]
    assert play("2 > 1 </calc> <calc>")["calls"] == []
    # A token that holds more than ">" is replaced
    joined = ns["to_ids"](">\n")
    if len(joined) == 1:
        assert play("<calc>1+1</calc", joined, *skip("2"), [word])["reply"] == "<calc>1+1</calc> = 2 OK"
    limit, ns["CFG"]["max_new_tokens"] = ns["CFG"]["max_new_tokens"], 5
    assert play("1 2 3 4 5 6 7 8")["finished"] is False
    ns["CFG"]["max_new_tokens"] = limit
    ok("no digits added to a result, rejected expressions, stray tags and cut-off answers")


def quiet(function, *args):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        function(*args)
    return out.getvalue()


def check_run(tmp):
    one = session(tmp / "one")
    # The loop with its cache must equal transformers' own greedy answers when no calculation is involved
    prompts = [one["make_prompt"](q["question"]) for q in one["QUESTIONS"]["fresh"][:4]]
    tokenizer = one["tokenizer"]
    tokenizer.padding_side = "left"
    batch = tokenizer(prompts, return_tensors="pt", padding=True, add_special_tokens=False)
    end = tokenizer.convert_tokens_to_ids("<|im_end|>")
    with torch.no_grad():
        out = one["model"].generate(**batch, max_new_tokens=12, do_sample=False, eos_token_id=end,
                                    pad_token_id=tokenizer.pad_token_id)[:, batch["input_ids"].shape[1]:]
    expected = [tokenizer.decode(row[row != tokenizer.pad_token_id]).strip() for row in out]
    assert [a["reply"] for a in one["answer_batch"](prompts)] == expected
    ok("without calculations the answers equal those of transformers' generate()")

    assert "train() first" in raises(RuntimeError, one["answer"], "tuned", "fresh")
    quiet(one["answer"], "raw", "fresh")
    raw = (one["RUN_DIR"] / "raw_fresh.jsonl").read_text()
    one["training_mode"](True)
    assert one["model"].is_activation_checkpointing and one["model"].training    # or the T4 runs out of memory
    one["training_mode"](False)
    assert not one["model"].is_activation_checkpointing and not one["model"].training
    print(quiet(one["speed_test"]).splitlines()[0].replace("Longest", "      longest"))
    assert not any(p.any() for n, p in one["model"].named_parameters() if "lora_B" in n)
    one["CFG"]["learning_rate"] = 0.02      # a tiny random model needs large steps
    (one["RUN_DIR"] / "config.json").unlink()
    log = quiet(one["train"])
    losses = json.loads((one["RUN_DIR"] / "train_log.json").read_text())
    assert len(losses) == 4 and "finished" in log and not (one["RUN_DIR"] / "train_state.pt").exists()
    quiet(one["answer"], "tuned", "fresh")
    tuned = (one["RUN_DIR"] / "tuned_fresh.jsonl").read_text()
    assert tuned != raw
    (one["RUN_DIR"] / "raw_fresh.jsonl").unlink()
    quiet(one["answer"], "raw", "fresh")
    assert (one["RUN_DIR"] / "raw_fresh.jsonl").read_text() == raw
    assert "Already trained" in quiet(one["train"])
    ok(f"training changes the tuned model (loss {losses[0]:.2f} to {losses[-1]:.2f}) and leaves raw as it was")

    def new_session():
        ns = session(tmp / "one")
        ns["CFG"]["learning_rate"] = 0.02
        return ns

    two = new_session()
    path = two["RUN_DIR"] / "tuned_fresh.jsonl"
    path.write_bytes(tuned.encode()[:len(tuned.encode()) // 2])    # cut by a disconnect
    quiet(two["answer"], "tuned", "fresh")
    assert two["load_answers"]("tuned", "fresh") == {r["id"]: r for r in map(json.loads, tuned.splitlines())}
    ok("a new session loads the adapter from Drive, repairs a cut file and gives the same answers")

    # Stop after the save at step 2, then go on in a new session. Dropout off, so that both ways are comparable.
    def start(folder):
        ns = session(tmp / folder)
        ns["CFG"].update(learning_rate=0.02)
        ns["CFG"]["lora"]["lora_dropout"] = 0.0
        for module in ns["model"].modules():
            if isinstance(module, torch.nn.Dropout):
                module.p = 0.0
        return ns

    whole, parts = start("whole"), start("parts")
    quiet(whole["train"])
    real, count = parts["example_loss"], [0]

    def breaks(*args):
        count[0] += 1
        if count[0] > 10:
            raise KeyboardInterrupt
        return real(*args)
    parts["example_loss"] = breaks
    raises(KeyboardInterrupt, quiet, parts["train"])
    assert (parts["RUN_DIR"] / "train_state.pt").exists() and not (parts["RUN_DIR"] / "adapter.pt").exists()
    assert not parts["model"].training
    parts = start("parts")
    assert "Continuing after step 2" in quiet(parts["train"])
    a, b = (torch.load(ns["RUN_DIR"] / "adapter.pt") for ns in (whole, parts))
    assert a.keys() == b.keys() and all(torch.allclose(a[k], b[k], atol=1e-6) for k in a)
    ok("training that is stopped and continued gives the same adapter")

    parts["CFG"]["batch_size"] = 2
    assert "batch_size" in raises(ValueError, parts["answer"], "raw", "fresh")
    parts["DRIVE_ROOT"] = tmp / "gone"
    assert "Drive is not connected" in raises(RuntimeError, parts["results"])
    with open(parts["RUN_DIR"] / "test2_train.jsonl", "a") as f:
        f.write("\n")
    parts["DRIVE_ROOT"] = tmp / "parts"
    assert "not the expected file" in raises(ValueError, parts["load_data"])
    ok("changed settings, a missing Drive and wrong data files are refused")

    # Known answers: raw gets every third question right, tuned all of them
    def write(ns, version, name, right, error=False):
        (ns["RUN_DIR"] / f"{version}_{name}.jsonl").write_text("".join(json.dumps(
            {"id": q["id"], "finished": True, "calls": [["1+1", "ҚАТЕ" if error else "2"]],
             "reply": q["solution"] if right(i) else "Жауабы: жоқ"}, ensure_ascii=False) + "\n"
            for i, q in enumerate(ns["QUESTIONS"][name])), encoding="utf-8")
    write(one, "raw", "fresh", lambda i: i % 3 == 0)
    write(one, "tuned", "fresh", lambda i: True)
    text = quiet(one["results"])
    assert "4 of 10" in text and "10 of 10" in text and "+60.0 points" in text and "NOT finished" in text
    write(one, "raw", "other", lambda i: True)
    write(one, "tuned", "other", lambda i: i > 0, error=True)
    text = quiet(one["results"])
    assert text.count("FAILED") == 2 and "PASSED  2." in text and "-11.1 points" in text, text
    write(one, "tuned", "other", lambda i: True)
    assert quiet(one["results"]).count("PASSED") == 3
    one["show_answers"]("fresh", 3)
    assert one["shown"].count("<tr>") == 4
    ok("results table and pass rules")


if __name__ == "__main__":
    torch.set_num_threads(4)
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        full = notebook(tmp / "full")
        check_text(full)
        check_calculator_loop(full)
        check_run(tmp)
    print("All checks passed")
