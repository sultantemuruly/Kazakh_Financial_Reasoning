# v2_steps_graph: LangGraph generator for remaining dataset2 v2 `steps`

Generates the missing **`steps` entries** (calculator-format step templates) for dataset2 v2 templates that are **not yet in `templates_v2_kk.yaml`**. At build time: 48 of 85 dataset2 templates were already converted, 8 are held out on purpose (`v2_types.yaml`), leaving **29** to generate (`85 - 8 = 77` trainable; `77 - 48 = 29`).

**Strict non-interference rule:** this package never edits existing dataset files during runs. It never modifies `benchmark/`, `dataset1/`, v1 data, or existing entries in `templates_v2_kk.yaml`. Graph runs write only to a gitignored run directory (`datasets/dataset2/v2_steps_runs/<run>/`). Merging new `steps` into `templates_v2_kk.yaml` is a **separate, review-gated, explicit step**.

## What it reuses from the existing pipeline

`benchmark/track_a` stays completely untouched. Just like `dataset1/common.py`, `common.py` appends `benchmark/track_a` to `sys.path` and imports:

- `llm.py`: `OpenRouterClient`, `MockClient`, `CallLog` (replay cache, spend sum per run and per template, `SpendStop` hard stop), `structured()` (strict OpenRouter `json_schema` + Pydantic validation + one automatic correction retry on invalid JSON), `CallMeta`, retries and timeouts.
- `schemas.py`: `strict_schema` (inlined refs, all fields required, `additionalProperties: false`).
- `prompts.py`: versioned Markdown `## part` + ```` ```text ```` blocks with `fill()` field checking.
- `tools/terms.py`: style-guide `prompt_section` and `terms_block` parsing.

The graph topology (`graph.py`), `RevisionRequest` loop, `max_attempts` handling, parallel independent critics, SQLite checkpoint resume (`run.py`), `SpendGuard` running-average reserve/outlier guard, and `MockScript` test scenarios mirror `benchmark/track_a`.

## Graph flow

`load_template` → `generate` (writer `StepsDraft`) → `validate` (code, zero LLM calls) → on pass `critic_a` and `critic_b` in parallel → `aggregate` → `save_accepted` / `save_gave_up` (or back to `generate`).

- **Clean inputs:** `specs.non_prose_spec()` gives the writer only variable ranges, derived formulas, sample constraints, Python solver source (+ used helpers), solver step names, constants and answer unit/rounding. v1 `wordings`, `given` and `steps` strings are **never** placed in writer prompts.
- **Code validation before critics (`validation.py`):**
  - Renders **all 30 fills** through `generate_v2.convert()` (which runs `check_solution`).
  - Runs `style.py` requiring **0 errors and 0 warnings** (same bar as `tests/test_dataset2_v2.py`).
  - Enforces number provenance inside `<calc>` (same rule as `test_dataset2_v2.py`), ≤1 `[[...]]` slot per step, globally unique slot names, prose placeholders restricted to real variable/constant names (prior slot results only usable inside later slots).
  - Special `irr(...)` check: argument commas must be followed by a space (`irr(a, b, c)`); a comma touching a digit fails as a decimal comma. Expression length kept well under the calculator's 400-character cap.
  - AST-validates every `when` condition (params, `s_<solver step>`, `ans`, safe arithmetic/comparison ops only) and requires each condition to be true on some fills and false on others (no dead or redundant branches).
  - Enforces **forbidden-type markers** from all 8 `held_out` and all 20 `new_test` entries in `v2_types.yaml` (exact `tests/test_v2_types.py::forbidden_in` logic over `template_id`, `solver` and `question + "\n" + solution`). Writer feedback names only the forbidden type ID, never marker terms.
  - Optional Track B leak check via `dataset2/leak_check.py`'s `TrackBIndex` (shared non-boilerplate 8-grams or char 6-gram Jaccard ≥ 0.30). Leak errors fed back to the writer contain **scores and counts only, never benchmark n-grams or text**.
  - **10-significant-digit rounding ties (`LEFT_OUT`):** rows whose `convert()` raises `does not round to` are excluded from writer retry feedback **only** when they are `split == "train"`, their last `<calc>` result is within relative error `1e-7` of `v1.solve()`'s unrounded answer, and the rounded value differs from the v1 answer by at most one unit of the last required digit. Hard cap: **at most 3** such excluded rows per template (more fails validation as a formula/scale error). Accumulated fills are passed via `allow_left_out` on retries, recorded on `AcceptedSteps.left_out_fills`, and re-verified at merge time (`merge.py` passes `rec.left_out_fills` and checks `v2gen.LEFT_OUT` membership/exactness before Phase 4 adds verified tuples to `generate_v2.LEFT_OUT`).
  - Failed code checks loop straight back to the writer without paying for critic calls.
- **Critic reviews (2 calls per critic per attempt):** each critic first blind-solves a small deterministic set of rendered fills (default ~5–7, covering parameter extremes and both sides of every `when` branch) in **one batched call**, then reviews the rendered items, step templates, Python answers and its own blind answers in **one review call**.
  - **Blind mismatches with fixed v1 questions:** v1 question text is fixed, so a critic's blind-solve prompt is identical across attempts and `CallLog` replays identical requests. Therefore a blind mismatch is not used as an automatic retry trigger (which could loop forever). Instead:
    - code records `blind_mismatches` on the critique and on `AcceptedSteps`;
    - the review prompt explicitly notes the mismatch and asks the critic to judge whether its own blind arithmetic slipped (steps can still pass) or whether the question's method is genuinely ambiguous (`AMBIGUOUS_METHOD` ERROR);
    - **every accepted template with `blind_mismatches` gets priority attention in the independent per-item review below**.
- **Acceptance rule (`aggregate`):** accept iff no merged `ERROR` issues and both verdicts `pass`; both `template_unusable` → `gave_up`; otherwise revise up to `max_attempts` (default 3). Writer feedback strips critic identities and model names.

## Models (Option A)

Configured in `config.yaml` with pinned upstream providers (`allow_fallbacks: false`, `require_parameters: true`, `data_collection: deny`):

| Role | Default model | Open-weight license | Reasoning & token behavior |
|---|---|---|---|
| Writer | `qwen/qwen3-235b-a22b-2507` on `deepinfra/fp8` | Apache-2.0 | Non-thinking (zero reasoning tokens) |
| Critic A | `deepseek/deepseek-v3.2` on `deepinfra/fp4` | MIT | `reasoning: {enabled: false}` |
| Critic B (default) | `mistralai/mistral-large-2512` on `mistral/zdr` | Apache-2.0 | Non-thinking; official Mistral ZDR endpoint |

Critic B bake-off challenger (`--critic-b r1`): `deepseek/deepseek-r1-0528` on `deepinfra/fp4` (MIT), with `reasoning: {max_tokens: 2500}` and `max_tokens: 6000` so reasoning cannot starve the JSON output.

### Measured critic B choice and final prompt set (2026-12-31)

- **Chosen critic B for main runs: `r1` (`deepseek/deepseek-r1-0528`), passed explicitly via `--critic-b r1`.**
- **Final prompt versions:** writer `steps_gen_v3`, critic blind `steps_critic_blind_v1`, critic review `steps_critic_review_v5` (`config.yaml` defaults pin these). Critic B choice is CLI-selected (`--critic-b r1`) so `critic_b_default` in config stays unchanged for config unit tests.
- **Structured-output finding (`analysis_en`):** on DeepInfra, strict `json_schema` decoding suppressed R1's `reasoning` channel (`reasoning_tokens: 0`, ~35-token immediate `pass` verdicts). Requiring an English per-step prose-vs-`<calc>` scratchpad field `analysis_en` FIRST in `ReviewOutput` (`analysis_en, scores, issues, verdict` field order, instead of Track A's `verdict`-first order) gave non-reasoning-mode critics a visible reasoning trace. `steps_critic_review_v5` explicitly tells critics `<calc>`/Python agreement never excuses contradictory Kazakh prose.
- **Planted-flaw bake-off summary (identical cases from `pilot-v3-mistral`: 12 clean + 12 flawed code-invisible items, review-only calls with controlled blind answers, no blind LLM calls):**
  - Round 1 (`v3` prompt, flaws appended as trailing sentences after `<calc>`): Mistral recall 50.0% / FR 0%; R1 recall 16.7% / FR 0% (R1 ~35-token non-reasoning answers).
  - Round 2 (method-instruction flaws before `<calc>`, `v4` prompt + `issues` before `verdict`): Mistral recall 25.0% / FR 0%; R1 recall 16.7% / FR 8.3% — critics deferred to matching `<calc>`+Python answer over wrong Kazakh prose.
  - Round 3 (`analysis_en` scratchpad + `v5` prompt, method-instruction flaws): **R1 recall 100% (12/12), false-reject 0% (0/12)**, 131,622 prompt / 17,544 completion tokens, **$0.0869** cost. Mistral on identical setup: recall **66.7% (8/12)**, false-reject **0% (0/12)**, 129,876 prompt / 18,383 completion tokens, **$0.0668** cost. R1's per-flaw-type recall on round 3 was 100% for every flaw code (formula, method, sign, ratio/percent, term/unit, unnatural Kazakh).
  - `steps_critic_review_v6` (stricter prose-only extraction) was drafted offline after round 3 but was **not** needed and is unused in production, keeping production `v5` identical to the measured 100%/0% configuration.
- **Writer prompt `steps_gen_v3` pilot result (`pilot-v3-mistral`):** 6/6 pilot templates accepted (3 on attempt 1, 3 on attempt 2), 0 gave up, $0.0622 total spend — compared to 1/6 acceptance under both `v1` pilots (writer kept spaces in slot arithmetic and lacked provenance/label guidance in v1).

No Anthropic, Google or OpenAI model IDs are used anywhere in this pipeline's writer or critic roles. Prompt instructions are in English; all generated step prose is Kazakh. Internal rationales, issue explanations and suggestions are in English so critic prose never enters dataset text.

## Spend safety (built for a small balance)

- Config defaults: `max_spend_usd: 1.0`, `hard_stop_margin_usd: 0.05` (5-cent margin, not Track A's $0.30), `template_reserve_usd: 0.05`, `min_balance_usd: 0.75`.
- In paid mode (`not --mock`), `run.py` queries OpenRouter credits **before building any client**, refuses to run if balance ≤ reserve floor, and automatically lowers `--max-spend` so `balance − min_balance` is never exceeded.
- Calls are sequential across templates (never parallel templates competing against the same budget), and `CallLog` replay cache means resumed runs never pay again for identical requests.
- Set `LANGSMITH_TRACING=false` by default in `common.py` so prompts are never traced externally without explicit opt-in.

## Clean-room and benchmark rules for running later

1. Run data generation and merging **only from a fresh session that has never opened `eval/calc_test/`** and has not opened saved benchmark answers. (Pipeline code here never reads `eval/calc_test/`.)
2. The only permitted contact with `eval/calc_test/` is the owner-approved leak-check script **without `--show`**, from `datasets/`:
   From repo root:
   ```bash
   uv run --project datasets python eval/calc_test/check_leaks.py --rows <v2 file>.jsonl
   ```
   Never run its `build.py` or its tests (they can print questions). If it flags an item, reword **training** steps, never the test.
3. Paid LLM calls require **explicit owner approval** and a `--max-spend` cap. All model calls go to OpenRouter APIs (no local model weights, no GPU needed on the Mac).
4. Do **not** commit local notebook outputs or generated run folders (`v2_steps_runs/` is gitignored).

## Commands (to run later — none of these pipeline runs were executed at build time)

From `datasets/`:

```bash
# Offline unit tests (already run and passing before push)
uv run pytest tests/test_v2_steps_graph.py -q

# Dry-run token/cost estimate (no network, no client created)
uv run python dataset2/v2_steps_graph/run.py --run est-pilot --pilot --dry-run
uv run python dataset2/v2_steps_graph/run.py --run est-full --dry-run

# Offline mock smoke test (uses fake LLM, writes only to gitignored run dir; never mergeable)
uv run python dataset2/v2_steps_graph/run.py --run mock-smoke --only quick_ratio,irr_flows --mock --max-spend 0.5

# Pilot bake-off: SAME 6 pilot templates, two critic-B choices in separate run dirs.
# Owner approval required; run sequentially with live balance check after each.
uv run python dataset2/v2_steps_graph/run.py --run pilot-mistral --pilot --critic-b mistral --max-spend 0.60 --hard-stop 0.65
uv run python dataset2/v2_steps_graph/run.py --run pilot-r1 --pilot --critic-b r1 --max-spend 0.80 --hard-stop 0.85

# Planted-flaw review-only critic bake-off: strict hard cap <= $0.40 (owner approval required).
# Full remaining 29 (only after pilot/bake-off and owner budget check; conservative caps preserving >= $1.00 balance)
uv run python dataset2/v2_steps_graph/run.py --run v2-steps-main --critic-b <winner> --max-spend 1.50 --hard-stop 1.55
```

The 6 pilot templates (`PILOT_IDS` in `specs.py`): `quick_ratio` (easy non-% ratio), `bank_capital_adequacy` (easy % ratio), `irr_flows` (`irr`), `npv_flows_5y` (5 discounted flows under the expression-length limit), `npl_and_coverage` (linked % steps), `cash_conversion_cycle` (hard multi-step chain).

For the critic bake-off, also run planted-flaw checks on the pilot drafts before full runs (Track A's lesson: cheap critics can be too lenient). Build flawed variants of accepted pilot step drafts (wrong formula, wrong sign text, ratio stated as percent, contradictory step claim) and call each candidate critic configuration on clean vs flawed copies, measuring catch rate and false-reject rate. Do not run a full 29 batch until chosen critics catch ~80%+ of planted method flaws and false-reject few clean ones.

## Independent per-item review and merge

After pipeline runs:

1. Produce a review file (e.g. `review.jsonl`, kept outside Git or in a review dir of your choice) with one JSON object per reviewed template: `{"template_id": "...", "decision": "accept"}` (or `"reject"` with notes). Every item from the 29 templates (~870 rendered rows) must be reviewed; any template with `blind_mismatches`, `warnings`, or `reject` notes is revisited before approval.
2. Reviewer rejections or step-level problems can be sent back through a new pipeline run for those IDs (writer revision prompts in a fresh run or curator-guided `--only` run), never by silently patching existing dataset files.
3. Run `merge.py` (dry check first, then `--write` once verified):
   ```bash
   uv run python dataset2/v2_steps_graph/merge.py \
     --input dataset2/v2_steps_runs/<run>/accepted_steps.jsonl \
     --review-file <path>/review.jsonl
   # then add --write after reviewing the dry-check summary
   ```
   Merge guarantees enforced in code and tests:
   - refuses `mock` provenance;
   - refuses any template already in `templates_v2_kk.yaml` (the original 48 can never be overwritten);
   - refuses held-out and new-test types;
   - requires an explicit `"accept"` review decision for every merged template;
   - re-runs deterministic validation on every incoming `steps` list at merge time;
   - appends new YAML entries as text at the end of the file so the **original file bytes remain an exact prefix** and the existing 48 render byte-identical rows.

Then, only with owner approval to build v2 data, run `dataset2/generate_v2.py`, `leak_check.py` and `pytest` and record v2 hashes/reports separately from v1.

## Known tricky templates among the 29

- **`discounted_payback`** asks for an integer payback year (`round: 0`, `round_sentence: false`), and `generate_v2.check_solution` requires the **last `<calc>` result** to round directly to that integer year. Because calculator expressions have no `if`/`min`/`max` and solver step values like `s_y` are not substituted inside `<calc>` slots, some templates like this may legitimately end in `gave_up` rather than passing. That is intentional: the pipeline stops safely and reports it for the owner to decide (never patches `generate_v2.py` or silently drops rows).
- **`bond_accrued_coupon`** uses 30/360 days, but `d1` and `d2` are both bounded at `1..28` (`< 30`), so the solver's day count reduces to `(m2 − m1)*30 + (d2 − d1)` on every fill. Numeric `vars_spec` ranges in the prompt let the writer see this without reading v1 prose.
