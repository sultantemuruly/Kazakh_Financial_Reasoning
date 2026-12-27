# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["mlx-lm==0.32.2", "mlx==0.33.0"]
# ///
"""Test 2: can Qwen3-8B learn the calculator format and better methods from ten question types?

    uv run test2_data.py                    # first: the data
    uv run test2.py check                   # token masks and lengths, no model
    uv run test2.py train [examples]        # one pass over the 400 examples: 100 steps of 4
    uv run test2.py answer                  # tuned and raw on the questions, resumable
    uv run test2.py score

In the test, the raw and the tuned model get the same prompt: the calculator version of test 1. In
training only one prompt in four has its two worked examples, because they take most of the time.
"""
import json
import random
import sys
import time

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten, tree_map

from common import CALC, END, OUT, dev_questions, encode_prompt, is_right, load_model, messages, read_jsonl, run

ADAPTER = OUT / "test2_adapter"
RANK, ALPHA, DROPOUT, LEARNING_RATE, WARMUP = 16, 32, 0.05, 1e-4, 10     # as v1, with a shorter warmup
ACCUMULATE, SAVE_EVERY = 4, 25
LORA = {"rank": RANK, "scale": ALPHA / RANK, "dropout": DROPOUT}


def encode(tokenizer, row, examples=True):
    """Token ids, and for each token whether the model has to learn it. Inserted results are not learned.

    The text is cut where answer_batch() cuts it: it rewrites the ">" of </calc> together with the
    result, so training sees the same tokens as answering.
    """
    chat = messages(row["question"], "calc")
    prompt = encode_prompt(tokenizer, chat if examples else chat[-1:])
    ids, learn = list(prompt), [False] * len(prompt)

    def add(text, inserted=False):
        new = tokenizer.encode(text, add_special_tokens=False)
        ids.extend(new)
        if inserted:
            assert tokenizer.decode(new[:1]) == ">", text       # the model writes this token itself
        learn.extend([True] + [False] * (len(new) - 1) if inserted else [True] * len(new))

    rest = row["solution"]
    while m := CALC.search(rest):
        result = rest[m.end():].split(" ", 3)[2].split("\n")[0]
        # A full stop after the result belongs to the sentence
        result = result.rstrip(".")
        inserted = f"> = {result}"
        assert rest[m.end() - 1:].startswith(inserted), rest[m.end():][:40]
        add(rest[:m.end() - 1])
        add(inserted, inserted=True)
        rest = rest[m.end() - 1 + len(inserted):]
    add(rest + END)
    assert tokenizer.decode(ids[len(prompt):]) == row["solution"] + END
    return ids, learn, len(prompt)


def loss_fn(model, ids, learn, start):
    hidden = model.model(ids[None, :-1])[:, start - 1:]     # logits only where there is an answer
    losses = nn.losses.cross_entropy(model.lm_head(hidden).astype(mx.float32), ids[None, start:])
    weights = learn[None, start:]
    return (losses * weights).sum() / weights.sum()


def train(limit=None):
    from mlx_lm.tuner.trainer import grad_checkpoint
    from mlx_lm.tuner.utils import linear_to_lora_layers
    final = ADAPTER / "adapters.safetensors"
    if limit is None and final.exists():
        sys.exit(f"{final} exists. Move it away to train again.")
    mx.random.seed(42)
    model, tokenizer = load_model()
    model.freeze()
    linear_to_lora_layers(model, len(model.layers), LORA)
    model.train()
    grad_checkpoint(model.layers[0])
    mx.set_cache_limit(10**9)
    trained = dict(tree_flatten(model.trainable_parameters()))
    assert trained and all("lora_" in n and "lm_head" not in n for n in trained)
    print(f"{sum(p.size for p in trained.values()) / 1e6:.1f} million trained weights", flush=True)

    rows = read_jsonl(OUT / "test2_train.jsonl")
    random.Random(42).shuffle(rows)
    rows = [encode(tokenizer, r, examples=i % 4 == 0) for i, r in enumerate(rows[:limit])]
    optimizer = optim.AdamW(learning_rate=optim.join_schedules(
        [optim.linear_schedule(LEARNING_RATE / WARMUP, LEARNING_RATE, WARMUP), lambda _: mx.array(LEARNING_RATE)],
        [WARMUP]), weight_decay=0.0)
    step_fn = nn.value_and_grad(model, loss_fn)

    def save(name):
        if limit is None:
            ADAPTER.mkdir(parents=True, exist_ok=True)
            (ADAPTER / "adapter_config.json").write_text(json.dumps(
                {"fine_tune_type": "lora", "num_layers": len(model.layers), "lora_parameters": LORA}))
            mx.save_safetensors(str(ADAPTER / name), dict(tree_flatten(model.trainable_parameters())))

    total, losses, start = None, [], time.time()
    for n, (ids, learn, begin) in enumerate(rows, 1):
        loss, grads = step_fn(model, mx.array(ids), mx.array(learn, dtype=mx.float32), begin)
        total = grads if total is None else tree_map(mx.add, total, grads)
        mx.eval(loss, total)
        losses.append(loss.item())
        if n % ACCUMULATE:
            continue
        total, norm = optim.clip_grad_norm(tree_map(lambda g: g / ACCUMULATE, total), 1.0)
        optimizer.update(model, total)
        mx.eval(model.trainable_parameters(), optimizer.state, norm)
        total, step = None, n // ACCUMULATE
        assert norm.item() < float("inf"), "the gradient is not finite"
        minutes = (time.time() - start) / 60
        if step % 5 == 0 or limit:
            recent = losses[-5 * ACCUMULATE:]
            print(f"step {step} of {len(rows) // ACCUMULATE}: loss {sum(recent) / len(recent):.4f}, {minutes:.1f} min, "
                  f"about {minutes / n * (len(rows) - n):.0f} min left, peak {mx.get_peak_memory() / 1e9:.1f} GB",
                  flush=True)
        if step % SAVE_EVERY == 0:
            save(f"step_{step}.safetensors")
    save("adapters.safetensors")


def answer():
    fresh, dev = read_jsonl(OUT / "test2_fresh.jsonl"), dev_questions()
    assert (ADAPTER / "adapters.safetensors").exists(), "train first"
    for adapter, name, questions in ((ADAPTER, "tuned_fresh", fresh), (None, "raw_fresh", fresh),
                                     (ADAPTER, "tuned_dev", dev)):     # raw on dev is raw_calc.jsonl of test 1
        model, tokenizer = load_model(adapter)
        model.eval()
        run(model, tokenizer, name, questions, "calc", True)
        del model
        mx.clear_cache()


def score():
    trained = {r["template_id"] for r in read_jsonl(OUT / "test2_train.jsonl")}
    dev = dev_questions()
    for title, questions, raw_file, tuned_file in (
            ("Trained types, new numbers", read_jsonl(OUT / "test2_fresh.jsonl"), "raw_fresh", "tuned_fresh"),
            ("Types not in training (dev)", [q for q in dev if q["template_id"] not in trained], "raw_calc", "tuned_dev"),
            ("All dev", dev, "raw_calc", "tuned_dev")):
        raw, tuned = ({r["id"]: r for r in read_jsonl(OUT / f"{f}.jsonl")} for f in (raw_file, tuned_file))
        groups = {}
        for q in questions:
            groups.setdefault(q["template_id"], []).append((is_right(q, raw[q["id"]]), is_right(q, tuned[q["id"]])))
        # Questions of one type are alike, so whole types are resampled
        rng, types, gaps = random.Random(0), list(groups.values()), []
        for _ in range(10000):
            pairs = [p for g in rng.choices(types, k=len(types)) for p in g]
            gaps.append(100 * sum(t - r for r, t in pairs) / len(pairs))
        gaps.sort()
        pairs = [p for g in types for p in g]
        r, t, n = sum(p[0] for p in pairs), sum(p[1] for p in pairs), len(pairs)
        print(f"\n{title}: raw {r} of {n} ({100 * r / n:.1f}%), tuned {t} ({100 * t / n:.1f}%), difference "
              f"{100 * (t - r) / n:+.1f} ({gaps[250]:+.1f} to {gaps[9749]:+.1f}); "
              f"gained {sum(p == (0, 1) for p in pairs)}, lost {sum(p == (1, 0) for p in pairs)}")
        for name, answers in (("raw", raw), ("tuned", tuned)):
            answers = [answers[q["id"]] for q in questions]
            calls = [c for a in answers for c in a["calls"]]
            print(f"  {name}: tag used in {sum(bool(a['calls']) for a in answers)} of {n}, "
                  f"{sum(c[1] == 'ҚАТЕ' for c in calls)} of {len(calls)} calculations rejected, "
                  f"{sum(not a['finished'] for a in answers)} cut off")
        if title.startswith("Trained"):
            for name, g in groups.items():
                print(f"  {name}: raw {sum(p[0] for p in g)}, tuned {sum(p[1] for p in g)} of {len(g)}")


def check():
    from huggingface_hub import snapshot_download
    from common import MODEL, REVISION
    from mlx_lm.utils import load_tokenizer
    from pathlib import Path
    tokenizer = load_tokenizer(Path(snapshot_download(MODEL, revision=REVISION, local_files_only=True)))
    rows = [encode(tokenizer, r) for r in read_jsonl(OUT / "test2_train.jsonl")]
    longest = max(len(r[0]) for r in rows)
    print(f"{len(rows)} examples, longest {longest} tokens, prompt {min(r[2] for r in rows)} to {max(r[2] for r in rows)}, "
          f"{sum(sum(r[1]) for r in rows) / len(rows):.0f} learned and "
          f"{sum(len(r[0]) - r[2] - sum(r[1]) for r in rows) / len(rows):.0f} inserted tokens on average")
    ids, learn, start = rows[0]
    print("".join(f"[{tokenizer.decode([i])}]" if not l else tokenizer.decode([i])
                  for i, l in zip(ids[start:], learn[start:])))


if __name__ == "__main__":
    task = sys.argv[1] if len(sys.argv) > 1 else ""
    if task == "train":
        train(int(sys.argv[2]) if len(sys.argv) > 2 else None)
    elif task in ("answer", "score", "check"):
        globals()[task]()
    else:
        sys.exit(__doc__)
