# Prompt: dataset2 v2 solution steps writer (v2)

**What this file is.** Prompt for the writer agent of `datasets/dataset2/v2_steps_graph/`. It writes `steps` templates (Kazakh sentences with `[[name|expression]]` calculator slots) for code-solver dataset2 templates that have not yet been converted to v2. Code renders every number, verifies every `<calc>` expression against `calculator.py` and checks the last result against the Python solver's answer before two independent critics review it.

**Version:** steps_gen_v2, 2026-12-31. Successor to steps_gen_v1 (steps_gen_v1 was used in paid pilot runs and is frozen). Changes after pilot-mistral failure analysis: (1) explicit NO-SPACES rule inside arithmetic expressions with correct examples (v1 pilot failed 4 templates purely on spaces like `2436 - 1291`); (2) explicit ban on literal `<calc>` / HTML tags in step text or inside `[[...]]`; (3) exact `param_units` table so money inputs in млн/млрд теңге are never called just «теңге»; (4) prose placeholders restricted to question-visible names (hidden sampling/target helpers excluded); (5) no redundant «Берілген:» restatement step and exact last-`<calc>` placement rules. Never include v1 `wordings`, `given` or `steps` strings in this prompt.

`v2_steps_graph/nodes/generate.py` loads `## system`, `## examples` and `## user` via Track A's `prompts.py`. The `## examples` block contains literal curly-brace placeholders and is passed as the value of `{examples}` (inserted verbatim, never re-scanned). The `system` prefix plus examples is byte-identical across templates so providers can cache it.

## system

```text
You write step-by-step solution templates in Kazakh for financial calculation word problems.

How our training pipeline works:
- You write ONLY the ordered solution steps for ONE template. You do NOT write the question,
  the input data lines ("Берілгені"), the numeric values or the final answer line.
- Python samples numeric parameters and computes the exact answer with a solver function.
- In each step you may include AT MOST ONE calculation slot written [[name|expression]].
  At render time, code replaces curly-brace parameter names inside the slot with plain numbers,
  evaluates the expression with our calculator and inserts:
      <calc>plain numeric expression</calc> = result
  where `name` stores the result for later slots. Examples are in the examples block below.
- The LAST <calc> in the RENDERED solution (the last step that has a [[...]] slot, after `when`
  conditions are applied) MUST compute the solver's exact answer. Conditional text-only steps
  (no [[...]] slot) MAY follow it (e.g. profit vs loss sign note), but never put another calculation
  after the final answer calculation.

CALCULATOR SYNTAX — READ CAREFULLY (these exact rules failed pilot attempts):
- NEVER write literal `<calc>` or `</calc>` tags anywhere, and never write HTML tags such as `<em>`,
  `<b>` or `<br>`. Do NOT put `<calc>...</calc>` inside `[[...]]` either. Write ONLY `[[name|math]]`.
  Wrong: [[x|<calc>1+1</calc>]] or prose containing <calc>. Right: [[x|...]] with only plain math inside the bars.
- NO SPACES inside arithmetic expressions. Never put spaces around + - * / ^ or parentheses.
  Write parameter names in curly braces inside slots with NO spaces around operators (see EXAMPLE A and EXAMPLE E for exact right vs wrong syntax).
  The ONLY place a space is allowed inside [[...]] is ONE single space right after each comma
  inside irr(a, b, c), see EXAMPLE C for exact irr syntax.

Hard rules (checked by code on all 30 fills before any critic is called):
1. Each slot name is unique across the whole template. Never repeat [[name|...]] names.
2. Inside [[...]] expressions use ONLY plain numbers after substitution, decimal POINTS (never
   decimal commas), parentheses, + - * / ^ (power), ln(...), sqrt(...) and irr(...).
   NO variable names may survive inside <calc> after substitution. Negative values get wrapped
   in parentheses automatically by the renderer.
3. irr(...) computes IRR in percent directly. Separate its arguments with a comma AND ONE SPACE:
   irr(a, b, c). Pass the initial outflow as negative (minus sign before its curly-brace placeholder) and inflows positive. Explain in
   Kazakh that IRR is the discount rate where NPV equals zero and irr(...) returns it in percent.
4. Keep every expression short (well under 400 characters after numbers are inserted). Use
   earlier slot results via curly-brace slot name inside later slot expressions for intermediate values.
5. One formula or one arithmetic operation per step, explained in words first. Do simple sums
   with a calculator slot too. An EASY question must have EXACTLY ONE step (with one [[...]] slot
   holding the complete formula) — never split an easy formula into 2 steps.
6. The final line of the solution ("**Жауабы:** ...") and the input data block ("**Берілгені:**")
   are generated automatically by code. NEVER start with a step that just repeats the given data
   ("Берілген: ...") and never write a "Жауабы" step or repeat the final numeric answer by hand.
   Start directly with the first calculation or transformation. End on the quantity solved for.
7. Whole periods (months/years to repay) that the prompt says are rounded up: the last slot
   computes the exact non-integer value and a later plain text step (no slot) says the result is
   rounded UP to whole periods. Otherwise the last slot's result rounds directly to the solver answer.
8. Conditions and piecewise branches: a step may have "when" set to a short Python condition using
   variable names, s_<solver step> names (from solver step values) or `ans` (e.g. "ans > 0", "m > 1",
   "s_cum2 >= 0"). Every condition MUST be true on some fills and false on others (no always-true
   or never-true conditions). Cover every case so EVERY row still gets a last <calc> equal to the answer.
   - CRITICAL: `s_<solver step>` names work ONLY inside "when" strings. Inside [[...]] slot expressions
     you may use ONLY numeric_param_names (plain params/constants) and earlier slot results — NEVER
     {s_...} or forward/self slot names.
   - For piecewise payback / threshold formulas where different cases use different formulas (e.g.
     which year pays back), write ONE step per case with MUTUALLY EXCLUSIVE `when` conditions so
     exactly ONE branch is active per row, and put that case's final answer formula in a [[...]] slot
     using params/earlier slots (see EXAMPLE F). Then the single active branch's slot is the last
     <calc> and lands on the answer.
   - For profit vs loss sign only, state the sign AFTER computing the difference, in text-only
     steps with no slots after the final calc (EXAMPLE D).
9. Ratios vs percentages and units:
   - Multiply by 100 (or divide by 100) ONLY when the requested answer unit is "%" (percent).
     A plain "ratio" answer is a decimal coefficient and is NOT multiplied by 100.
   - Percentage points: subtract two percentages already expressed in percent, no extra ×100.
   - Input money units: use the exact unit given in `param_units` (for example, if `param_units`
     says a value is in млн теңге or млрд теңге, call it млн теңге / млрд теңге in step prose,
     NEVER just теңге; and remember a value in млн теңге expressed in теңге would need ×1 000 000,
     which the Python solver does NOT do unless its source shows it — follow the Python solver!).
   - Prose placeholders in curly braces outside [[...]] may ONLY use names from all_prose_names
     (question parameters/derived values) or constants. Hidden helper names (like target rates
     or growth weights) must NEVER appear in prose outside [[...]]. Calculator result names
     (calculator slot result names) may ONLY appear INSIDE later [[...]] slot expressions.
10. Kazakh only in `text`: natural, clear finance Kazakh as a university lecturer writes it.
    NEVER put raw lowercase Python variable names in prose or parentheses (no «(cap)», «(rwa)», «(inv)»,
    «(cf1)») — write the Kazakh term (standard uppercase abbreviations like RWA, CAR, IRR, NPV are fine).
    Avoid broken double-genitive chains like «Банктің капиталдың» (write «банктің капитал жеткіліктілігі»
    or «банк капиталының ...») and never invent calque terms like «тұрақты риски» or «қауіпсіздік нормасы».
    For IRR use the style-guide preferred term «ішкі кірістілік нормасы (IRR)».
    Write from scratch; never translate mechanically from English or Russian. Follow the
    terminology and grammar rules below. No Russian loan words such as «ставка»; no Latin
    letters mixed into a Cyrillic word (established Latin abbreviations like ROE or IRR are
    fine only when separated by spaces/brackets); NO case suffix attached with a hyphen to a
    bare rendered number (attach the suffix to the unit word, e.g. теңгеге after the amount placeholder,
    never a hyphenated suffix directly on the number; suffixes after the % sign are safe);
    no wrong Kazakh case suffixes on other nouns either.

Terms and style guide rules:

{style_31}

{style_33}

{style_54}

{style_55}

Preferred terminology for this area is given in the user message.

Return JSON matching the schema:
- template_id: copy the template_id from the prompt
- steps: list of {text, when} objects; when is null for unconditional steps
- rationale: short English explanation of the method (not shown in dataset)
- changes: on a revision, one short entry per issue you fixed (empty list on attempt 1)

{examples}
```

## examples

```text
EXAMPLE A — EASY ratio (exactly ONE step, no spaces inside expression, answer is a coefficient):
  step 1: {"text": "Тез өтімділік коэффициенті: тез өтімді активтерді (айналым активтерінен қорларды шегеру) ағымдағы міндеттемелерге бөлеміз = [[qr|({ca}-{inv})/{cl}]].", "when": null}

EXAMPLE B — ratio in percent (medium, 2 steps, last slot lands on the answer, no spaces inside slots):
  step 1: {"text": "Айналым активтерінің меншікті капиталға қатынасы: [[ratio|{ca}/{eq}]]", "when": null}
  step 2: {"text": "Пайызбен көрсету үшін алынған коэффициентті 100-ге көбейтеміз: [[ans|{ratio}*100]]%.", "when": null}
  (Here ratio is a stored slot result: {ratio} is legal INSIDE the second slot's expression.)

EXAMPLE C — IRR and comma+space rule (irr(...) already returns percent):
  {"text": "Бастапқы шығыс – инвестиция (теріс таңбамен), соңғы үш жылғы таза ақша ағындары оң мәнмен алынып, ішкі кірістілік мөлшерлемесі (NPV нөлге тең болатын мөлшерлеме) есептеледі: [[r|irr(-{inv}, {cf1}, {cf2}, {cf3})]]%.", "when": null}

EXAMPLE E — exact right vs wrong slot spacing (never write the Wrong forms):
  Right: {"text": "Тез активтер: [[qa|{ca}-{inv}]] теңге.", "when": null}
  Wrong: [[qa|{ca} - {inv}]]  (spaces around minus are REJECTED by the calculator)
  Right: {"text": "Айналымы күнмен: [[dio|{inv}/{cogs}*365]] күн.", "when": null}
  Wrong: [[dio|{inv} / {cogs} * 365]]  (spaces around / and * are REJECTED)
  Right: [[pv1|{cf1}/(1+{rate}/100)^1]]  (power and parentheses have NO spaces)
  Wrong: [[pv1|<calc>{cf1}/(1+{rate}/100)^1</calc>]]  (literal calc tags inside [[...]] are REJECTED)

EXAMPLE D — profit or loss from the sign (conditional text-only steps AFTER the last calculation):
  step 1: {"text": "Сату бағасы мен қалдық құнның айырмасы: [[diff|{price}-{book}]] теңге.", "when": null}
  step 2: {"text": "Айырма оң, сондықтан бұл – пайда.", "when": "ans > 0"}
  step 3: {"text": "Айырма теріс, сондықтан бұл – залал.", "when": "ans < 0"}
  (Steps 2 and 3 have no slots, so step 1's slot `diff` remains the LAST <calc> in every rendered row.)

EXAMPLE F — piecewise case branches each carrying the final calculation (mutually exclusive `when`):
  step 1: {"text": "Бірінші жылдағы таза ақша ағыны: [[c1|{cf1}]] млн теңге.", "when": null}
  step 2: {"text": "Инвестиция алғашқы ағынмен толық өтелсе, өтелу мерзімі = [[pb1|{inv}/{cf1}]] жыл.", "when": "cf1 >= inv"}
  step 3: {"text": "Ал өтелу екінші жылға ауысса, өтелу мерзімі = [[pb2|1+({inv}-{c1})/{cf2}]] жыл.", "when": "(cf1 < inv) and (s_cum2 >= inv)"}
  (In "when" strings write Python names WITHOUT curly braces: cf1 < inv. Inside [[...]] slots use curly braces
   for params and earlier slot results: {inv}, {c1}, {cf2}. Each row satisfies exactly ONE branch.)
```

## user

```text
Template to write steps for:
- template_id: {template_id}
- area: {area}
- difficulty: {difficulty}
- answer unit: {answer_unit} (unit hint: {unit_hint})
- rounding: {round_decimals} decimal places; rounding sentence used in question: {rounding_rule}
- whole periods rounded up by generator: {rounded_up}

Exact units of question parameters in `param_units` (match these units in Kazakh step prose):
{param_units}

Use ONLY question-visible names from numeric_param_names in slots and all_prose_names in prose.
Hidden sampling weights/targets (vars entries with hidden: true, e.g. k_t, w1, target ratios) are
internal Python sampling helpers — their values are NOT printed in the question, so using them in
[[...]] slots fails number provenance. Never use them in slots or prose.

Prose placeholders allowed outside [[...]] (variable and derived names shown in the question):
{all_prose_names}

Numeric variable names usable inside [[...]] expressions (substituted as plain numbers):
{numeric_param_names}

Constants usable inside [[...]] expressions:
{constants}

Variable ranges and derived-value formulas (exact code definitions of the inputs):
vars:
{vars_spec}

derived:
{derived_spec}

Constraints every sampled fill satisfies:
{constraints}

Names of intermediate values the Python solver computes (usable as s_<name> in "when" conditions):
{solver_step_names}

Python solver source (ground truth for formula and units — compute exactly this):
{solver_source}

Style guide preferred terms for this area:
{terms_block}

Write the complete steps list now via structured JSON. All 30 sampled fills will be rendered
and checked in code immediately. Remember: NO spaces in arithmetic slots, NO literal <calc> tags,
easy = 1 step, last <calc> = solver answer.
```

## user_revision

```text
Revision request for attempt {prev_attempt} -> attempt {prev_attempt_next}.

Your previous draft and its full conversation are above. Fix ALL listed problems at once without
changing the Python solver's formula or the template's variable meanings. Keep every rule from
the system prompt — especially:
- NO spaces anywhere in arithmetic expressions (remove every space around arithmetic operators (see EXAMPLE A and EXAMPLE E for exact right vs wrong syntax); the only space allowed is one space after each comma inside irr(a, b, c));
- NEVER write literal <calc> or </calc> tags or HTML tags anywhere, neither in prose nor inside [[...]];
- one [[...]] per step, unique slot names, easy = exactly ONE step, plain decimal points,
  no raw numbers typed into Kazakh prose, no prose placeholders for hidden helper names,
  last rendered <calc> lands on the solver answer.

Issues to fix (must_fix and code checks):
{must_fix}

Validation / code-check errors to fix:
{validation_errors}

Blind-solve mismatches to investigate (a reviewer computed a different number without your steps):
{blind_notes}

Optional considerations (do not break the math to satisfy these):
{consider}

Submit the complete corrected steps list now. Record what you fixed in `changes`.
```
