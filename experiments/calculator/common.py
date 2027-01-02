"""Shared by the tests: model loading, prompts, answering with the calculator, scoring."""
import json
import random
import re
from pathlib import Path

import mlx.core as mx
from mlx_lm import load
from mlx_lm.generate import BatchGenerator
from mlx_lm.models.cache import trim_prompt_cache

from calculator import CalcError, calculate, show

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = HERE / "out"
MODEL, REVISION = "mlx-community/Qwen3-8B-4bit", "545dc4251c05440727734bcd94334791f6ab0192"
END = "<|im_end|>"
MAX_NEW_TOKENS = 1536    # as in eval_t4.ipynb
CALC = re.compile(r"<calc>((?:(?!<calc>).)*?)</calc>", re.S)

# The prompt and the scoring are the ones of the benchmark test, read from its notebook
CELLS = {c["id"]: "".join(c["source"]) for c in
         json.loads((REPO / "eval/eval_t4.ipynb").read_text(encoding="utf-8"))["cells"]}
_ns = {"re": re}
exec(CELLS["settings"], _ns)
_helpers = CELLS["helpers"]
exec(_helpers[_helpers.index("LABEL = re"):_helpers.index("def find_letter")], _ns)
PLAIN, find_number = _ns["PROMPTS"]["B"], _ns["find_number"]

WITH_CALC = PLAIN + """

Есептеулерді өзіңіз орындамаңыз. Әр өрнекті сандармен <calc> және </calc> арасына жазыңыз, ал калькулятор нәтижесін өзі қосады. Калькулятор мыналарды түсінеді: + - * / ^ ( ), ln(x), сондай-ақ irr(-инвестиция, ағын1, ағын2, ...) – ішкі кірістілік нормасы пайызбен. Ондық бөлшекті нүктемен жазыңыз."""


def calc(text):
    return f"<calc>{text}</calc> = {show(calculate(text))}"


# Two worked examples. They show the format on everyday problems, not on finance questions.
EXAMPLES = [
    ("Қоймада 1 250 қап ұн болды. Оның 36%-ы сатылды, ал қалғаны 8 дүкенге тең бөлінді. Әр дүкенге неше қап ұн "
     "тиді? Жауапты бүтін санға дейін дөңгелектеңіз.",
     f"1-қадам. Сатылған ұн: {calc('1250*36/100')} қап.\n2-қадам. Қалған ұн: {calc('1250-450')} қап.\n"
     f"3-қадам. Әр дүкенге тигені: {calc('800/8')} қап.\n\nЖауабы: 100 қап"),
    ("Қалада 240 000 адам тұрады. Халық саны жыл сайын 2,5%-ға өседі. 9 жылдан кейін қалада қанша адам болады? "
     "Жауапты бүтін санға дейін дөңгелектеңіз.",
     f"1-қадам. 9 жылдағы өсу коэффициенті: {calc('(1+2.5/100)^9')}.\n"
     f"2-қадам. Халық саны: {calc('240000*' + show(calculate('(1+2.5/100)^9')))} адам.\n\n"
     f"Жауабы: {round(calculate('240000*(1+2.5/100)^9'))} адам"),
]


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").split("\n") if line]


def dev_questions():
    """All 170 dataset2 dev questions, shuffled so that a half-finished score is a fair preview."""
    rows = read_jsonl(REPO / "datasets/dataset2/out/dev.jsonl")
    random.Random(42).shuffle(rows)
    return rows


def messages(question, arm):
    if arm == "plain":
        return [{"role": "user", "content": PLAIN.format(question=question)}]
    chat = []
    for q, a in EXAMPLES:
        chat += [{"role": "user", "content": WITH_CALC.format(question=q)}, {"role": "assistant", "content": a}]
    return chat + [{"role": "user", "content": WITH_CALC.format(question=question)}]


def load_model(adapter=None):
    from huggingface_hub import snapshot_download
    path = snapshot_download(MODEL, revision=REVISION, local_files_only=True)
    return load(path, adapter_path=str(adapter) if adapter else None)


def encode_prompt(tokenizer, chat):
    text = tokenizer.apply_chat_template(chat, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    return tokenizer.encode(text, add_special_tokens=False)


def keep_result(tokenizer):
    """Stops the model from adding digits to an inserted result, such as 370 -> 370.2202."""
    digits = mx.array([tokenizer.convert_tokens_to_ids(d) for d in "0123456789"])
    points = [tokenizer.convert_tokens_to_ids(p) for p in ".,"]
    calls = 0

    def processor(tokens, logits):
        nonlocal calls
        calls += 1
        if calls > 2:
            return logits
        blocked = mx.array(logits)
        blocked[..., digits] = -mx.inf
        if calls == 1:
            return blocked
        after_point = (tokens[-1] == points[0]) | (tokens[-1] == points[1])
        return mx.where(after_point, blocked, logits)
    return processor


def answer_batch(model, tokenizer, chats, calculator, max_tokens=MAX_NEW_TOKENS):
    """Greedy answers. With the calculator, each finished <calc>...</calc> gets its computed result."""
    end = tokenizer.convert_tokens_to_ids(END)
    generator = BatchGenerator(model, stop_tokens=[[end]], completion_batch_size=len(chats), prefill_step_size=512,
                               prefill_batch_size=len(chats))
    uids = generator.insert([encode_prompt(tokenizer, c) for c in chats], [max_tokens] * len(chats))
    where = {uid: i for i, uid in enumerate(uids)}
    ids = [[] for _ in chats]
    done = [None] * len(chats)
    calls = [[] for _ in chats]
    while None in done:
        for r in generator.next_generated():
            i = where[r.uid]
            if r.finish_reason == "stop":
                done[i] = True
                continue
            ids[i].append(r.token)
            if r.finish_reason == "length" or len(ids[i]) >= max_tokens:
                done[i] = False
                if r.finish_reason is None:
                    generator.remove([r.uid])
                continue
            # Only a token with ">" can finish the tag
            if not calculator or ">" not in tokenizer.decode([r.token]):
                continue
            text = tokenizer.decode(ids[i])
            cut = text.rfind("</calc>")
            if cut < 0 or "</calc>" in tokenizer.decode(ids[i][:-1])[cut:]:
                continue
            found = CALC.findall(text[:cut + 7])
            if not found or not text[:cut + 7].endswith(f"<calc>{found[-1]}</calc>"):
                continue
            try:
                result = show(calculate(found[-1]))
            except CalcError:
                result = "ҚАТЕ"
            calls[i].append([found[-1], result])
            cache, _ = generator.remove([r.uid], return_prompt_caches=True)[r.uid]
            trim_prompt_cache(cache, 1)     # the last token may hold more than ">", so it is written again
            ids[i].pop()
            rest = (text[:cut + 7] + " = " + result)[len(tokenizer.decode(ids[i])):]
            new = tokenizer.encode(rest, add_special_tokens=False)
            ids[i] += new
            if len(ids[i]) >= max_tokens:
                done[i] = False
                continue
            [uid] = generator.insert([new], [max_tokens - len(ids[i])], caches=[cache],
                                     logits_processors=[[keep_result(tokenizer)]])
            where[uid] = i
    generator.close()
    return [{"reply": tokenizer.decode(t).strip(), "finished": f, "calls": c} for t, f, c in zip(ids, done, calls)]


def run(model, tokenizer, name, questions, arm, calculator, size=4):
    """Answer all questions and save after every batch. Saved ones are skipped."""
    import time
    mx.set_cache_limit(10**9)       # leave memory for the rest of the Mac
    OUT.mkdir(exist_ok=True)
    path = OUT / f"{name}.jsonl"
    saved = {r["id"]: r for r in read_jsonl(path)} if path.exists() else {}
    batches = [questions[i:i + size] for i in range(0, len(questions), size)]
    todo = [b for b in batches if not all(q["id"] in saved for q in b)]
    start = time.time()
    for n, batch in enumerate(todo, 1):
        replies = answer_batch(model, tokenizer, [messages(q["question"], arm) for q in batch], calculator)
        with open(path, "a", encoding="utf-8") as f:
            for q, r in zip(batch, replies):
                saved[q["id"]] = {"id": q["id"], **r}
                f.write(json.dumps(saved[q["id"]], ensure_ascii=False) + "\n")
        mx.clear_cache()
        minutes = (time.time() - start) / 60
        right = sum(is_right(q, saved[q["id"]]) for q in questions if q["id"] in saved)
        print(f"{name}: {right} of {len(saved)} right, {minutes:.1f} min, about "
              f"{minutes / n * (len(todo) - n):.0f} min left, peak {mx.get_peak_memory() / 1e9:.1f} GB", flush=True)
    return saved


def is_right(question, row):
    found = find_number(row["reply"], row["finished"])
    return found is not None and abs(found - question["answer"]) <= question["tolerance"] + 1e-9
