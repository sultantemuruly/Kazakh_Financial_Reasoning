# /// script
# requires-python = ">=3.11"
# dependencies = ["torch==2.14.1", "transformers==5.24.1", "peft==0.22.0", "accelerate==1.16.0",
#                 "bitsandbytes==0.51.0", "pandas", "ipython", "jinja2"]
# ///
"""CPU checks for train_v2_pilot_t4.ipynb. Runs the notebook's own cells on tiny random models.

    uv run training/check_train_v2_pilot_t4.py            # all parts
    uv run training/check_train_v2_pilot_t4.py data train # selected parts: static, data, train, dev, memorize

Only dataset2's own out/v2 train/dev files and tokenizer files are read. No model weights are
downloaded, and no benchmark or eval/calc_test file is ever touched. A temporary folder stands in
for Google Drive. Not covered: 4-bit loading, fp16 loss scaling, and T4 memory/speed (need Colab GPU).
"""
import ast
import importlib.util
import json
import shutil
import sys
import tempfile
from functools import partial
from pathlib import Path
from types import SimpleNamespace

import torch
from transformers import AutoTokenizer, Qwen3Config, Qwen3ForCausalLM

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
DATASETS = REPO / "datasets"
NB_PATH = HERE / "train_v2_pilot_t4.ipynb"
CELLS = {c["id"]: "".join(c["source"]) for c in json.loads(NB_PATH.read_text(encoding="utf-8"))["cells"]}

# Exact prompt and worked examples of eval_calc_t4.ipynb's `calc` configuration (raw-Qwen baseline).
WITH_CALC_SHA256 = "eda12f0911fe899467e30521b54a53e3caf9cf4bd25e5d07a47ed25a52bbe515"
EXAMPLES_SHA256 = "89a4ec2bc47c77274ac4b5893ba46ac32e9727ff612baffcb6e9a95353079309"
CALC_SHA256 = "2254f987b2160eded93dc5a19f13313800420375e9ee69b25534a1ee1509f720"

# Load the repo's v2 calculator as `calculator` so `import calculator` / `from calculator import ...`
# in notebook cells work on Mac without writing files into the working directory.
SPEC = importlib.util.spec_from_file_location("calculator", DATASETS / "dataset2/calculator.py")
CALC_MOD = importlib.util.module_from_spec(SPEC)
sys.modules["calculator"] = CALC_MOD
SPEC.loader.exec_module(CALC_MOD)


def ok(text):
    print("ok  ", text, flush=True)


def raises(error, function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except error as e:
        return str(e)
    raise AssertionError(f"expected {error.__name__}")


def check_static():
    nb = json.loads(NB_PATH.read_text(encoding="utf-8"))
    ids = [c["id"] for c in nb["cells"]]
    assert len(ids) == len(set(ids)), "duplicate cell ids"
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            assert c["outputs"] == [] and c["execution_count"] is None, f"cell {c['id']} has outputs"
    calc_body = CELLS["calculator"].split("\n", 1)[1].strip()
    assert calc_body == (DATASETS / "dataset2/calculator.py").read_text(encoding="utf-8").strip()

    # No network downloads of benchmark items and no benchmark paths anywhere in notebook code.
    code = "\n".join(CELLS.values())
    for forbidden in ("urllib", "items.jsonl", "track_b/items", "calc_test/", "answer_numeric"):
        assert forbidden not in code, f"unexpected reference {forbidden!r} in notebook code"
    ok("notebook clean (no outputs), calculator byte-identical, no benchmark paths")


def make_ns(tmp, name, *, max_new_tokens=None, for_training=False):
    """Execute settings, helpers and dev_eval in a fresh namespace with a temporary Drive."""
    root = Path(tmp) / name
    ns = {"__name__": "nb"}
    exec(CELLS["settings"], ns)
    ns.update(DRIVE_ROOT=root / "drive", DATA_DIR=root / "drive/dataset2_v2",
              RUN_DIR=root / "drive/runs/test_run", LOCAL_DIR=root / "local")
    ns["DATA_DIR"].mkdir(parents=True, exist_ok=True)
    for fname in ("train.jsonl", "dev.jsonl"):
        shutil.copy(DATASETS / "dataset2/out/v2" / fname, ns["DATA_DIR"] / fname)
    ns["CFG"]["fp16"] = False    # fp16 needs CUDA
    if max_new_tokens is not None:
        ns["CFG"]["max_new_tokens"] = max_new_tokens
    if for_training:
        ns["CFG"].update(accumulation_steps=4, total_steps=4, save_every=2, logging_steps=1, warmup_steps=1)
    exec(CELLS["helpers"], ns)
    exec(CELLS["dev_eval"], ns)
    # Never let Trainer pick a Mac GPU
    ns["TrainingArguments"] = partial(ns["TrainingArguments"], use_cpu=True)
    ns["tokenizer"] = AutoTokenizer.from_pretrained(ns["CFG"]["model"], token=False)
    if ns["tokenizer"].pad_token is None:
        ns["tokenizer"].pad_token = ns["tokenizer"].eos_token
    ns["display"] = lambda *a, **k: None
    return ns


def tiny_model(vocab):
    torch.manual_seed(0)
    return Qwen3ForCausalLM(Qwen3Config(
        vocab_size=vocab, hidden_size=32, intermediate_size=64, num_hidden_layers=2,
        num_attention_heads=4, num_key_value_heads=2, head_dim=8, max_position_embeddings=4096))


def check_data():
    import hashlib
    with tempfile.TemporaryDirectory() as tmp:
        ns = make_ns(tmp, "data")
        assert hashlib.sha256(ns["CFG"]["prompt"].encode()).hexdigest() == WITH_CALC_SHA256
        assert hashlib.sha256(json.dumps(ns["CFG"]["examples"], ensure_ascii=False,
                                         separators=(",", ":")).encode()).hexdigest() == EXAMPLES_SHA256
        assert ns["CFG"]["calculator_sha256"] == CALC_SHA256
        assert ns["CFG"]["pilot_size"] // ns["CFG"]["accumulation_steps"] == ns["CFG"]["total_steps"] == 64

        # Run the notebook's real `data` cell verbatim.
        exec(CELLS["data"], ns)
        train, train_rows = ns["train"], ns["train_rows"]
        dev_in, dev_out = ns["dev_in"], ns["dev_out"]
        assert len(train) == len(train_rows) == 512
        assert (len(dev_in), len(dev_out), len(ns["dev_rows"])) == (130, 24, 154)

        held = set(ns["HELD_OUT_TEMPLATES"])
        assert len(held) == 12
        held_meta = {r["template_id"]: r for r in ns["dev_rows"] if r["template_id"] in held}
        assert len(held_meta) == 12 and {r["area"] for r in held_meta.values()} == {
            "banking_insurance", "company", "depreciation", "investment", "loans",
            "pensions", "personal_finance", "securities", "taxes"}
        diffs = {r["difficulty"] for r in held_meta.values()}
        assert diffs == {"easy", "medium", "hard"}
        train_tids = {r["template_id"] for r in train_rows}
        assert len(train_tids) == 65 and not (train_tids & held)

        # Determinism of pilot split (two calls, identical ids in identical order)
        again = ns["build_pilot_split"](ns["train_rows_all"], ns["CFG"]["seed"])
        assert [r["id"] for r in again] == [r["id"] for r in train_rows]

        tok = ns["tokenizer"]
        end_id = tok.convert_tokens_to_ids(ns["CFG"]["end"])

        # Independent check of labels: prompt masked; no calculator result digits learned; end token once.
        def verify_labels(row, enc, examples_flag):
            n_prompt = len(ns["to_ids"](ns["make_prompt"](row["question"], examples_flag)))
            assert enc["labels"][:n_prompt] == [-100] * n_prompt
            assert len(enc["input_ids"]) == len(enc["labels"]) == len(enc["attention_mask"])
            assert len(enc["input_ids"]) <= ns["CFG"]["max_tokens"]
            assert enc["labels"][-1] == end_id and sum(l == end_id for l in enc["labels"]) == 1
            assert tok.decode(enc["input_ids"][n_prompt:]) == row["solution"] + ns["CFG"]["end"]
            learned_text = tok.decode([t for t, l in zip(enc["input_ids"], enc["labels"]) if l != -100])
            assert "<calc>" in learned_text and "</calc>" in learned_text
            for m in ns["CALC"].finditer(row["solution"]):
                val = CALC_MOD.show(CALC_MOD.calculate(m.group(1)))
                assert f"= {val}" not in learned_text, (row["id"], m.group(1), val)

        for i, (row, enc) in enumerate(zip(train_rows, train)):
            verify_labels(row, enc, i % ns["CFG"]["examples_in_prompt"] == 0)
        for row, enc in zip(ns["dev_in_rows"] + ns["dev_out_rows"], dev_in + dev_out):
            verify_labels(row, enc, True)
        ok("encode_row: prompt masked, calculator results masked, exact text round-trip, one end token")

        # Worst-case length over ALL 2,152 training rows with few-shot examples <= max_tokens (3,072).
        longest = max(len(ns["encode_row"](r, examples=True)["input_ids"]) for r in ns["train_rows_all"])
        assert longest <= ns["CFG"]["max_tokens"], longest
        assert longest == 2997, longest
        ok(f"max_tokens={ns['CFG']['max_tokens']} fits every v2 row with examples (longest {longest})")

        # Scorer parses every reference v2 solution to the row's own answer within tolerance.
        all_rows = ns["train_rows_all"] + ns["dev_rows"]
        for r in all_rows:
            assert ns["is_right"](r, {"reply": r["solution"], "finished": True}), (r["id"], r["answer"])
        ok(f"find_number/is_right match the reference answer on all {len(all_rows)} v2 rows")

        # File refusals: missing file, wrong hash, wrong count (with matching patched hash).
        p = ns["DATA_DIR"] / "dev.jsonl"
        good = p.read_bytes()
        p.unlink()
        assert "is missing" in raises(FileNotFoundError, ns["load_rows"], "dev")
        p.write_bytes(good + b"\n")
        assert "SHA-256" in raises(ValueError, ns["load_rows"], "dev")
        one_row_extra = good.decode("utf-8").rstrip("\n") + "\n" + good.decode("utf-8").split("\n")[0] + "\n"
        p.write_text(one_row_extra, encoding="utf-8")
        ns["CFG"]["files"]["dev"]["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
        assert "rows" in raises(ValueError, ns["load_rows"], "dev")
        p.write_bytes(good)
        fresh_ns = make_ns(tmp, "data2")
        assert "dev.jsonl: 154 rows" in capture(lambda: fresh_ns["load_rows"]("dev"))
        ok("missing, corrupted and wrong-row-count files are refused")


def capture(fn):
    import contextlib, io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        out = fn()
    return out if isinstance(out, str) else buf.getvalue() + str(out)


def check_upload_cell():
    """upload_data saves matching-hash files under the right names, skips v1, skips picker when done."""
    with tempfile.TemporaryDirectory() as tmp:
        ns = {"__name__": "nb"}
        exec(CELLS["settings"], ns)
        ns.update(DRIVE_ROOT=Path(tmp) / "drive", DATA_DIR=Path(tmp) / "drive/dataset2_v2")
        calls = []
        fake_uploads = [
            {
                "weird-name (1).jsonl": (DATASETS / "dataset2/out/v2/train.jsonl").read_bytes(),
                "old_v1_copy.jsonl": b'{"wrong": "file"}\n',
                "dev_from_mac.jsonl": (DATASETS / "dataset2/out/v2/dev.jsonl").read_bytes(),
            }
        ]

        class FakeFiles:
            @staticmethod
            def upload():
                calls.append(1)
                return fake_uploads.pop(0)

        fake_google_colab = SimpleNamespace(files=FakeFiles)
        saved_modules = {}
        for mod_name, mod_obj in {"google.colab": fake_google_colab, "google": SimpleNamespace(colab=fake_google_colab)}.items():
            saved_modules[mod_name] = sys.modules.get(mod_name)
            sys.modules[mod_name] = mod_obj
        try:
            out = capture(lambda: exec(CELLS["upload_data"], ns))
            assert len(calls) == 1 and not fake_uploads
            assert (ns["DATA_DIR"] / "train.jsonl").exists() and (ns["DATA_DIR"] / "dev.jsonl").exists()
            assert "train" in out and "SKIPPED" in out
            # Second run: both hashes already OK, picker must NOT open again.
            out2 = capture(lambda: exec(CELLS["upload_data"], ns))
            assert len(calls) == 1 and "already on Drive" in out2

            # Only one file valid in picker -> other still missing -> clear FileNotFoundError, wrong file not saved.
            (ns["DATA_DIR"] / "dev.jsonl").unlink()
            fake_uploads.append({"train.jsonl": (DATASETS / "dataset2/out/v2/train.jsonl").read_bytes()})
            assert "['dev']" in raises(FileNotFoundError, lambda: exec(CELLS["upload_data"], ns))
            # If files.upload raises (non-colab.google.com frontend), clear FileNotFoundError with manual steps
            def boom_upload():
                raise RuntimeError("widget unsupported")
            FakeFiles.upload = staticmethod(boom_upload)
            (ns["DATA_DIR"] / "train.jsonl").unlink()
            msg = raises(FileNotFoundError, lambda: exec(CELLS["upload_data"], ns))
            assert "drive.google.com" in msg and "widget is unavailable" in msg
        finally:
            for mod_name, prev in saved_modules.items():
                if prev is None:
                    sys.modules.pop(mod_name, None)
                else:
                    sys.modules[mod_name] = prev
        ok("upload_data: hash-based naming, v1/wrong file skipped, skips picker when files verified")


def set_up_training_ns(tmp, name):
    """Small fast namespace with 12 short real rows (8 -> steps of 4 at accumulation 4? use accum 4)."""
    ns = make_ns(tmp, name, for_training=True)
    ns["CFG"]["accumulation_steps"] = 4
    rows = sorted(ns["load_rows"]("train"), key=lambda r: len(r["solution"]))[:12]
    # Re-encode without few-shot examples so CPU forward passes are short; config.json unaffected.
    ns["train_rows"] = rows
    ns["train"] = [ns["encode_row"](r, examples=False) for r in rows]
    ns["dev_in_rows"] = rows[:4]
    ns["dev_out_rows"] = rows[4:8]
    ns["dev_in"] = [ns["encode_row"](r, examples=False) for r in ns["dev_in_rows"]]
    ns["dev_out"] = [ns["encode_row"](r, examples=False) for r in ns["dev_out_rows"]]
    ns["model"] = ns["prepare_base"](tiny_model(len(ns["tokenizer"])))
    ns["fresh_adapter"]()
    return ns


def adapter_tensor_map(ns, step):
    return ns["load_file"](ns["RUN_DIR"] / f"adapters/step_{step:04d}/adapter_model.safetensors")


def same(a, b):
    return a.keys() == b.keys() and all(torch.equal(a[k], b[k]) for k in a)


def check_training():
    with tempfile.TemporaryDirectory() as tmp:
        # 1. HF Trainer's loss equals manual masked cross-entropy (only non -100 labels count).
        ns = set_up_training_ns(tmp, "loss")
        ex = ns["train"][0]
        ids = torch.tensor([ex["input_ids"]])
        labels = torch.tensor([ex["labels"]])
        with torch.no_grad():
            logits = ns["model"](input_ids=ids, attention_mask=torch.ones_like(ids)).logits[0, :-1].float()
        manual = torch.nn.functional.cross_entropy(
            logits.reshape(-1, logits.shape[-1]), labels[0, 1:].reshape(-1), ignore_index=-100)
        ns["model"].eval()
        hf_loss = ns["model"](input_ids=ids, attention_mask=torch.ones_like(ids), labels=labels).loss
        assert abs(hf_loss.item() - manual.item()) < 1e-4, (hf_loss.item(), manual.item())
        ok("HF Trainer label loss == masked cross-entropy over model-written tokens only")

        # 2. One go vs blocks across fresh sessions -> bit-identical adapters; adapters never pruned.
        one = set_up_training_ns(tmp, "one")
        one["train_until"](3)

        blocks = set_up_training_ns(tmp, "blocks")
        blocks["train_until"](1)
        blocks = set_up_training_ns(tmp, "blocks")
        blocks["train_until"](2)
        blocks = set_up_training_ns(tmp, "blocks")
        blocks["train_until"](3)
        run = blocks["RUN_DIR"]
        assert same(adapter_tensor_map(one, 3), adapter_tensor_map(blocks, 3))
        assert sorted(p.name for p in (run / "adapters").iterdir()) == [
            "step_0001", "step_0002", "step_0003"]
        assert [s for s, _ in blocks["complete_checkpoints"]()] == [2, 3]  # checkpoints/ pruned to last 2
        log = blocks["read_log"]()
        assert list(log["step"]) == [1, 2, 3] and log.notna().all().all()
        ok("blocks 1 -> 2 -> 3 across fresh sessions == one go to 3 (bit-identical); all adapters kept")

        # 3. Idempotence
        def state():
            return {p: p.stat().st_mtime_ns for p in run.rglob("*") if p.is_file()}
        before = state()
        blocks["train_until"](3)
        blocks["train_until"](1)
        assert state() == before
        ok("re-running finished or smaller blocks does nothing")

        # 4. Changed settings refused
        blocks["CFG"]["learning_rate"] = 2e-4
        assert "learning_rate" in raises(ValueError, blocks["train_until"], 4)
        blocks["CFG"]["learning_rate"] = 1e-4
        assert state() == before
        ok("changed CFG refused and nothing written")

        # 5. Guard: cannot exceed total_steps
        assert "fixed at" in raises(ValueError, blocks["train_until"], 99)
        ok("train_until refuses targets above total_steps")

        # 6. Missing dev loss recovered identically
        text = (run / "log.csv").read_text(encoding="utf-8")
        (run / "log.csv").write_text("".join(text.splitlines(True)[:-1]), encoding="utf-8")
        blocks["train_until"](3)
        assert (run / "log.csv").read_text(encoding="utf-8") == text
        ok("missing last dev-loss row recovered identically")

        # 7. Checkpoint without COMPLETE retrained from previous checkpoint to identical weights
        saved3 = adapter_tensor_map(blocks, 3)
        (run / "checkpoints/checkpoint-3/COMPLETE").unlink()
        assert blocks["complete_checkpoints"]()[-1][0] == 2
        (run / "log.csv").write_text("".join(text.splitlines(True)[:-1]), encoding="utf-8")
        blocks["train_until"](3)
        assert same(saved3, adapter_tensor_map(blocks, 3))
        ok("checkpoint missing COMPLETE ignored and retrained identically")

        # 8. NaN loss stops training and saves nothing
        broken = ns["prepare_base"](tiny_model(len(ns["tokenizer"])))
        broken.lm_head.weight.data[0, 0] = float("nan")
        blocks["model"] = broken
        assert "Loss is nan" in raises(FloatingPointError, blocks["train_until"], 4)
        assert blocks["complete_checkpoints"]()[-1][0] == 3
        ok("NaN loss stops training without saving a checkpoint")


class ScriptedModel:
    """Deterministic CPU stand-in for answer_batch: emits preset token ids per row, one per call."""

    def __init__(self, seqs, vocab_size, end_id):
        self.seqs = seqs
        self.end_id = end_id
        self.device = torch.device("cpu")
        self.step = 0
        self.vocab_size = vocab_size

    def eval(self):
        return self

    def __call__(self, input_ids=None, **kwargs):
        n = input_ids.shape[0]
        logits = torch.full((n, 1, self.vocab_size), -10.0)
        for i in range(n):
            tok = self.seqs[i][self.step] if self.step < len(self.seqs[i]) else self.end_id
            logits[i, 0, tok] = 10.0
        self.step += 1
        return SimpleNamespace(cache=self.step, logits=logits)


def check_dev():
    with tempfile.TemporaryDirectory() as tmp:
        ns = make_ns(tmp, "dev", max_new_tokens=64)
        tok = ns["tokenizer"]
        end_id = tok.convert_tokens_to_ids(ns["CFG"]["end"])

        # finish_tag unit checks: exact insertion tokens, QАТЕ on error, None otherwise.
        base_ids = ns["to_ids"]("<calc>(1200+1332)/2</calc")
        gt_tok = ns["to_ids"](">")[0]
        tag = ns["finish_tag"](base_ids, gt_tok)
        assert tag is not None and tag[0] == "(1200+1332)/2" and tag[1] == "1266", tag
        assert tok.decode(base_ids + tag[2]) == "<calc>(1200+1332)/2</calc> = 1266"
        bad = ns["finish_tag"](ns["to_ids"]("<calc>1/0</calc"), gt_tok)
        assert bad is not None and bad[1] == "ҚАТЕ"
        assert ns["finish_tag"](base_ids, tok.convert_tokens_to_ids("5")) is None
        ok("finish_tag: inserts calculator value, ҚАТЕ on bad expression, None when not closing tag")

        # Scripted batched generation through the REAL answer_batch loop: calculator values replace text.
        scripts = [
            "<calc>(1200+1332)/2</calc>\n\nЖауабы: 1266 млрд теңге",
            "<calc>1/0</calc>\n\nЖауабы: 0",
        ]
        seqs = [ns["to_ids"](s) + [end_id] for s in scripts]
        ns["model"] = ScriptedModel(seqs, len(tok), end_id)
        replies = ns["answer_batch"](["p1", "p2"], True)
        r0, r1 = replies
        assert "<calc>(1200+1332)/2</calc> = 1266" in r0["reply"], r0
        assert r0["calls"] == [("(1200+1332)/2", "1266")] and r0["finished"]
        assert ns["is_right"]({"answer": 1266.0, "tolerance": 0.01}, r0)
        assert r1["calls"] == [("1/0", "ҚАТЕ")] and "ҚАТЕ" in r1["reply"]
        ok("answer_batch: real loop inserts calculator result (not model's digits) and logs ҚАТЕ calls")

        # Real tiny Qwen3 model + PEFT adapter: dev_answer caching, torn-line repair, adapter steps,
        # disable_adapter for raw, and pilot_results summary.
        ns2 = make_ns(tmp, "dev2", max_new_tokens=12)
        rows_all = ns2["load_rows"]("train")
        ns2["dev_rows"] = sorted(rows_all[:10] + rows_all[20:26], key=lambda r: r["id"])
        # Give dev_rows template ids split across held-in/out predicates via dev_in/dev_out templates
        held = set(ns2["CFG"]["held_out_templates"])
        dev_in_pool = [r for r in rows_all if r["template_id"] not in held][:10]
        dev_out_pool = [r for r in rows_all if r["template_id"] in held][:6]
        ns2["dev_rows"] = sorted(dev_in_pool + dev_out_pool, key=lambda r: r["id"])
        short_train = sorted(rows_all, key=lambda r: len(r["solution"]))[:8]
        ns2["train"] = [ns2["encode_row"](r, examples=False) for r in short_train]
        ns2["CFG"]["accumulation_steps"] = 4
        ns2["dev_in"] = [ns2["encode_row"](r, examples=False) for r in dev_in_pool[:3]]
        ns2["dev_out"] = [ns2["encode_row"](r, examples=False) for r in dev_out_pool[:2]]
        ns2["model"] = ns2["prepare_base"](tiny_model(len(tok)))
        ns2["fresh_adapter"]()

        ns2["dev_answer"](step=None)    # raw: disable_adapter context on PEFT model
        raw_path = ns2["RUN_DIR"] / "dev_answers/raw.jsonl"
        saved, broken = ns2["read_answers"](raw_path)
        assert not broken and len(saved) == 16
        mtime = raw_path.stat().st_mtime_ns
        ns2["dev_answer"](step=None)    # rerun: all saved, does not touch the file
        assert raw_path.stat().st_mtime_ns == mtime
        # Simulate disconnect cutting the last line
        text = raw_path.read_text(encoding="utf-8")
        raw_path.write_text(text + '{"id": "cut_off_partial"', encoding="utf-8")
        ns2["dev_answer"](step=None)    # rewrites clean and skips complete batches
        saved, broken = ns2["read_answers"](raw_path)
        assert not broken and len(saved) == 16
        ok("dev_answer(raw): disable_adapter runs, resumes cleanly, repairs torn last line")

        ns2["train_until"](2)           # produces adapters/step_0002 on Drive
        ns2["dev_answer"](step=2)
        saved2, _ = ns2["read_answers"](ns2["RUN_DIR"] / "dev_answers/step_0002.jsonl")
        assert len(saved2) == 16
        # pilot_results writes dev_results.json and computes vs_raw comparisons without error
        ns2["pilot_results"]()
        summary_before = (ns2["RUN_DIR"] / "dev_results.json").read_text(encoding="utf-8")

        # OOM-split recovery: simulate OOM whenever a batch has >2 prompts -> safe_answer halves it
        # and finishes all remaining answers; CFG["eval_batch_size"] (and config.json) stay untouched.
        cfg_eval_bs = ns2["CFG"]["eval_batch_size"]
        cfg_json_before = (ns2["RUN_DIR"] / "config.json").read_text(encoding="utf-8")
        real_ab = ns2["answer_batch"]
        def flaky_ab(prompts, calculator):
            if len(prompts) > 2:
                raise torch.cuda.OutOfMemoryError("simulated CUDA OOM")
            return real_ab(prompts, calculator)
        ns2["answer_batch"] = flaky_ab
        raw_before, _ = ns2["read_answers"](ns2["RUN_DIR"] / "dev_answers/raw.jsonl")
        raw_path.unlink()
        ns2["dev_answer"](step=None, batch_size=4)
        raw_after, _ = ns2["read_answers"](raw_path)
        assert len(raw_after) == 16
        assert (ns2["RUN_DIR"] / "config.json").read_text(encoding="utf-8") == cfg_json_before
        assert ns2["CFG"]["eval_batch_size"] == cfg_eval_bs
        assert (ns2["RUN_DIR"] / "dev_results.json").read_text(encoding="utf-8") == summary_before
        ns2["answer_batch"] = real_ab
        summary = json.loads((ns2["RUN_DIR"] / "dev_results.json").read_text(encoding="utf-8"))
        assert set(summary["labels"]) == {"raw", "step_0002"}
        assert any("step_0002 minus raw" in k for k in summary["vs_raw"])
        ok("dev_answer(step) loads saved adapter and pilot_results writes summary + bootstrap CIs; OOM-split retry works")


def check_memorize():
    with tempfile.TemporaryDirectory() as tmp:
        ns = make_ns(tmp, "mem", max_new_tokens=10)
        rows = sorted(ns["load_rows"]("train"), key=lambda r: len(r["solution"]))[:24]
        ns["train_rows"] = rows
        ns["train"] = [ns["encode_row"](r, examples=False) for r in rows]
        ns["CFG"]["accumulation_steps"] = 4
        ns["model"] = ns["prepare_base"](tiny_model(len(ns["tokenizer"])))
        norm = lambda sd: {k.replace("base_model.model.", "").replace(".base_layer", ""): v.clone()
                           for k, v in sd.items() if "lora_" not in k}
        base_before = norm(ns["model"].state_dict())

        ns["memorization_test"](steps=3)

        assert all(not p.any() for n, p in ns["model"].named_parameters() if "lora_B" in n)
        base_after = norm(ns["model"].state_dict())
        assert all(torch.equal(base_before[k], base_after[k]) for k in base_before)
        ok("memorization_test runs cleanly, leaves a fresh zero-init adapter and unchanged base weights")


if __name__ == "__main__":
    torch.set_num_threads(2)
    parts = sys.argv[1:] or ["static", "data", "upload", "train", "dev", "memorize"]
    for part in parts:
        {"static": check_static, "data": check_data, "upload": check_upload_cell,
         "train": check_training, "dev": check_dev, "memorize": check_memorize}[part]()
    print("All checks passed:", ", ".join(parts))
