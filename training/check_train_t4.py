# /// script
# requires-python = ">=3.11"
# dependencies = ["torch==2.14.1", "transformers==5.24.1", "peft==0.22.0", "accelerate==1.16.0",
#                 "bitsandbytes==0.51.0", "pandas", "ipython", "jinja2"]
# ///
"""CPU checks for train_t4.ipynb. Runs the notebook's own cells on tiny random models.

    uv run training/check_train_t4.py            # all parts
    uv run training/check_train_t4.py qwen3      # one part: data, qwen3 or llama

A temporary folder stands in for Google Drive. Only tokenizer files are downloaded, never weights.
Not covered: 4-bit loading, fp16 with its loss scaler, and T4 memory. Those need the GPU.
"""
import json
import shutil
import sys
import tempfile
from functools import partial
from pathlib import Path

import torch
from transformers import AutoTokenizer, LlamaConfig, LlamaForCausalLM, Qwen3Config, Qwen3ForCausalLM

HERE = Path(__file__).resolve().parent
DATASETS = HERE.parent / "datasets"
CELLS = {c["id"]: "".join(c["source"]) for c in json.loads((HERE / "train_t4.ipynb").read_text())["cells"]}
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


def notebook(tmp, name, model_key="qwen"):
    """Run the settings and helper cells in a fresh namespace with temporary folders."""
    settings = CELLS["settings"].replace('MODEL_KEY = "qwen"', f'MODEL_KEY = "{model_key}"')
    ns = {"__name__": "nb"}
    exec(settings, ns)
    root = Path(tmp) / name
    ns.update(DRIVE_ROOT=root / "drive", RUN_DIR=root / "drive/runs/test", LOCAL_DIR=root / "local")
    ns["CFG"]["fp16"] = False    # needs CUDA
    exec(CELLS["helpers"], ns)
    # Otherwise Trainer picks a Mac's own GPU
    ns["TrainingArguments"] = partial(ns["TrainingArguments"], use_cpu=True)
    return ns


def check_data():
    with tempfile.TemporaryDirectory() as tmp:
        for key, tokenizer_name in TOKENIZERS.items():
            ns = notebook(tmp, key, key)
            for name in ns["EXPECTED"]:
                dataset, file = name.split("/")
                (ns["DRIVE_ROOT"] / dataset).mkdir(parents=True, exist_ok=True)
                shutil.copy(DATASETS / dataset / "out" / file, ns["DRIVE_ROOT"] / name)
            ns["get_token"] = lambda: False
            ns["MODEL"]["name"] = tokenizer_name
            exec(CELLS["data"], ns)
            assert len(ns["train"]) == 4735
            end = ns["tokenizer"].convert_tokens_to_ids(ns["MODEL"]["end"])
            for row in ns["train"] + ns["dev1"] + ns["dev2"]:
                trained = [t for t in row["labels"] if t != -100]
                assert trained.count(end) == 1 and trained[-1] == end == row["input_ids"][-1]
            ok(f"{key}: hashes, encoding, one end token, length limit")

        path = ns["DRIVE_ROOT"] / "dataset2/dev.jsonl"
        rows = [json.loads(line) for line in open(path, encoding="utf-8")]
        path.write_text("".join(json.dumps({"messages": r["messages"]}, ensure_ascii=False) + "\n" for r in rows))
        assert "tolerance" in raises(ValueError, ns["load_rows"], "dataset2/dev.jsonl")
        path.write_text(json.dumps(rows[0], ensure_ascii=False) + "\n")
        assert "expected 170" in raises(ValueError, ns["load_rows"], "dataset2/dev.jsonl")
        ok("wrong or incomplete files are refused")

        parse = ns["parse_answer"]
        cases = {"**Жауабы:** 21,6%.": 21.6, "Жауабы: 1 234 567 теңге": 1234567, "Жауабы: \u22125,2%": -5.2,
                 "Жауабы: -12\u00a0500,75 теңге": -12500.75, "Жауабы: 1\u202f234": 1234,
                 "Жауабы: ROE \u2013 21,6%": 21.6, "Жауабы: 1. Соңғы Жауабы: 0.5": 0.5,
                 "Жауабы: белгісіз": None, "Нәтиже 15": None, "": None}
        for text, number in cases.items():
            assert parse(text) == number, (text, parse(text))
        solutions = [json.loads(line) for line in open(DATASETS / "dataset2/out/dataset2.jsonl", encoding="utf-8")]
        for r in solutions:
            assert abs(parse(r["messages"][-1]["content"]) - r["answer"]) <= r["tolerance"] + 1e-9, r["id"]
        ok(f"number parser: {len(cases)} cases and all {len(solutions)} dataset2 answers")


def tiny_model(kind, vocab=300):
    torch.manual_seed(0)
    size = dict(vocab_size=vocab, hidden_size=32, intermediate_size=64, num_hidden_layers=2,
                num_attention_heads=4, num_key_value_heads=2, max_position_embeddings=2048)
    return Qwen3ForCausalLM(Qwen3Config(head_dim=8, **size)) if kind == "qwen3" \
        else LlamaForCausalLM(LlamaConfig(**size))


def training_notebook(tmp, name, kind):
    ns = notebook(tmp, name, "qwen" if kind == "qwen3" else "kazllm")
    ns["model"] = ns["prepare_base"](tiny_model(kind))
    g = torch.Generator().manual_seed(1)

    def rows(n):
        out = []
        for _ in range(n):
            ids = torch.randint(5, 300, (int(torch.randint(8, 30, (1,), generator=g)),), generator=g).tolist()
            out.append({"input_ids": ids, "attention_mask": [1] * len(ids), "labels": [-100] * 4 + ids[4:]})
        return out
    # 60 / 8 = 7.5: 20 steps cross two epoch ends and include short accumulation steps
    ns.update(train=rows(60), dev1=rows(5), dev2=rows(6))
    return ns


def adapter(ns, step):
    return ns["load_file"](ns["RUN_DIR"] / f"adapters/step_{step:04d}/adapter_model.safetensors")


def same(a, b):
    return a.keys() == b.keys() and all(torch.equal(a[k], b[k]) for k in a)


def check_training(kind):
    with tempfile.TemporaryDirectory() as tmp:
        one = training_notebook(tmp, "one", kind)
        one["train_until"](20)

        blocks = training_notebook(tmp, "blocks", kind)
        run = blocks["RUN_DIR"]
        blocks["train_until"](7)
        # A new namespace with a new model = a new Colab session
        blocks = training_notebook(tmp, "blocks", kind)
        blocks["train_until"](13)
        blocks["train_until"](20)
        assert same(adapter(one, 20), adapter(blocks, 20))
        assert not same(adapter(blocks, 13), adapter(blocks, 20))
        ok(f"{kind}: 20 steps in one go = blocks of 7, 13, 20 (bit-identical weights)")

        assert [s for s, _ in blocks["complete_checkpoints"]()] == [13, 20]
        assert sorted(p.name for p in (run / "adapters").iterdir()) == ["step_0007", "step_0013", "step_0020"]
        log = blocks["read_log"]()
        assert list(log["step"]) == [7, 13, 20] and log.notna().all().all()
        one_loss = one["read_log"]()["train_loss"][0]
        weighted = (log["train_loss"] * [7, 6, 7]).sum() / 20
        assert abs(one_loss - weighted) < 1e-3
        ok(f"{kind}: last two checkpoints, every adapter and log.csv are right")

        def state():
            return {p: p.stat().st_mtime_ns for p in run.rglob("*") if p.is_file()}
        before = state()
        blocks["train_until"](20)
        blocks["train_until"](7)
        assert state() == before
        ok(f"{kind}: running a finished block again does nothing")

        blocks["CFG"]["learning_rate"] = 2e-4
        assert "learning_rate" in raises(ValueError, blocks["train_until"], 25)
        blocks["CFG"]["learning_rate"] = 1e-4
        assert state() == before
        ok(f"{kind}: changed settings are refused")

        # Disconnect after the save, before the dev loss: the row comes back identical
        text = (run / "log.csv").read_text()
        (run / "log.csv").write_text("".join(text.splitlines(True)[:-1]))
        blocks["train_until"](20)
        assert (run / "log.csv").read_text() == text
        ok(f"{kind}: a missing dev loss is recovered")

        # Without COMPLETE, step 20 must be trained again from step 13, with the same result
        saved = adapter(blocks, 20)
        (run / "checkpoints/checkpoint-20/COMPLETE").unlink()
        assert blocks["complete_checkpoints"]()[-1][0] == 13
        (run / "log.csv").write_text("".join(text.splitlines(True)[:-1]))
        blocks["train_until"](20)
        assert same(saved, adapter(blocks, 20))
        ok(f"{kind}: a checkpoint without COMPLETE is ignored")

        # Broken weights give a NaN loss
        broken = blocks["prepare_base"](tiny_model(kind))
        broken.lm_head.weight.data[0, 0] = float("nan")
        blocks["model"] = broken
        assert "Loss is nan" in raises(FloatingPointError, blocks["train_until"], 25)
        assert blocks["complete_checkpoints"]()[-1][0] == 20
        ok(f"{kind}: a NaN loss stops training and saves nothing")

        check_questions(tmp, kind)


def check_questions(tmp, kind):
    """Memorization test, before and after answers with a real tokenizer."""
    key = "qwen" if kind == "qwen3" else "kazllm"
    ns = notebook(tmp, "questions", key)
    ns["display"] = lambda x: None
    ns["MAX_NEW_TOKENS"] = 5
    tok = ns["tokenizer"] = AutoTokenizer.from_pretrained(TOKENIZERS[key])
    ns["model"] = ns["prepare_base"](tiny_model(kind, len(tok)))

    def read(name, n):
        with open(DATASETS / name, encoding="utf-8") as f:
            return [json.loads(line) for line, _ in zip(f, range(n))]
    ns["train_rows"] = read("dataset2/out/train.jsonl", 60)
    ns["dev1_rows"], ns["dev2_rows"] = read("dataset1/out/dev.jsonl", 122), read("dataset2/out/dev.jsonl", 170)
    ns["train"] = [ns["encode"](r["messages"]) for r in ns["train_rows"]]
    ns["dev1"], ns["dev2"] = ns["train"][:2], ns["train"][2:4]

    base = {k: v.clone() for k, v in ns["model"].state_dict().items()}
    ns["memorization_test"](steps=10)
    assert all(not p.any() for n, p in ns["trainable"]().items() if "lora_B" in n)
    after = {k.replace("base_model.model.", "").replace(".base_layer", ""): v
             for k, v in ns["model"].state_dict().items() if "lora_" not in k}
    assert same(base, after)
    ok(f"{kind}: the memorization test leaves a fresh adapter and an unchanged base model")

    ns["answer_before"]()
    ns["answer_before"]()    # second call must read the saved file
    ns["train_until"](2)
    ns["fresh_adapter"]()    # a new session: compare() must load the adapter itself
    ns["compare"]()
    assert any(p.any() for n, p in ns["trainable"]().items() if "lora_B" in n)
    files = sorted(p.name for p in (ns["RUN_DIR"] / "answers").iterdir())
    answers = json.loads((ns["RUN_DIR"] / "answers/before.json").read_text(encoding="utf-8"))
    assert files == ["before.json", "step_0002.json"] and len(answers) == 28
    assert sum("ok" in a for a in answers) == 24
    ok(f"{kind}: before and after answers")


if __name__ == "__main__":
    torch.set_num_threads(2)
    parts = sys.argv[1:] or ["data", "qwen3", "llama"]
    for part in parts:
        check_data() if part == "data" else check_training(part)
    print("All checks passed:", ", ".join(parts))
