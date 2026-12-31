# dataset2 v2 build report (calculator `<calc>` steps for all 77 trainable templates)

## 1. Build identity and commands

- **Date:** 2026-12-31.
- **Build commit (code + merged templates):** `316eaeca8031a6ad6dd51880ac400107860c8fda` (branch `training-t4-notebook`, PR #7; report/status commit immediately follows it).
- **Seeds:** v1/v2 template generation seed `20261218` (`dataset2/generate.py: SEED`, used by `generate_v2.py` unchanged); LangGraph pipeline config seed `20261229` (`v2_steps_graph/config.yaml`).
- **Build command** (run from `datasets/`, cwd `.../repo/datasets`):
  ```bash
  uv run python dataset2/generate_v2.py
  ```
  Output: `{'dataset2_v2.jsonl': 2306, 'train.jsonl': 2152, 'dev.jsonl': 154} -> dataset2/out/v2`.
- **Merge command** (run from `datasets/`, dry-run first then `--write`):
  ```bash
  uv run python dataset2/v2_steps_graph/merge.py \
    --input dataset2/v2_steps_runs/selected_candidates_29.jsonl \
    --review-file dataset2/v2_steps_runs/review_packets/final_combined/review.jsonl
  # then identical command with --write
  ```

## 2. Template and row counts

- `dataset2/templates_v2_kk.yaml` now contains **77 templates**: the **48 pre-existing** calculator templates (untouched, byte-prefix preserved) plus **29 newly merged** templates appended at the end via `merge.py` after 100% per-item review acceptance.
- **Held out on purpose (not converted, excluded by `generate_v2.load_steps`):** **8 held-out types** from `v2_types.yaml` (`held_out`: `fx_round_trip_loss`, `cost_to_income`, `bond_current_yield`, `pe_and_dividend_yield`, `eps_and_payout`, `wacc`, `sum_of_years_dep`, `property_tax_avg_value`) plus all **20 `new_test`** types from `v2_types.yaml` (`forbidden_type_ids` and `v2_types.yaml` markers checked at validation, merge and build). `77 trainable + 8 held out = 85` v1 templates.
- **`LEFT_OUT` tuples:** unchanged — **only the original 4** (`generate_v2.py` was not modified):
  - `("pension_fv_monthly", 7)`, `("pension_fv_with_balance", 8)`, `("pension_fv_with_balance", 10)`, `("present_value_goal", 27)`.
  - All 4 are train-split rows with a 10-significant-digit display rounding tie (`<calc>` last result differs from the v1 answer by 1 tenge after 10-digit calculator rounding).
  - **New `LEFT_OUT` additions from the 29 new templates: 0** — every accepted candidate had `left_out_fills: []` and validated 30/30 fills through `check_solution`. `test_only_the_listed_rows_are_left_out` (exact-set equality + real failure check) passes.
- **Row counts:**
  - `dataset2_v2.jsonl`: **2306** (`77 × 30 − 4 LEFT_OUT`).
  - `train.jsonl`: **2152** (`77 × 28 − 4 LEFT_OUT`); `dev.jsonl`: **154** (`77 × 2`, zero `LEFT_OUT` rows).
  - Every row's `question`, `answer`, `tolerance`, `split`, `params` matches its v1 row (0 mismatches); all `id` and `question` values unique.

### Per-area row counts

| Area | Total | Train | Dev |
|---|---:|---:|---:|
| banking_insurance | 240 | 224 | 16 |
| company | 270 | 252 | 18 |
| depreciation | 150 | 140 | 10 |
| investment | 330 | 308 | 22 |
| loans | 330 | 308 | 22 |
| pensions | 177 | 165 | 12 |
| personal_finance | 359 | 335 | 24 |
| securities | 60 | 56 | 4 |
| taxes | 390 | 364 | 26 |
| **Total** | **2306** | **2152** | **154** |

### SHA-256 of generated `out/v2` files (gitignored, not committed)

| File | SHA-256 |
|---|---|
| `dataset2/out/v2/dataset2_v2.jsonl` | `3fc61d0f7aa294789457072e21776b1027fd9c1c4519a86a759742a11884b367` |
| `dataset2/out/v2/train.jsonl` | `db386902f23dd33956955d4ea402fc99a509d4ec4ec4d95cc10057304ec0bb7c` |
| `dataset2/out/v2/dev.jsonl` | `02504f1f49f5da313badc59ca4e9d4c7387af3b076b3fee124ce3bbb885d4d19` |

`templates_v2_kk.yaml` SHA-256 after merge: `03b4182098aa9a3f6b3b91e336b2a6da987da282642dcd95b283e6fcb99ffccc` (pre-merge: `b8bd6cd2eefe4742119a03b517f4ba6113df48e6949f06a571f8183ebd3efdb2`).

## 3. Models, licenses, providers and prompt versions

All writer/critic models are open-weight with licenses permitting training on outputs (no Anthropic, Google or OpenAI writer/critic anywhere). Endpoints pinned with `allow_fallbacks: false`, `require_parameters: true`, `data_collection: deny`.

- **Writer:** `qwen/qwen3-235b-a22b-2507` (Apache-2.0), pinned `deepinfra/fp8`.
- **Critic A:** `deepseek/deepseek-v3.2` (MIT), pinned `deepinfra/fp4`, `reasoning.enabled: false`.
- **Critic B (pilots/bake-offs):** `mistralai/mistral-large-2512` (Apache-2.0, `mistral/zdr`) vs `deepseek/deepseek-r1-0528` (MIT, `deepinfra/fp4`, `reasoning.max_tokens: 2500`, `max_tokens: 6000`).
- **Final critic B used in all merged candidates:** `r1` (`deepseek/deepseek-r1-0528`), passed explicitly via `--critic-b r1` (`config.yaml` `critic_b_default` intentionally left `mistral` for offline config tests). Every one of the 29 merged records has `models = {writer: qwen/qwen3-235b-a22b-2507, critic_a: deepseek/deepseek-v3.2, critic_b: deepseek/deepseek-r1-0528}`.

### Prompt versions (all versioned files under `docs/prompts/dataset2_v2/`; frozen after first paid use, never edited)

| Run ID | Role in build | Writer prompt | Blind prompt | Review prompt | Critic B |
|---|---|---|---|---|---|
| `pilot-mistral` | Pilot round 1 (baseline) | `steps_gen_v1` | `steps_critic_blind_v1` | `steps_critic_review_v1` | Mistral |
| `pilot-r1` | Pilot round 1 (critic B challenger) | `steps_gen_v1` | `steps_critic_blind_v1` | `steps_critic_review_v1` | R1 |
| `pilot-v2-mistral` | Pilot after `v2` prompt fixes | `steps_gen_v2` | `steps_critic_blind_v1` | `steps_critic_review_v2` | Mistral |
| `pilot-v3-mistral` | Pilot after `v3` prompt fixes (bake-off source) | `steps_gen_v3` | `steps_critic_blind_v1` | `steps_critic_review_v3` | Mistral |
| `pilot-reconcile-r1` | 6 pilot templates with chosen critic B R1 | `steps_gen_v3` | `steps_critic_blind_v1` | `steps_critic_review_v5` | R1 |
| `main-r1` | Main generation on remaining 23 | `steps_gen_v3` | `steps_critic_blind_v1` | `steps_critic_review_v5` | R1 |
| `retry-gaveup-r1` | Retry of 3 `main-r1` gave-ups with `writer_hints` | `steps_gen_v4` | `steps_critic_blind_v1` | `steps_critic_review_v5` | R1 |
| `review-revise-r1` | Regeneration of review-rejected templates via `writer_hints_for` (`writer_hints` input field) | `steps_gen_v4` | `steps_critic_blind_v1` | `steps_critic_review_v5` | R1 |
| `review-revise2-r1` | Second review-revision run on 6 still-unaccepted-after-review templates | `steps_gen_v4` | `steps_critic_blind_v1` | `steps_critic_review_v5` | R1 |

`steps_gen_v4` adds `{writer_hints}` (filled from `specs.writer_hints_for`). Review `steps_critic_review_v6` and `steps_gen_v2`/`v1` were never used in final accepted candidates (`steps_critic_review_v6` was drafted during bake-off iteration and never used in a paid run at all). Of the 29 merged templates, 10 use writer prompt `steps_gen_v3` and 19 use `steps_gen_v4`; all 29 use `steps_critic_blind_v1` and `steps_critic_review_v5`. `ReviewOutput` field order is `(analysis_en, scores, issues, verdict)` (schema change + `steps_critic_review_v5` prompt).

## 4. Pilot, bake-off and production run metrics

Token counts below are non-replayed LLM calls summed from each run's `llm_calls.jsonl` (`tokens` field = provider `usage`); costs are real `usage.cost` summed over non-replayed calls (equal to `CallLog.spend()` and verified against OpenRouter balance delta). `reasoning_tokens` were `0` for all runs on DeepInfra strict `json_schema` decoding.

### Pilot runs (6 pilot templates, sequential)

| Run | Cost USD | Prompt tok | Completion tok | Pipeline accepted (gave up) | First-try accepted | Mean attempts of accepted |
|---|---:|---:|---:|---|---:|---:|
| `pilot-mistral` (`gen_v1`/`rev_v1`) | 0.037391 | 185,350 | 11,483 | 1 (5) | 0 | 2.00 |
| `pilot-r1` (`gen_v1`/`rev_v1`) | 0.031657 | 167,113 | 9,594 | 1 (5) | 0 | 2.00 |
| `pilot-v2-mistral` (`gen_v2`/`rev_v2`) | 0.066319 | 281,088 | 18,198 | 1 (5) | 0 | 2.00 |
| `pilot-v3-mistral` (`gen_v3`/`rev_v3`) | 0.062189 | 230,764 | 11,810 | **6 (0)** | 3 | 1.50 |

Pilot failure lessons baked into prompt revisions: `v1` failed static space/slot checks (`v1` writer used spaces in slot expressions and bad suffix forms); `v2` fixed spacing partially but still failed; `v3` added `param_labels`, a number-provenance whitelist (`1`, `12`, `100`, averages `(a+b)/2`, question numbers and earlier `<calc>` results), repeated-division NPV guidance, and explicit bans on bare-number hyphen suffixes and Russian calques — reaching **6/6 accepted** with Mistral critic B and, with R1 critic B on `steps_critic_review_v5`, **6/6 accepted in `pilot-reconcile-r1` ($0.063372, 4 first-try)**.

### Planted-flaw critic B bake-off (review-only, 12 clean + 12 code-invisible flawed items, controlled blind answers, no blind LLM calls, hard cap ≤ $0.40)

Cases came from `pilot-v3-mistral` drafts; flaw codes covered wrong formula, wrong method instruction, sign error, ratio↔percent swap, wrong term/unit and unnatural Kazakh. `review_messages` from `nodes/critic.py` were used unchanged per round's prompt version.

| Round / setup | Critic B | Review prompt | Planted recall (of 12) | False-reject (of 12) | Prompt / completion tokens | Log spend USD |
|---|---|---|---|---|---|---:|
| 1 (`v3`, flaws after `<calc>`) | Mistral | `steps_critic_review_v3` | 6/12 (50.0%) | 0/12 (0%) | 120,151 / 4,127 | 0.045561 |
| 1 (`v3`) | R1 | `steps_critic_review_v3` | 2/12 (16.7%) | 0/12 (0%) | 128,417 / 1,360 | 0.068547 |
| 2 (`v4` + `issues` before `verdict`, flaws in method prose before `<calc>`) | Mistral | `steps_critic_review_v4` | 3/12 (25.0%) | 0/12 (0%) | 121,860 / 2,349 | 0.047295 |
| 2 (`v4`) | R1 | `steps_critic_review_v4` | 2/12 (16.7%) | 1/12 (8.3%) | 123,726 / 1,992 | 0.050819 |
| **3 (`analysis_en` scratchpad first + `v5` prompt)** | **R1 (winner)** | `steps_critic_review_v5` | **12/12 (100%)** | **0/12 (0%)** | 131,622 / 17,544 | **0.086859** |
| 3 (`analysis_en` + `v5`, comparison) | Mistral | `steps_critic_review_v5` | 8/12 (66.7%) | 0/12 (0%) | 129,876 / 18,383 | 0.066845 |

Why R1 won:
1. On DeepInfra strict `json_schema`, R1's hidden `reasoning` channel was suppressed (`reasoning_tokens: 0`), giving ~35-token immediate verdicts that deferred to matching `<calc>`+Python values. Putting an English per-step prose-vs-`<calc>` scratchpad field `analysis_en` **first** in `ReviewOutput` gave visible reasoning without requiring a `reasoning` channel.
2. With `steps_critic_review_v5` (explicit instruction that `<calc>`/Python agreement never excuses contradictory Kazakh prose), R1 reached **100% planted recall (12/12)** — 100% in every individual flaw category — and **0% false-reject (0/12)**, beating Mistral's 66.7% recall on the identical cases for +$0.020 more ($0.0869 vs $0.0668). Bake-off total log spend across all 6 runs: **$0.365926** (well under the $0.40 cap).
3. R1 endpoint is MIT-licensed (`deepseek/deepseek-r1-0528` on `deepinfra/fp4`).

### Production and review-revision runs

| Run | Cost USD | Prompt tok | Completion tok | Pipeline result | Notes |
|---|---:|---:|---:|---|---|
| `pilot-reconcile-r1` | 0.063372 | 209,874 | 17,500 | 6/6 accepted, 0 gave up | 10 of its/other candidates eventually merged (`steps_gen_v3`) |
| `main-r1` | 0.210751 | 742,263 | 70,011 | 20/23 accepted, 3 gave up | Gave-ups: `simple_payback`, `discounted_payback`, `bond_accrued_coupon` (dead year-1/2 branches on `s_y`∈{3,4,5}); 15 of 20 first-try |
| `retry-gaveup-r1` | 0.057494 | 168,851 | 19,012 | 3/3 pipeline accepted | First run crashed post-`save` on a local `select_review_rows` bug (`NameError: k_`), fixed and resumed from SQLite checkpoint without re-paying writer calls |
| `review-revise-r1` | 0.166017 | 503,034 | 50,411 | 17/17 pipeline accepted (all attempt 1) | Owner-approved caps `--max-spend 0.80 --hard-stop 0.85 --min-balance 1.00` |
| `review-revise2-r1` | 0.061471 | 189,171 | 18,993 | 6/6 pipeline accepted (5 attempt 1, 1 attempt 2) | Owner-approved caps `--max-spend 0.25 --hard-stop 0.30 --min-balance 1.00` |

All paid runs were executed **sequentially** (never two paid runs in parallel), checked live `openrouter_credits_left()` before/after, and never approached `--min-balance 1.00`. `writer_hints_for` hints contain only verified slot expressions, `when` structures and required/forbidden Kazakh terminology — every reference structure was checked offline through `validate_steps` (including Track B leak check) on all 30 fills before being added to hints. **No step text was ever hand-written by the agent into `accepted_steps.jsonl` or `templates_v2_kk.yaml`**; all merged steps are writer-LLM outputs that passed pipeline static validation and both LLM critics.

- **Total new OpenRouter spend across this entire task (pilots, bake-offs, production, review re-runs):** **$1.122586**.
- **Balance reconciliation:** baseline before any task run **$3.626788** → live remaining balance after final run **$2.504202** (`3.626788 − 2.504202 = $1.122586`, exact match to summed `usage.cost` and below the $2.50 total-spend cap).

## 5. Independent per-item review coverage

### Method and merge gate

- `review_export.py export` rendered **every non-`LEFT_OUT` row** (all 30 fills per candidate template) through `generate_v2.convert` / `validate_steps` into review batches. Packets, `review_items.jsonl` and run directories are gitignored (`v2_steps_runs/`).
- Every candidate template was reviewed by reading its rendered rows (all step skeletons, all branch combinations for conditional templates, all number/unit formats) for:
  1. math, `<calc>` vs prose agreement, operand order and rounding/unit correctness;
  2. Kazakh terminology matching the question's own metric names (not just a synonym), suffix grammar and natural non-translated phrasing;
  3. no unreferenced or post-payback dead intermediate steps and no missing sub-steps explicitly requested by question wordings;
  4. no raw formulas/digits typed in step prose or malformed calculator operators.
- `review_export.py compile` verifies exact row coverage (no missing, unknown or duplicate IDs) and emits `"decision": "accept"` for a template **only** if **every** included row is `"accept"`.
- Final merge set: `review_packets/final_combined` (`manifest.json` = 29 templates, **870 rows**). Each of those 870 rows was verified **byte-identical** in `question`, `solution`, `answer` and `answer_text` to a row individually read and accepted in a per-round review packet. `compile` returned **29 templates accepted / 0 rejected, 870/870 rows accepted (exit code 0)**.

### Review rounds and revisions (never hand-edited into merge)

| Review round | Source candidates | Templates reviewed | Rows directly reviewed | Per-row decisions | Outcome after review |
|---|---|---:|---:|---|---|
| Round 1 (`part26`) | `pilot-reconcile-r1` (6) + `main-r1` (20) | 26 | 780 | Initially 360 acc / 420 rej; after blind/term consistency audit **300 acc / 480 rej** | 10 templates fully accepted (300 rows); 16 templates rejected for review re-run |
| Round 1b (`retry1_p`, `retry1_bac`) | `retry-gaveup-r1` (3) | 3 | 90 | 0 acc / 90 rej | Pipeline had accepted all 3, but human review rejected all 3 for prose/step defects |
| Round 2 (`rev1_chunk01`–`04`) | `review-revise-r1` (17) | 17 | 510 | 390 acc / 120 rej | 13 templates fully accepted (390 rows); 4 templates rejected for one remaining wording/unit flaw each |
| Round 3 (`rev2_chunk01`) | `review-revise2-r1` (6) | 6 | 180 | 180 acc / 0 rej | All 6 templates fully accepted (180 rows) |

- **Direct row-level review decisions before final deduplicated compile:** **1,560 rows** reviewed (870 accept, 690 reject); `final_combined` then re-verified and carried forward those 870 accepted rows (total stored review records across packets = 2,430). Every non-`LEFT_OUT` row of every merged template (**870/870**) was reviewed and accepted.
- **Re-run after review flags:** **16** templates from `part26` and **3** templates from `retry-gaveup-r1` had their initial pipeline-accepted drafts rejected by review (**19 of the 29** initial pipeline-accepted candidates had at least one real defect missed by both LLM critics). Four of the 17 regenerated candidates in `review-revise-r1` were rejected a second time for a smaller wording/unit issue and re-run once more in `review-revise2-r1`. Only after a regenerated candidate's **entire 30-row render** passed review was it selected for merge (one `AcceptedSteps` per `template_id`, verified unique by `selected_candidates_29.jsonl` / `build_final_review.py`).
- **Examples of real LLM-critic misses caught by independent review (categories only):** Russian calques (`Нетто`, `Комбинирленген коэффициент`, `Бондың` instead of `облигация`, `балама кірістілік`, `тез өтімділік` vs question's `жедел өтімділік`); broken Kazakh words/suffixes (`салық салынға`, `Салық салынбайыншағы`, `ақырларының`, `Бажетті`); wrong numeral for 360 (`жүз қырықтік`); wrong operand direction in prose vs `<calc>`; metric renamed vs question (`пайыздық қорғау` vs `пайыздарды өтеу`, `дебиторлық берешекті өтеу кезеңі` vs `айналым кезеңі`, `пайда маржасы` vs `таза пайда маржасы`); missing requested gross-margin `%` sub-step; unused turnover intermediate; post-payback dead cumulative steps; production volume (`өндіру көлемі`) where question asks sales volume (`сату көлемі`). Every rejection note fed concrete slot/term hints back into `writer_hints_for` and every re-run template was fully re-reviewed on all 30 rows.
- **`gave_up` templates NOT merged / deferred by owner:** **0**. All 29 target trainable templates are converted and merged (77/77 trainable). The 3 `main-r1` pipeline `gave_up`s were resolved in `retry-gaveup-r1` (though review later requested cleaner prose for all 3, they were regenerated in `review-revise-r1`/`review-revise2-r1` and merged from reviewed candidates). No template was merged by hand-editing or bypassing `merge.py` review checks.

## 6. Blind-mismatch handling and audit

Blind mismatches (`blind_mismatches` on `AcceptedSteps`) are recorded by code whenever a blind critic's mental-solve answer on the 5 review fills differs from the Python answer; they do **not** block acceptance by themselves (questions are fixed, so looping on blind mismatches wastes spend) — they are surfaced to review and noted in the review prompt.

- Of the **29 merged templates**, **25** carry `blind_mismatches` and **4** have none (`bank_capital_adequacy`, `bank_loan_to_deposit`, `debt_to_equity_co`, `interest_coverage`).
- **Total flagged (critic, review-item) pairs across the 29 merged candidates:** **185** — critic A (`deepseek/deepseek-v3.2`): **87**, critic B (`deepseek/deepseek-r1-0528`): **98**.
- **Audit performed by reviewer:** for all 25 candidates with mismatches, an offline script re-rendered `select_review_rows` and matched the recorded blind answers from each run's `llm_calls.jsonl` against the Python answers. Result: **0 of the 185 flagged blind answers actually match the Python answer** (0 false alarms from the tolerance/mismatch comparator; every flagged item is a genuine blind-solve numeric slip). All 29 merged templates have `<calc>` results verified by code against Python solver answers on all 30 fills (`check_solution` and `test_every_result_is_what_the_calculator_prints` pass).
- Root cause of blind slips: blind critics solve questions **without `<calc>` calculator calls** and with suppressed reasoning tokens on R1 (`reasoning_tokens: 0`), so multi-digit division, 3–5 year discounting/annuities, IRR iteration and 30/360 date-day arithmetic fail mentally (e.g. `quick_ratio` fill 1: `(1491-224)/1355 = 0.935055` rounded mentally to `0.93` by both critics vs exact `0.94`). Reviewing blind mismatches did help catch **real** review issues in two cases where re-reading highlighted items prompted a closer terminology/prose check (`quick_ratio` `тез` vs `жедел`, `npv_flows_3y` inline formula in prose) — both regenerated through the pipeline and merged only after passing re-review.

## 7. Leak checks and clean-room compliance

### Track B (`dataset2/leak_check.py`, code reads Track B internally)

- **Pre-merge static validation with Track B index** on all 29 selected candidates: `validate_steps(..., check_leak=True, leak_index=TrackBIndex(track_b_docs()))` → **0 errors**, all 30 fills rendered for all 29, **max solution char-6-gram Jaccard = 0.2523** (limit 0.30).
- **Post-build check** (from `datasets/`, never bare `leak_check.py` so v1 `report.md` is never overwritten):
  ```bash
  uv run python dataset2/leak_check.py --input dataset2/out/v2/dataset2_v2.jsonl --no-report
  ```
  - **Exit code: 0** — `No example flagged (2306 questions and 2306 solutions checked).`
  - Flagged examples: **0 / 2306**; flagged templates: **0 / 77**.
  - Max Jaccard across templates: **question Jaccard max = 0.2994**, **solution Jaccard max = 0.2523** (limit 0.30); shared flagged 8-word sequences: **0**.
  - `dataset2/report.md` SHA-256 unchanged before/after (`f0a74f12453d8041aea12801da57d92ae7633e2d2cdf90c5e42f66df222f9043`).
  - No benchmark phrases or 8-grams are quoted in this report or in any writer/critic prompt (leak error messages are count/score-only by design).

### `calc_test` held-out leak check (run once per final build, only the permitted CLI)

Command run once from repo root (`/Users/sultan/Desktop/kazakh_financial_reasoning/repo`), **without `--show`**:
```bash
uv run --project datasets python eval/calc_test/check_leaks.py --rows datasets/dataset2/out/v2/dataset2_v2.jsonl
```
- **Exit code: 0.** Summary line for our build: `dataset2/out/v2/dataset2_v2.jsonl: 4612 texts, 0 of 100 questions flagged, highest similarity 0.205`. (Track B reference summary printed by the script: `0 of 100 questions flagged, highest similarity 0.191`.)
- Hashes of `out/v2/dataset2_v2.jsonl` verified unchanged after this run (the three SHA-256 values in §2 are the exact files checked).
- **Clean-room statement:** the agent **never opened, read, listed, searched or printed any file inside `eval/calc_test/`**, never ran its tests or `--show`, and never opened saved benchmark answers, Track A `final/items.jsonl` or Track B `items.jsonl` directly. Only `leak_check.py` / `TrackBIndex` module code read Track B text during the standard leak checks.

## 8. Token lengths (tokenizer files only, no model weights)

Measured with `AutoTokenizer.from_pretrained("Qwen/Qwen3-8B")` (tokenizer files downloaded to HF cache outside repo; **zero model weights downloaded**) via `uv run --frozen --no-sync --with transformers --with jinja2` (ephemeral overlay — `pyproject.toml` and `uv.lock` untouched, confirmed by `git status`). Settings match `training/train_t4.ipynb` (`enable_thinking=False`; `train_t4.ipynb` `encode` logic = `apply_chat_template(messages[:-1], tokenize=False, add_generation_prompt=True, enable_thinking=False)` + assistant content + `<|im_end|>` with `add_special_tokens=False`).

| Split | Method | Min | Median | Mean | p99 | Max | Count > 1536 |
|---|---|---:|---:|---:|---:|---:|---:|
| `train.jsonl` (2,152 rows) | `train_t4.ipynb` `encode` | 294 | 643.5 | 671.2 | 1503 | 1740 | **22** |
| `dev.jsonl` (154 rows) | `train_t4.ipynb` `encode` | 291 | 641.5 | 671.0 | 1470 | 1621 | **2** |
| `train.jsonl` (2,152 rows) | Full chat template on all messages | 295 | 644.5 | 672.2 | 1504 | 1741 | **22** |
| `dev.jsonl` (154 rows) | Full chat template on all messages | 292 | 642.5 | 672.0 | 1471 | 1622 | **2** |

**Calculator prompt overhead note:** current `out/v2` rows contain only user question + assistant worked solution `messages`. Training will later add the calculator system/tool prompt (and tool results/loop formatting for calculator use), which **adds tokens on top of the counts above**. At the notebook's current `max_tokens: 1536` limit, 22/2152 train rows (1.02%) and 2/154 dev rows (1.30%) already exceed 1536 *before* that prompt overhead (p99 is 1503 on train). Measuring lengths with the calculator prompt and deciding sequence-length limits (e.g. 1536 vs 2048) belongs to the later step-10 `train_t4.ipynb` update task, not this task.

## 9. Deterministic tests, style checks and preservation proofs

All pytest commands were run with **`workdir = .../repo/datasets`** (never from repo root), `uv run pytest -q`.

- **Full pytest suite:** **439 passed, 0 failed** (warnings only: 5 SWIG `DeprecationWarning`s).
  - Covers `test_dataset2_v2.py` (v1 parity of questions/answers/tolerances/splits/params, exact `LEFT_OUT` set and genuine tie failures on train only, style, number provenance, calculator result equality, unique IDs/questions) and `test_v2_types.py` (forbidden held-out/new-test type and marker checks on in-memory regenerated `v2_rows`).
- **Explicit `style.check_rows` on all three built v2 files** (accounting for `style.py` decimal-point `-0.` behavior via the exact `re.sub(r"= -0\.(?=\d*[1-9])", "= -0,", solution)` used in `tests/test_dataset2_v2.py`):
  - `dataset2_v2.jsonl`: **0 errors, 0 warnings** (2306 rows).
  - `train.jsonl`: **0 errors, 0 warnings** (2152 rows).
  - `dev.jsonl`: **0 errors, 0 warnings** (154 rows).
- **Post-merge unit-test hygiene:** unit tests in `tests/test_v2_steps_graph.py` and `tests/test_v2_steps_hardening.py` that test pre-merge queue/merge guards now construct their 48-entry base fixture from `templates_v2_kk.yaml`'s first 48 entries (or pass `--v2-path`/`v2_path` override, an optional test-only override added to `run.py` and `build_runtime`). Added assertions confirm production `templates_v2_kk.yaml` has **77 unique IDs** and **0 remaining** convertible templates.

### Existing 48 and v1 preservation proofs

- **Byte-prefix preservation:** post-merge `templates_v2_kk.yaml` bytes start with the exact pre-merge bytes saved before merging (`templates_v2_before.yaml`, 1436-row snapshot saved in gitignored protection folder; `new_bytes.startswith(before_bytes) == True`). Post-merge YAML SHA-256 `03b4182098aa9a3f6b3b91e336b2a6da987da282642dcd95b283e6fcb99ffccc`, pre-merge SHA-256 `b8bd6cd2eefe4742119a03b517f4ba6113df48e6949f06a571f8183ebd3efdb2`.
- **First 48 YAML entries:** parsed `yaml.safe_load` first 48 entries equal pre-merge entries element-for-element (`== True`). `merge.py` also re-checked `_render_for_ids` before vs after internally and refuses overlap with existing IDs.
- **Original 48 rendered rows:** re-rendered all **1436** non-`LEFT_OUT` rows of the original 48 from `templates_v2_before.yaml` and from merged `templates_v2_kk.yaml` via `v2gen.convert` — **identical row-for-row (`before == after == True`)**; count 1436 matches protection snapshot `existing_v2_row_count: 1436`.
- **v1 files unchanged (all SHA-256 equal to protection snapshot and v1 report):**
  - `dataset2/report.md`: `f0a74f12453d8041aea12801da57d92ae7633e2d2cdf90c5e42f66df222f9043`
  - `dataset2/out/dataset2.jsonl`: `4e0587b371658d82019a29336ae4dea4eeb1064726adc10cf064a315edd0ef54`
  - `dataset2/out/train.jsonl`: `4a0ca9ca901a3c5806796b9293d77ba268fec8cbe24220f897193d86f8f39eb9`
  - `dataset2/out/dev.jsonl`: `dcd111c56067a384027ae70cfb22206eddd5f7b4691ae9c163da1c29760cb1ac`
- **Other protected files untouched by this task:** `dataset2/solvers.py`, `dataset2/templates_kk.yaml`, `dataset2/style.py`, `dataset2/leak_check.py`, `dataset2/generate_v2.py` (`LEFT_OUT` unchanged), `dataset1/`, `benchmark/` source code/data, `train_t4.ipynb`, `eval_t4.ipynb`, `test2_t4.ipynb`. The two notebooks `training/train_t4.ipynb` and `experiments/calculator/test2_t4.ipynb` were already dirty before task start and were **never edited, checked out, stashed or staged** by the agent. `AGENTS.md` and `CLAUDE.md` bodies verified identical (`splitlines()[1:]` equal) and untouched.
