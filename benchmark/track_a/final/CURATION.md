# Track A: curated items (pilot-03 to pilot-05, batch-01 onward)

> **FROZEN, 2026-12-14, at commit f31ac5c (`f31ac5c5f87a99b5f2611642d0e9da894f9c6ab0`), 145 items.** Do not change items.jsonl after this commit (CLAUDE.md: the benchmark is frozen before any training). Only the native-speaker review below may change it. Each change it makes must be logged here as its own section, with before/after per item.
>
> **Metadata fix, 2026-12-14 (after the freeze):** `split` set from `null` to `"test"` on all 145 items, so an evaluator that filters on `split == "test"` finds them. No question, option, key or other field changed.
>
> **Native-reviewer priority list** (new numbers; do the blind pack first):
> 1. **#144 ЖТСМ** and **#145 duration**: hand-built in final-fix-01 and never seen by a critic. Check «Жылдық тиімді пайыздық мөлшерлеме» vs «Тиімді пайыздық мөлшерлеме» (IFRS) as names, and that IFRS EIR is clearly not the disclosed rate. Check «Дюрация», «Орташа өлшенген өтеу мерзімі», «Купондық кезең» and «Реттеушінің талаптарына сәйкес».
> 2. **#93 ORSA**: «Тәуекелдерді жеке бағалау» (the source's term) vs the full «Тәуекелдер мен төлем қабілеттілігін өзіндік бағалау» (not in our sources).
> 3. **#97 YTM**: the new key «Өтеуге дейінгі орташа сараланған кірістілік» (KASE form, not the ENPF passage's «өтелуі тиіс орташа алынған»). Also «ағымдағы кірістілік» (0 hits) and «жиынтық кірістілік» as total return, not "aggregate yield".
> 4. **#112 retained earnings**: wording of the new scenario («қай бабына жатқызылады», «теңгеге аударудан … бағамдық айырма»).
> 5. **#134 gap analysis**: «мөлшерлемесі қайта белгіленетін мерзімдері» for repricing dates.
> 6. Term choices still open from earlier rounds: «Құрама» vs «Аралас коэффициент» (#47), the equalisation reserve's name (#104 C), «Кірістер балансы» (#128), «тәуекел-аппетит» (#46, #139) next to «тәуекел-тәбет» (#116).
> 7. The 10 `requires_local_knowledge` items (#14, #90, #95, #115, #131, #132, #133, #138, #143, #144): confirm each is current Kazakhstan practice.
> 8. The per-round lists further down (topup-01, audit-01, external-review-01, topup-02), in that order. Their `#` are pre-final-fix-01 numbers: new = old − (number of final-fix-01 drops below old: #67, #94, #98, #129, #146, #147, #149).

Each item carries a `field` (one of the eight Track A fields below), set by hand from what the item tests, not from the source. The coverage table at the end is refreshed after every batch.

## Pilots (pilot-03, pilot-04, pilot-05)

Curated on 2026-12-13 by a coding agent (Claude), by hand and with no model calls, against the Track A critic block in [style guide §8](../../../docs/kazakh_style_guide.md) and the preferred terms in §2. Pilots 01 and 02 are left out: they used old prompts and lenient critics, and the full run redoes their concepts. A native speaker has not reviewed these items yet.

- Input: every accepted item in `runs/pilot-0{3,4,5}/final_candidates.jsonl` (56 items; `runs/` is gitignored).
- Output: [`items.jsonl`](items.jsonl), one `TrackAItem` per line (schema in `schemas.py`), plus `source_run`, `original_id`, `status` (`as_is` / `revised`; `hand_built` from topup-01 on) and `change_note`. `id` equals `original_id`. `near_duplicates` from postprocess is removed (no item had one).
- Every kept item was re-run through the free code checks (`tools/checks.run_checks`: leak check, made-up abbreviation check, Latin letters, question ending, term present, lengths; plus the excerpt-leak check for items with an excerpt). No item has a check error. `validation_warnings` holds the new check warnings.
- On revised items, `critic_warnings` and `critic_scores` are the pilot critics' output on the **pre-edit** text. They were not re-run, since that would mean paid calls.
- No answer was changed. Gold letters were not re-shuffled at this stage; audit-01 (below) re-shuffled all of final/ with one seed, and the option letters named in the per-item tables of this file are the current ones.
- `mining.exclude_runs` in `config.yaml` lists pilot-03, pilot-04 and pilot-05 (plus pilot-04-extra, smoke-01 and each reviewed batch), so later runs skip these concepts. It reads each run's `concept_queue.jsonl`, so the 20 concepts those runs gave up on are skipped too, and so are the 7 dropped below.

### Counts

| Run | Subtype | as_is | revised | dropped | kept |
|---|---|---|---|---|---|
| pilot-03 | near_synonyms | 1 | 2 | 0 | 3 |
| pilot-03 | pick_instrument | 0 | 1 | 0 | 1 |
| pilot-03 | interpret_in_context | 0 | 1 | 0 | 1 |
| **pilot-03** | all | **1** | **4** | **0** | **5** |
| pilot-04 | near_synonyms | 0 | 3 | 0 | 3 |
| pilot-04 | pick_instrument | 0 | 1 | 0 | 1 |
| pilot-04 | interpret_in_context | 0 | 2 | 0 | 2 |
| **pilot-04** | all | **0** | **6** | **0** | **6** |
| pilot-05 | near_synonyms | 11 | 8 | 2 | 19 |
| pilot-05 | pick_instrument | 6 | 6 | 4 | 12 |
| pilot-05 | interpret_in_context | 2 | 5 | 1 | 7 |
| **pilot-05** | all | **19** | **19** | **7** | **38** |
| **Total** | | **20** | **29** | **7** | **49** |

Kept items by subtype: near_synonyms 25, pick_instrument 14, interpret_in_context 10.  
By topic: insurance 10, banking 9, accounting 8, monetary_policy 8, capital_markets 6, mortgages 4, pensions 4.  
Largest source share: halyk_ar_2023 9/49 (18%), under the 20% cap.

### Changes (revised items)

| Run | Item | Subtype | Change and reason |
|---|---|---|---|
| pilot-03 | `A.ardfm_insurance_guarantee_explainer_2022.kk.p00002.c1` | interpret_in_context | SOUNDS_TRANSLATED: «Қаржылық мағынасында» → «Қаржы тұрғысынан алғанда» (critic's fix); «көрсетілген» → «аталған». |
| pilot-03 | `A.halyk_ar_2023.kk.p00322.c1` | near_synonyms | SOUNDS_TRANSLATED: «Компания активтері … туындайтын және … өтелетін немесе төленетін» → «… айырмашылықтарға байланысты … қайтарылатын не төленетін» (critic's fix); shorter stem. |
| pilot-03 | `A.kase_ar_2025.kk.p00044.c1` | near_synonyms | SOUNDS_TRANSLATED: «бір жылдан астам уақытқа арналған міндеттемелерін» → «өтеу мерзімі бір жылдан асатын міндеттемелерін» (critic's fix). |
| pilot-03 | `A.kaztransoil_ar_2023.kk.p00580.c1` | pick_instrument | ANSWER_LEAK: the stem said «банк» and only the key («Банктік кепілдік») shared the root; the guarantor is now «қаржы ұйымы». Also «жұмыс сатып алу» → «жұмыстарды сатып алу», «өтеп беруді өз мойнына алады» → «төлеуге міндеттенеді». |
| pilot-04 | `A.ardfm_insurance_market_reform_2026.kk.p00032.c1` | interpret_in_context | ANSWER_LEAK (singled-out key): only the key mentioned risk. All three distractors now also deal with the organisation's risks (risk left to the insurer, risky operations banned, risk judged by size only); key unchanged. |
| pilot-04 | `A.enpf_ar_2025.kk.p00090.c1` | pick_instrument | SOUNDS_TRANSLATED (style guide §3.4): dropped the bureaucratic «Сонымен қатар, осы қызметті жүзеге асыру барысында». |
| pilot-04 | `A.kase_results_q2_2026.kk.p00006.c3` | near_synonyms | SOUNDS_TRANSLATED: calque «қаржы құйғысы келеді» → «қаражатын салғысы келеді» (critic's fix). |
| pilot-04 | `A.nbk_mpr_2025_11.kk.p00025.c2` | near_synonyms | SOUNDS_TRANSLATED: «іс жүзінде жоққа тән» → «іс жүзінде жоқ» (critic's fix). |
| pilot-04 | `A.otbasy_ar_2025.kk.p00030.c2` | interpret_in_context | Removed the made-up attribution to «Елдің қаржы министрлігі» (not in the passage; critic's fix). |
| pilot-05 | `A.ardfm_insurance_market_reform_2026.kk.p00004.c1` | interpret_in_context | SOUNDS_TRANSLATED: key «сақтандыру қорғанысын алу үшін» → «сақтандыру қорғанысы үшін»; same meaning. |
| pilot-05 | `A.ardfm_insurance_market_reform_2026.kk.p00011.c1` | near_synonyms | SOUNDS_TRANSLATED: dropped the unnatural «қаржыда»; «құру кезінде … ұйымды тіркеу барысында нақты мөлшері» → «құрған кезде … мөлшері тіркеу кезінде». |
| pilot-05 | `A.ardfm_insurance_market_reform_2026.kk.p00017.c2` | interpret_in_context | SOUNDS_TRANSLATED: distractor «ешқандай дисконттаусыз» → «дисконттамай». |
| pilot-05 | `A.enpf_ar_2025.kk.p00080.c1` | interpret_in_context | TERM_NOT_NEEDED: the fee and salary-deduction distractors were ruled out by everyday words. New distractors are meanings the word parts could carry: an amount credited to the account (state inflation compensation) and the invested money itself; B (total balance) kept. Key unchanged. |
| pilot-05 | `A.halyk_ar_2023.kk.p00099.c2` | pick_instrument | SOUNDS_TRANSLATED: «жеке тұлғаларды қаржыландыруға … бөлді», «Клиенттер мерзімінде қайтаруға тиіс осы жиынтық қаражат … бабын құрайды» → plainer wording. |
| pilot-05 | `A.halyk_ar_2023.kk.p00235.c1` | pick_instrument | TERM_WRONG: removed the made-up abbreviations «(ННШ)», «(ТТҚ)», «(ДКТ)»; dropped the real «(ККЗ)» too, so the key is not the only option with an abbreviation. One term for credit: stem «несие портфеліндегі қарыздар» → «кредит портфелі», option D «несиелік» → «кредиттік» (the key's word). |
| pilot-05 | `A.halyk_ar_2023.kk.p00370.c1` | pick_instrument | SOUNDS_TRANSLATED (§3.4): «дайындау барысында» → «дайындағанда». |
| pilot-05 | `A.halyk_ar_2023.kk.p00103.c1` | near_synonyms | ANSWER_LEAK (single-out by synonym): the stem names «сыйақы мөлшерлемелерінің құбылуы» and the key was the only rate-related option. B «Кредиттік тәуекел» → «Кредиттік спред тәуекелі». Key unchanged. |
| pilot-05 | `A.kase_ar_2025.kk.p00031.c1` | near_synonyms | DISTRACTOR_IMPLAUSIBLE: «Жария орналастыру» and «Бастапқы жария ұсыныс (IPO)» were both ruled out by the everyday word «жария» against «шектеулі топ». C is now «Андеррайтинг» (another placement term); one weak distractor (IPO) remains, a WARNING. |
| pilot-05 | `A.kase_ar_2025.kk.p00031.c2` | near_synonyms | SOUNDS_TRANSLATED: dropped the unnatural «қаржыда». |
| pilot-05 | `A.kase_ar_2025.kk.p00085.c2` | near_synonyms | §2 preferred term: key «Жылдық инфляция» (acceptable) → «Инфляция деңгейі» (preferred). Stem reworded so it no longer contains «деңгей», which only the key would repeat. |
| pilot-05 | `A.kaztransoil_ar_2023.kk.p00459.c1` | pick_instrument | TOO_LONG / wording: «әр жыл сайын» → «жыл сайын», dropped «толықтай», «белгілі бір мөлшерде» and the misleading «тұрақты» (depreciation need not be constant); under 35 words now. |
| pilot-05 | `A.kaztransoil_ar_2023.kk.p00468.c1` | near_synonyms | MULTIPLE_CORRECT risk: option «Өтеу мерзіміне дейін ұсталатын» is the IAS 39 name for the same holding, so an expert could defend it; the stem now says «ХҚЕС 9 бойынша». Also «номиналды құнды жинау» → «… номиналды құнды алу» (critic's fix); under 35 words now. |
| pilot-05 | `A.kaztransoil_ar_2023.kk.p00468.c2` | near_synonyms | §2 preferred term: «тиімді проценттік мөлшерлеме» (calque) → «тиімді пайыздық мөлшерлеме» in the key; same meaning. |
| pilot-05 | `A.kaztransoil_ar_2023.kk.p00508.c1` | interpret_in_context | SOUNDS_TRANSLATED: «қаржылық процедурада» → «бағалауда» (critics' fix). §2 preferred term: «қазіргі құн» (not in §2) → «келтірілген құн» in the key. |
| pilot-05 | `A.nbk_mpr_2025_11.kk.p00028.c1` | pick_instrument | §2 / §3.5 preferred term: «сатылым көлемі» → «сатудан түскен түсім»; dropped the extra clause «қаражаттың түсу жиілігін есептеді». |
| pilot-05 | `A.nbk_mpr_2026_08.kk.p00031.c2` | near_synonyms | SOUNDS_TRANSLATED: «жиынтық сұранысқа тигізетін бағытын» → «жиынтық сұранысқа ықпалының бағытын» (critic's fix); dropped the hint «(кеңейтуші немесе тарылтушы)». |
| pilot-05 | `A.nbk_mpr_2026_08.kk.p00037.c1` | interpret_in_context | §2 one term per item: options mixed «салым» and «депозит» for the same thing; now «депозит» throughout, as in the excerpt. MULTIPLE_CORRECT risk: A (share of USD deposits) was a narrower version of the key; now the exchange-rate weakening pace. Key unchanged. |
| pilot-05 | `A.otbasy_ar_2025.kk.p00047.c1` | pick_instrument | §2 one term per item: «қарыз» and «несие» mixed → «қарыз» throughout; «несиесін толық жапты» → «қарызын толық өтеді» (critic's fix); dropped «қаржыда». |

### Dropped items

| Run | Item | Subtype | Reason |
|---|---|---|---|
| pilot-05 | `A.enpf_ar_2025.kk.p00025.c1` | near_synonyms | OUTSIDE_KNOWLEDGE: the key («Біржолғы зейнетақы төлемдері») is the name of a Kazakhstan pension programme (withdrawal for housing or medical care), not general finance; and two distractors (insurance payments, contributions) are ruled out by everyday words. |
| pilot-05 | `A.halyk_ar_2023.kk.p00370.c2` | pick_instrument | Dedup with the fair-value item from the same passage (p00370.c1, whose stem describes this method); the key «Ақшалай қаражаттың дисконттық қозғалысы» is an awkward literal term and the only option not of the form «… бойынша бағалау». |
| pilot-05 | `A.kase_ar_2025.kk.p00090.c1` | pick_instrument | OUTSIDE_KNOWLEDGE / ANSWER_LEAK: «бірінші сыныпты өтімділік тізімі» is a KASE-internal list, and the stem's «тез сатуға болатын» singles out the only option about liquidity. |
| pilot-05 | `A.kaztransoil_ar_2023.kk.p00126.c1` | pick_instrument | Key not clearly right: the passage's «транзиттік сақтандыру тарифтері» are Red Sea war-risk premiums, which were largely charged on hulls, so «Кеме корпусын сақтандыру тарифі» is defensible (MULTIPLE_CORRECT); the stem's «жеткізу кезеңіндегі» also singles out «транзиттік». |
| pilot-05 | `A.nbk_mpr_2025_11.kk.p00028.c2` | interpret_in_context | Dedup: mirror of the «кредиторлық берешек» item from the same passage (p00028.c3, kept); the passage states this definition almost verbatim and the 15% figure in the stem is unused. |
| pilot-05 | `A.nbk_mpr_2026_08.kk.p00031.c1` | pick_instrument | ANSWER_LEAK (single-out by synonym): the stem removes «көмірсутек секторынан» revenue and the key is the only «мұнайлық емес» option; arithmetic also rules out «Жалпы тапшылық». Can't fix without rewriting the concept. |
| pilot-05 | `A.otbasy_ar_2025.kk.p00262.c2` | near_synonyms | TERM_NOT_NEEDED: «алаяқтық» has its everyday meaning (fraud) and the stem describes fraud in plain words, so the key is found without finance knowledge. |

### Kept as is: notes for the native reviewer

These pass §8 as they stand, but a reviewer should look first:

- pilot-05 `ardfm_insurance_market_reform_2026.kk.p00015.c2` (Еурохаттама): kept as general insurance knowledge (the European accident statement is used in many countries). If the reviewer sees it as a local programme rule, it is OUTSIDE_KNOWLEDGE and should go.
- pilot-04 `kaztransoil_ar_2023.kk.p00463.c2` (пайдалану құндылығы) and pilot-05 `ardfm_insurance_market_reform_2026.kk.p00027.c2` (мемлекеттік-жекешелік әріптестік): transparent terms whose stems paraphrase the word parts. They pass under §8's naming-question rule (no shared root, all options real terms of the same kind), but they are easy.
- pilot-05 `ardfm_insurance_market_reform_2026.kk.p00033.c1` (реттеу ортасы): the passage's name for the regulatory sandbox («реттеудің ерекше режимі»). In everyday Kazakh it also means just "regulatory environment".
- pilot-05 `kase_ar_2025.kk.p00031.c2` (капиталдандыру): the market-capitalisation sense, as in the KASE passage; §2 lists the word only for capitalisation of interest.
- Easy, although revised for other reasons: pilot-05 `kase_ar_2025.kk.p00085.c2` (инфляция деңгейі) and pilot-03 `kase_ar_2025.kk.p00044.c1` (ұзақмерзімді кредиттік рейтинг). «Бағалардың өсімі» is inflation in everyday Kazakh and two distractors are weak; «бір жылдан асатын» → «ұзақмерзімді» is close to everyday meaning. Both pass §8 but a reviewer may want harder versions.
- The other as-is items had only easy-item notes, or a single weak distractor (a WARNING under §8).

## batch-01 (2026-12-14)

Reviewed on 2026-12-14 by a coding agent (Claude), by hand and with no paid calls, against the §8 Track A critic block and §2. A native speaker has not reviewed these items yet.

**Run.** Mining sampled 814 passages from the usual 10-source pool (`--per-topic 170`, DeepSeek, $0.22) and gave 262 concepts after code dedup against every earlier run (pilot-01, pilot-02, pilot-03, pilot-04, pilot-04-extra, pilot-05, smoke-01). From those, 53 were picked by hand, weighted toward the fields below target (pensions, public finance & tax, capital markets), each checked by eye for near-repeats under another name (left out, for example: ECL/ККЗ variants, real M0, current-account deficit, structural deficit, base rate, liquidity risk, ЖМЗЖ/МКЗЖ, БЗТ, risk appetite variants, market capitalisation to GDP). Halyk was capped at 9 concepts to keep it under 20% of final/. The hand-picked queue is `runs/batch-01/concept_queue.jsonl` (the miner's automatic queue is kept as `concept_queue.auto.jsonl`). The public-finance concepts come from the pool's ENPF, NBK, Otbasy and KazTransOil passages: the Tax Code is not in the pool (DESIGN §10.1 keeps it for training).

Spend: run counter $2.9717 (mining $0.2245 + 52 concepts after the first one at $0.0359); OpenRouter key usage rose from $25.0969 to $28.0443 ($2.9474). Cap was $4.50.

**Counts.** 53 concepts, 51 accepted by the pipeline (96%), 2 gave up (max attempts). In review: 34 kept as is, 15 revised, 2 dropped. 49 kept. (After the length and loan-word sweep below: 32 as is, 17 revised.)

| Subtype | Concepts | Accepted | as_is | revised | dropped in review | kept |
|---|---|---|---|---|---|---|
| near_synonyms | 26 | 26 | 17 | 8 | 1 | 25 |
| pick_instrument | 15 | 14 | 8 | 5 | 1 | 13 |
| interpret_in_context | 12 | 11 | 7 | 4 | 0 | 11 |
| **All** | **53** | **51** | **32** | **17** | **2** | **49** |

Every edited item was re-run through `tools/checks.run_checks` (draft rebuilt from the last attempt in `attempts.jsonl`, with the edited text, so the excerpt and evidence quote are checked too): no errors. `validation_warnings` on revised items is the new check output; `critic_warnings` and `critic_scores` are still from the pre-edit text. No key was changed. `postprocess.py` added four sources already used by pilot items (ARDFM reform, KASE AR, both NBK reports) to `sources/benchmark_blocklist.yaml`.

### Changes (revised items)

| Item | Subtype | Field | Change and reason |
|---|---|---|---|
| `A.enpf_ar_2025.kk.p00044.c1` | pick_instrument | capital_markets | SOUNDS_TRANSLATED / AMBIGUOUS wording: «Зейнетақы қоры кірісі … облигацияларға қаражат салды» read as the fund's own income; now the bonds' coupon is the subject. Key unchanged. |
| `A.halyk_ar_2023.kk.p00237.c2` | near_synonyms | banking | §2 one term per item: stem mixed «несие шарты» and «қарыздары»; now «қарыз» throughout. |
| `A.halyk_ar_2023.kk.p00365.c2` | pick_instrument | banking | §2 one term per item: C said «несиелік қоржын» while the stem says «несие портфелі»; now «несие портфелі». |
| `A.kase_ar_2025.kk.p00027.c1` | near_synonyms | capital_markets | MULTIPLE_CORRECT: «Клирингілік функциялар» was defensible (the clearing centre guarantees settlement), and the key was the longest option. Now asks which participant does this; distractors are other market participants (market maker, custodian, broker). Key concept unchanged. |
| `A.kase_ar_2025.kk.p00066.c1` | interpret_in_context | capital_markets | ANSWER_LEAK (single-out) / TERM_NOT_NEEDED: «жасыл» means environmental in everyday Kazakh and the key was the only environmental option. Distractors are now other environment-linked bonds (sustainability-linked, bond of an eco company with general use of proceeds, catastrophe bond). Key shortened to the same length as the others, same meaning. |
| `A.kase_ar_2025.kk.p00125.c1` | pick_instrument | capital_markets | ANSWER_LEAK (code: key over 30% longer): D and A now also name a «… мөлшерлемесі», like the key. |
| `A.kaztransoil_ar_2023.kk.p00456.c2` | near_synonyms | accounting_ifrs | ANSWER_LEAK (single-out): the stem says the items are not in «пайда немесе залал» and all three distractors were «… пайда», so the key was the only option without «пайда». New distractors are income terms (deferred income, other operating income, total comprehensive income). Key unchanged. |
| `A.kaztransoil_ar_2023.kk.p00479.c2` | near_synonyms | pensions_social | TERM_WRONG: «таза келтірілген құн» is NPV; the obligation is measured at present value («келтірілген құн»). |
| `A.kaztransoil_ar_2023.kk.p00491.c1` | pick_instrument | public_finance_tax | SOUNDS_TRANSLATED / LANGUAGE: calque «кіріс ҚҚС-ын» (входящий НДС) → «сатып алулар бойынша төлеген ҚҚС сомасын»; the question now asks for the VAT treatment, so «Өтеуге жататын ҚҚС» (an amount, not a treatment) is not a second reading. Key unchanged. |
| `A.kaztransoil_ar_2023.kk.p00566.c1` | interpret_in_context | corporate_finance_risk | ANSWER_LEAK (code: key clearly the longest): key shortened from 17 to 11 words, same meaning. |
| `A.nbk_mpr_2025_11.kk.p00007.c3` | near_synonyms | public_finance_tax | OUTSIDE_KNOWLEDGE risk: dropped the company name «Бәйтерек» ұлттық басқарушы холдингі and «Қазақстанның»; now a general description. Key unchanged. |
| `A.otbasy_ar_2025.kk.p00041.c2` | near_synonyms | corporate_finance_risk | ANSWER_LEAK (code: key clearly the longest): «VaR (Value at Risk)» → «VaR әдісі»; also drops the English expansion. |
| `A.otbasy_ar_2025.kk.p00049.c1` | near_synonyms | public_finance_tax | TERM_NOT_NEEDED: all three distractors (subsidy, transfer, grant) were non-repayable, so the everyday meaning of «кредит» solved it. New distractors: government borrowing, budget investment, state guarantee. Stem uses the Budget Code wording «қайтарымдылық». Key unchanged. |
| `A.otbasy_ar_2025.kk.p00192.c2` | pick_instrument | corporate_finance_risk | MULTIPLE_CORRECT: «Несие тәуекелі» was defensible (falling collateral value is credit risk). The question now asks for the type of climate risk; distractors are liability risk and reputational risk. Key unchanged. |
| `A.otbasy_ar_2025.kk.p00212.c2` | near_synonyms | banking | §2 one term per item: stem mixed «ипотекалық кредит» and «несие сомасы»; now «кредит» throughout. |

### Dropped items

| Item | Subtype | Field | Reason |
|---|---|---|---|
| `A.enpf_ar_2025.kk.p00037.c1` | pick_instrument | pensions_social | TERM_NOT_NEEDED: «әртараптандыру» has the same meaning in everyday Kazakh (to spread out), and «Шоғырландыру» is its everyday opposite, so the stem's description of spreading the money solves it. Distractors that are also forms of spreading (e.g. asset allocation) would be defensible keys. |
| `A.nbk_mpr_2025_11.kk.p00020.c1` | near_synonyms | monetary_macro | Near-repeat inside the batch: like `enpf_ar_2025.kk.p00034.c1` (нақты кірістілік, kept), it tests nominal vs real (adjusted for inflation); «Еңбек өнімділігі» was also a weak distractor. |

### Gave up in the pipeline (not regenerated)

- `enpf_ar_2025.kk.p00056.c1` (базалық салықтық шегерім, pick_instrument): salvageable. Each attempt's stem ruled out two distractors by its own wording («ерікті», «жарналарына тәуелсіз»). Distractors that are other fixed deductions from income would fix it.
- `nbk_mpr_2026_08.kk.p00034.c2` (жинақтау нормасы, interpret_in_context): salvageable. The distractors were deposit metrics while the key was about household income; options on the same dimension (share of income spent on consumption, savings to GDP, marginal propensity to save) would fix it.

### For the native reviewer

- `ardfm_insurance_market_reform_2026.kk.p00027.c1` (сақтандырумен қамту): C (premiums to GDP) is what «insurance penetration» means internationally. The excerpt (3,2% nationally, 7,7% in Almaty, for housing) points to the share of insured objects, so the key holds, but check the reading.
- `nbk_mpr_2025_11.kk.p00008.c1` (инфляциялық күтулер): «Инфляциялық болжам» is close; the stem's «пікірі мен бағалауы» of agents points to expectations.
- `nbk_mpr_2025_11.kk.p00018.c1` (негізгі капиталға инвестициялар): «Жалпы инвестициялар» is broader (adds inventories), not the same; check it reads that way.
- `kaztransoil_ar_2023.kk.p00456.c2` (өзге жиынтық кіріс), revised: the new distractor «Жиынтық кіріс» (total comprehensive income) includes profit or loss, so it does not fit «not recognised in profit or loss»; check it is not read as a second key.
- `kaztransoil_ar_2023.kk.p00570.c1` (трансфертті баға белгілеу бойынша бақылау): in management accounting «трансферттік баға» means internal prices (option C); «бақылау» and the excerpt point to tax control.
- `nbk_mpr_2026_08.kk.p00007.c1` (нысаналы трансферттер): «нысаналы» is close to its everyday meaning (earmarked), and «Бюджеттік кредиттер» is ruled out by «қайтарымсыз». Passes §8 but is easy. It also mirrors `otbasy_ar_2025.kk.p00049.c1` (бюджеттік кредит).
- `kaztransoil_ar_2023.kk.p00479.c2` (ағымдағы қызметтер құны): the stem's «есепті кезеңдегі» lines up with «ағымдағы» against «бұрынғы»; transparent, easy.
- `kase_ar_2025.kk.p00027.c1` (орталық контрагент), revised: check «Кастодиан банк» and «Биржалық маркет-мейкер» read naturally.
- `halyk_ar_2023.kk.p00359.c3` (пайыздық маржа): in ALM text «оң пайыздық маржа» may mean the spread between asset and liability rates; the key gives net interest margin (NII to assets). No spread option, so no second key.
- Easy items (pass §8): real return (`enpf_ar_2025.kk.p00034.c1`), deflation (`nbk_mpr_2025_11.kk.p00004.c1`), coupon rate (`halyk_ar_2023.kk.p00320.c1`), primary market (`kase_ar_2025.kk.p00100.c1`).

## Length and loan-word sweep (2026-12-14)

After commit 980f7ce made a clearly longest key a code error and added the loan-word warning, all 98 items were checked by code and read by hand for keys that stand out by length, detail, hedging or a bracket. Six items changed; no key changed. The pilot tables above count the changes, and so do the batch-01 tables.

| Run | Item | Change and reason |
|---|---|---|
| pilot-03 | `A.halyk_ar_2023.kk.p00322.c1` | Key clearly the longest (54 vs 43 characters): distractors «Ағымдағы табыс салығы бойынша активтер мен міндеттемелер» and «Кейінге қалдырылған салық бойынша шығыстар мен кірістер» (same concepts, longer). |
| pilot-03 | `A.kaztransoil_ar_2023.kk.p00580.c1` | Key clearly the longest (16 vs 10): «Аккредитив» → «Құжаттамалық аккредитив», «Кепілзат» → «Мүлік кепілі». |
| pilot-04 | `A.kaztransoil_ar_2023.kk.p00463.c2` | Key clearly the longest (19 vs 15): «Теңгерімдік құн» → «Амортизацияланған құн». Was as_is. |
| pilot-04 | `A.kase_results_q2_2026.kk.p00006.c3` | The key was the only option with a bracket: «(ETF)» dropped from «Биржалық инвестициялық қор». |
| batch-01 | `A.halyk_ar_2023.kk.p00078.c1` | Mixed «қарыз» / «кредит»: «қарыздар» → «кредиттер» throughout, matching the passage term «проблемалық кредиттер»; «қарыз алушы» kept (fixed term). Was as_is. |
| batch-01 | `A.otbasy_ar_2025.kk.p00023.c1` | Mixed «несие» / «қарыз»: option D «несиені» → «қарызды». Was as_is. |

Read but left: `enpf_ar_2025.kk.p00090.c1` (key 22 vs 19 characters), `ardfm_insurance_market_reform_2026.kk.p00027.c2` (32 vs 28) and `kaztransoil_ar_2023.kk.p00570.c1` (105 vs 95): the differences are small, and the code check passes them.

## batch-02 (2026-12-14)

Reviewed on 2026-12-14 by a coding agent (Claude), by hand and with no paid calls, against the §8 Track A critic block and §2. Every accepted item was read, whatever the critics said. A native speaker has not reviewed these items yet. Run at commit 626721f.

**Concepts.** The pool was nearly mined out: every filtered ENPF, NBK, ARDFM and KASE passage had been mined in an earlier run. So the queue came from three places, all checked against final/ and every excluded run for repeats and near-repeats under another name:

- 349 passages never mined before (KazTransOil, Otbasy, KASE, ENPF, ARDFM, NBK; Halyk left out because of its share), with a wider word filter for this run only (40–700 words, digits up to 30%; the committed config is unchanged). DeepSeek, $0.0679, 140 usable candidates. The config and passage list were scratch files; the miner's automatic queue is kept as `runs/batch-02/concept_queue.auto.jsonl`.
- Candidates mined in earlier runs but never queued (pilot-02 to batch-01): free.
- 10 concepts built by hand from a verbatim sentence of the passage, because the pensions and public-finance candidates left were mostly repeats (МЗЖ, ЖМЗЖ, МКЗЖ, БЗТ, replacement rate, VAT, transfers, fiscal stimulus, structural deficit). They are marked `.c4`/`.c5` ids: solidarity pension, compulsory social insurance, subsistence minimum (ENPF, ARDFM); fiscal rules, debt service, tax preferences (NBK); coupon subsidy (Otbasy); controlled foreign company (KazTransOil); primary dealers (KASE Q2); cross-subsidy (ARDFM). Two of them came from miner candidates dropped only because the quote was not verbatim.

57 concepts were picked by hand (30 near_synonyms, 17 pick_instrument, 10 interpret_in_context), weighted toward pensions & social funds (9) and public finance & tax (10), with monetary & macro 8 and 6 for each other field. Halyk capped at 6, KazTransOil at 12 to stay under 20% of final/. Left out as near-repeats, for example: real GDP and nominal wage (real vs nominal is in final/), deposit dollarization, reverse repo, recoverable amount, NPL, LTV, current-account deficit, budget deficit, investment income, sub-portfolio, pension assets, scheduled pension payments, carbon quotas (KazTransOil share). Sixteen concept ids that earlier queues had used for other terms were renumbered (`.c8`/`.c9`). The queue is `runs/batch-02/concept_queue.jsonl`, with the planned field per concept in `planned_fields.json`.

**Spend.** Run counter $4.0381 (mining $0.0679 + 57 concepts; the first concept alone $0.1385). OpenRouter key usage rose from $28.0686 to $32.0835 ($4.0149). Cap was $4.50. Credit left on the key: $7.92.

**Counts.** 57 concepts, 50 accepted by the pipeline (88%), 7 gave up (max attempts). In review: 20 kept as is, 28 revised, 2 dropped; 48 kept (after the follow-up check below: 18 as is, 30 revised). Good without edits: 20 of 50 accepted (40%; batch-01 67%). The review was stricter than batch-01's on stems that rule out distractors and on single-out keys, so the two rates are not directly comparable.

| Subtype | Concepts | Accepted | as_is | revised | dropped in review | kept |
|---|---|---|---|---|---|---|
| near_synonyms | 30 | 26 | 10 | 16 | 0 | 26 |
| pick_instrument | 17 | 17 | 5 | 10 | 2 | 15 |
| interpret_in_context | 10 | 7 | 3 | 4 | 0 | 7 |
| **All** | **57** | **50** | **18** | **30** | **2** | **48** |

Every kept item was re-run through `tools/checks.run_checks` (draft rebuilt from the accepted attempt in `attempts.jsonl`, with the edited text): no errors. `validation_warnings` on revised items is the new check output; `critic_warnings` and `critic_scores` are from the pre-edit text. **One key text changed** (`nbk_mpr_2026_08.kk.p00031.c5`, same letter, see the table). Critic warning locations (letters) refer to the pipeline's letter order, not to the letters after postprocess's re-shuffle. `postprocess.py` added `kase_results_q2_2026` to `sources/benchmark_blocklist.yaml` (already used by a pilot item).

### Changes (revised items)

| Item | Subtype | Field | Change and reason |
|---|---|---|---|
| `enpf_ar_2025.kk.p00008.c1` | near_synonyms | public_finance_tax | ANSWER_LEAK (single-out): the stem's «азаматтардың» matched only «Жеке» and ruled out «Корпоративтік» by everyday meaning; its «зейнетақы төлемдерінен» also clashed with the passage (ENPF lump-sum payments are exempt). The stem now describes withholding from an employee's wage, where social tax (paid by the employer itself) and CIT are the confusions. Key unchanged. |
| `enpf_ar_2025.kk.p00011.c8` | near_synonyms | monetary_macro | One term per item: the stem mixed «қызметкерлер» and «жұмысшылар»; now «қызметкерлер» only. |
| `enpf_ar_2025.kk.p00013.c4` | near_synonyms | pensions_social | OUTSIDE_KNOWLEDGE: «1998 жылға дейінгі еңбек өтілі» is a Kazakhstan rule, and only that rule separated the key from «Базалық зейнетақы» (also budget-funded). The stem now gives the general features of a solidarity pension: budget-funded and tied to past earnings and service (the basic pension is not earnings-related). Key unchanged. |
| `enpf_ar_2025.kk.p00016.c4` | near_synonyms | pensions_social | OUTSIDE_KNOWLEDGE: the stem asked which indicator the basic pension is set from by the annual budget law, a Kazakhstan rule (the monthly calculation index is also set by that law). It now asks for the general concept, the money value of minimum needs. MULTIPLE_CORRECT risk: «Кедейлік шегі» (poverty line) is often set equal to the subsistence minimum; replaced by «Тұтыну бағаларының индексі». Key unchanged. |
| `enpf_ar_2025.kk.p00048.c2` | pick_instrument | pensions_social | MULTIPLE_CORRECT risk: «Эталондық үлес» (benchmark weight) often equals the strategic target weight, so an expert could defend it; now «Нарықтық үлес». TOO_LONG: stem cut to about 30 words, set in a pension portfolio (the source is ENPF). Key unchanged. |
| `enpf_ar_2025.kk.p00054.c2` | near_synonyms | pensions_social | ANSWER_LEAK (single-out): no distractor was on the key's dimension (return over a whole period), so «басынан аяғына дейінгі толық өсім» pointed to «жинақталған»; «Салыстырмалы кірістілік» was weak, and «Нақты кірістілік» could also be stated for the whole period. Distractors now: annualised average return, current yield, dividend yield. Key unchanged. |
| `enpf_ar_2025.kk.p00080.c9` | pick_instrument | pensions_social | DISTRACTOR_IMPLAUSIBLE: «Инвестициялық шығын» ran against the stem's «табыстан»; now «Кастодиандық төлем» (another fee on the same assets). «Дивиденд» → «Дивидендтік төлем» so the options are similar in length. SOUNDS_TRANSLATED: stiffer stem «басқарушы ұйымның пайдасына белгілі бір сома ұсталады» reworded. Key unchanged. |
| `halyk_ar_2023.kk.p00069.c2` | pick_instrument | banking | TOO_LONG: dropped the unused figures (1,5 and 150 млрд теңге). Dropped «пайыздық» from «пайыздық көрсеткіш», which only distractor D («таза пайыздық маржа») repeated. Key unchanged. |
| `halyk_ar_2023.kk.p00069.c3` | pick_instrument | banking | TERM_NOT_NEEDED / ANSWER_LEAK: the key is a descriptive name and was the only option comparing costs with income (ROA, ROE and non-interest costs to assets), so the stem's words matched it. All four options are now cost or profit ratios to income or assets; the reader must know that salaries, IT and rent are operating (not interest) costs. Stem's «барлық сома» (would include interest) replaced by a list. Key unchanged. |
| `halyk_ar_2023.kk.p00269.c8` | near_synonyms | insurance | MULTIPLE_CORRECT risk: «Кейінге қалдырылған сақтандыру кірісі» reads as the pre-IFRS 17 unearned profit; now «Қаржылық емес тәуекелге түзету» (the other IFRS 17 component). SOUNDS_TRANSLATED: «полистер тобын жасасу» → «сақтандыру шарттарының тобын жасасқан кезде». Key unchanged. |
| `halyk_ar_2023.kk.p00308.c8` | pick_instrument | insurance | TERM_WRONG: «Табыс етілмеген сыйлықақылар резерві» reads as 'not submitted'; the Kazakh regulatory name of the unearned premium reserve is «еңбекпен табылмаған сыйлықақылар резерві». Key unchanged. |
| `halyk_ar_2023.kk.p00355.c3` | near_synonyms | corporate_finance_risk | Latin letters in a Kazakh option: «GAP-талдау» → «ГЭП-талдау», the spelling in the Otbasy report. Key unchanged. |
| `kase_ar_2025.kk.p00106.c1` | near_synonyms | accounting_ifrs | SOUNDS_TRANSLATED / imprecise: «тапқан кірісінен» (income, not profit) → «таза табысының» (§2 acceptable for net profit). «Таза пайда» was ruled out by the stem's logic (the part of profit left), and «Резервтік капитал» is also built from undistributed profit (MULTIPLE_CORRECT risk); now other equity lines, other comprehensive income and share premium. Key unchanged. |
| `kase_results_q2_2026.kk.p00007.c4` | pick_instrument | public_finance_tax | DISTRACTOR_IMPLAUSIBLE: «Брокерлер» (agents for clients' orders) was weak and the key was over 30% longer than the distractors' average; now «Инвестициялық дилерлер» (dealers without the primary-dealer duties). Key unchanged. |
| `kaztransoil_ar_2023.kk.p00349.c1` | pick_instrument | public_finance_tax | Stem rules out a distractor: «ауқымды тексерулердің алдын алуға» contradicted «Кешенді салықтық тексеру». TOO_LONG: the fictional «Альфа» АҚ dropped, under 35 words. Key unchanged. |
| `kaztransoil_ar_2023.kk.p00353.c1` | near_synonyms | corporate_finance_risk | AMBIGUOUS / DISTRACTOR_IMPLAUSIBLE: «Сыни тәуекел» is a severity class, and the passage lists critical risks among those re-assessed after mitigation; «Тәуекел-фактор» was ruled out by the everyday meaning of «фактор». Now risk appetite and risk profile. Key unchanged. |
| `kaztransoil_ar_2023.kk.p00454.c1` | near_synonyms | accounting_ifrs | TERM_NOT_NEEDED: «Шоғырландыру валютасы» is not an IAS 21 term, and «Есептілік валютасы» is the old name of «Ұсыну валютасы» (two options for one concept). Now foreign currency (IAS 21) and transaction currency. Stem uses the IAS 21 definition (primary economic environment). Key unchanged. |
| `kaztransoil_ar_2023.kk.p00486.c1` | interpret_in_context | accounting_ifrs | MULTIPLE_CORRECT risk: «Шартты өтеу» (contingent consideration, IFRS 3) could be defended for a conditional bonus; now «Ақшалай емес өтеу» (another IFRS 15 kind of consideration). «15 ҚЕХС (IFRS)» → «ХҚЕС 15», as in earlier items. Key unchanged. |
| `kaztransoil_ar_2023.kk.p00487.c1` | pick_instrument | accounting_ifrs | ANSWER_LEAK (test-wise): «Делдал» and «Агент» mean the same thing, so both could be ruled out together; «Делдал» → «Кастодиан» (holds goods without controlling them). One weak distractor («Кепілгер») remains, a WARNING. Key unchanged. |
| `kaztransoil_ar_2023.kk.p00569.c1` | near_synonyms | public_finance_tax | MULTIPLE_CORRECT risk: in the Civil Code «тұрақсыздық айыбы» covers both айыппұл and өсімпұл, so it is a genus of the key; now «Өтемақы». TOO_LONG: the per-day condition was stated twice. Key unchanged. |
| `nbk_mpr_2025_11.kk.p00001.c9` | interpret_in_context | monetary_macro | ANSWER_LEAK (naming question): the stem's «инфляцияны» shared the key's root. The stem now says «тұтыну бағаларының жылдық өсімі». «Инфляцияны индекстеу» (not a policy regime) → «Баға деңгейін таргеттеу», the regime that targets a price level, not its yearly growth. Key unchanged. |
| `nbk_mpr_2025_11.kk.p00025.c8` | interpret_in_context | monetary_macro | §2 one term per item (code warning): B said «несиелер» and C «қарыз»; now «кредит» in both. Key unchanged. |
| `nbk_mpr_2026_08.kk.p00020.c2` | near_synonyms | monetary_macro | ANSWER_LEAK risk (single-out): the key was the only option whose everyday word (кірістер) fits dividends, interest and wages. Now the financial account (where foreign investors' capital flows go) and current transfers (secondary income, e.g. remittances) are the confusions. Key unchanged. |
| `nbk_mpr_2026_08.kk.p00022.c1` | near_synonyms | monetary_macro | DISTRACTOR_IMPLAUSIBLE (two): «Жалпы инфляция» was ruled out by the stem's «есепке алмай», and «Импорттық инфляция» had no link to the stem. Now other partial inflation measures: paid services and non-food inflation (non-food still includes energy). Key unchanged. |
| `nbk_mpr_2026_08.kk.p00031.c4` | near_synonyms | public_finance_tax | DISTRACTOR_IMPLAUSIBLE (two, stem rules them out): «Бюджеттік жоспарлау» and «Бюджеттік бағдарлама» are not limits, against the stem's «сандық шектеулері». Now budget sequestration and fiscal impulse. Key unchanged. |
| `nbk_mpr_2026_08.kk.p00031.c5` | interpret_in_context | public_finance_tax | GOLD_NOT_SUPPORTED (key text corrected, same letter): the key included the principal, but in Kazakh budget usage «борышқа қызмет көрсету» is the payment of interest and fees, and principal is «борышты өтеу»; the excerpt speaks of debt service as spending («шығындары»). Key now interest and fees only; the principal repayment is a distractor (replacing the weak «мемлекеттік қызметтер» option). The key was also the most detailed option. «қарыз» → «борыш» for the debt itself. |
| `nbk_mpr_2026_08.kk.p00035.c2` | pick_instrument | monetary_macro | ANSWER_LEAK (shared root): the stem's «сатады» shared «сат-» only with the key («сатып алуды»). The stem now says «алтын қорын толықтырған», «валютасын нарыққа ұсынады». Key unchanged. |
| `otbasy_ar_2025.kk.p00138.c1` | pick_instrument | corporate_finance_risk | DISTRACTOR_IMPLAUSIBLE: liquidity and credit risk had no link to a regulatory fine, so the stem ruled them out. Now reputational and strategic risk, which a fine can also touch. Key unchanged. |

### Dropped items

| Item | Subtype | Field | Reason |
|---|---|---|---|
| `kaztransoil_ar_2023.kk.p00530.c8` | pick_instrument | monetary_macro | ANSWER_LEAK / OUTSIDE_KNOWLEDGE: the stem names the issuer as the body that runs monetary policy and every distractor has another issuer, so the key is found from the issuer alone; «Ұлттық Банктің ноталары» is the local name of central bank bills, and options that all name the National Bank would be made-up instruments. Can't fix without a new concept. |
| `otbasy_ar_2025.kk.p00038.c4` | pick_instrument | public_finance_tax | TERM_NOT_NEEDED / DISTRACTOR_IMPLAUSIBLE: «субсидиялау» has its everyday meaning, and the stem («пайыздық төлемнің бір бөлігін бюджет қаражаты есебінен өтеу») is its definition, so the stem's own words rule out the tax break and the budget loan. Any distractor on the same dimension (the state pays part of the interest) would be a second key. |

### Gave up in the pipeline (not regenerated)

- `otbasy_ar_2025.kk.p00046.c1` (аралық қарыз, near_synonyms): salvageable. The last attempt failed only on a root leak (stem «арадағы уақытты жабу» vs key «аралық»); a stem without «ара-» would fix it.
- `ardfm_insurance_market_reform_2026.kk.p00041.c4` (тоғыспалы субсидиялау, interpret_in_context): salvageable. The last attempt failed only on two possessive endings («құруын», «қайта табыстауын»).
- `otbasy_ar_2025.kk.p00250.c8` (үш қорғаныс желісі, interpret_in_context): salvageable as pick_instrument with a scenario; every excerpt stated the key.
- `otbasy_ar_2025.kk.p00212.c8` (ЖТСМ, near_synonyms): maybe. Attempts used made-up abbreviations and then the textbook effective annual rate as a distractor (MULTIPLE_CORRECT); distractors such as the nominal rate, the base rate and the IFRS effective interest rate would avoid that.
- `kaztransoil_ar_2023.kk.p00544.c1` (defined-benefit pension obligation), `ardfm_insurance_market_reform_2026.kk.p00049.c1` (unit-linked product), `ardfm_insurance_guarantee_explainer_2022.kk.p00003.c9` (transfer of obligations to the guarantee fund): not salvageable cleanly. Each attempt's stem ruled out distractors by its own words, or a second option was defensible; the last one's excerpt states the key.

### For the native reviewer

- `nbk_mpr_2026_08.kk.p00031.c5` (мемлекеттік борышқа қызмет көрсету): the key now says interest and fees only, following the Kazakh budget usage (principal repayment is «борышты өтеу»). In English, "debt service" often includes principal. Confirm the Kazakh reading.
- Hand-built concepts (see above): check that each reads as general finance, not a local programme rule. Most at risk: `enpf_ar_2025.kk.p00016.c4` (ең төменгі күнкөріс деңгейі: «күнкөріс» is close to its everyday meaning, so it is easy), `kaztransoil_ar_2023.kk.p00561.c4` (бақыланатын шетелдік компания: with a 30% stake an accountant could think of an associate; «салық заңнамасында» points to the tax term), and `kase_results_q2_2026.kk.p00007.c4` (бастапқы дилерлер, tagged public_finance_tax as government debt management).
- `otbasy_ar_2025.kk.p00020.c1` (мемлекеттік сыйлықақы on housing savings): kept as a general contract-savings concept; if read as a local programme rule, it is OUTSIDE_KNOWLEDGE.
- `ardfm_insurance_market_reform_2026.kk.p00032.c9` (тәуекелдерді жеке бағалау, ORSA): the passage's name; check it is the established Kazakh term and that «Стресс-тестілеу» is not read as a second key.
- `enpf_ar_2025.kk.p00043.c1` (өтелуі тиіс орташа алынған кірістілік): the passage's wording for YTM; «өтелгенге дейінгі кірістілік» may be more natural.
- `halyk_ar_2023.kk.p00308.c8` (IBNR), revised: the key's name describes the stem («орын алған, бірақ мәлімделмеген»), so it is easy; check «Еңбекпен табылмаған сыйлықақылар резерві».
- `nbk_mpr_2025_11.kk.p00006.c4` (салықтық жеңілдіктер): «Салықтық шегерімдер» is a narrower form of tax relief; the stem's «толықтай босату» should rule it out.
- `nbk_mpr_2026_08.kk.p00020.c2` (кірістер балансы), revised: the stem's wages from abroad are compensation of employees (primary income); check «Ағымдағы трансферттер» (remittances) is not read as a second key.
- `nbk_mpr_2026_08.kk.p00022.c1` (базалық инфляция), revised: «Тағамдық емес инфляция» excludes food but not energy; check it reads as clearly narrower.
- `kase_ar_2025.kk.p00002.c2` (маркет-мейкинг): batch-01's central-counterparty item has «Биржалық маркет-мейкер» as a distractor; here it is the key. Different concept tested, but related.
- Fields: pension-fund investment items (`enpf_ar_2025` p00039, p00048, p00054, p00080) are tagged pensions_social, as earlier ENPF items were (benchmark portfolio, real return); they test investment concepts set in a pension fund. `enpf_ar_2025.kk.p00011.c8` (median wage) is tagged monetary_macro.
- Easy items (pass §8): residual risk, net realisable value, precautionary motive, cumulative return, median wage, open currency position, inflation targeting, actuarial method.

### Follow-up check (2026-12-14)

A second read of all 146 items found three batch-02 items to fix. No key letter changed.

| Item | Subtype | Change and reason |
|---|---|---|
| `kase_ar_2025.kk.p00128.c8` | near_synonyms | ANSWER_LEAK (single-out by synonym): the stem's «мәміленің екінші тарапы» matched only the key «Қарсы әріптестің тәуекелдері». «Операциялық қызмет тәуекелдері» → «Эмитенттің кредиттік тәуекелдері» (another party's default). Settlement risk was not used because it is a kind of counterparty risk. Was as_is. |
| `kase_ar_2025.kk.p00104.c1` | near_synonyms | Too easy: the key was the only cash-settled option, so «жеткізілімсіз» matched the stem. «Жеткізіліммен фьючерс» → «Есептік валюталық форвард» (cash-settled, over the counter; the stem's «биржада» separates it), «Валюталық форвард» → «Валюталық своп». Was as_is. |
| `nbk_mpr_2026_08.kk.p00035.c2` | pick_instrument | Key wording: «айналау» → «бейтараптандыру» (sterilisation), same meaning; «бейтараптандыру» dropped from the stem to avoid a shared root. |

## topup-01 (2026-12-14): 146 → 150, then freeze

Reviewed on 2026-12-14 by a coding agent (Claude), by hand and with no paid calls in review, against the §8 Track A critic block, §2 and the traps found in batch-02. A native speaker has not reviewed these items yet. No new sources. Run at commit a751b89 plus the hint change below.

**What ran.** The four batch-02 give-ups marked salvageable, in that order: interim loan, cross-subsidy, three lines of defence, ЖТСМ. Each concept got a curator hint (new optional `writer_hint` in the concept queue; the writer sees it as a `user_hint` block, added to [gen_v5](../../../docs/prompts/track_a/gen_v5.md), only when set, so earlier runs are unchanged). Each hint said why the concept failed before and what to avoid; they are in `runs/topup-01/concept_queue.jsonl`. Three lines of defence was re-run as pick_instrument without an excerpt, because every interpret_in_context excerpt had stated the key.

**Spend.** Run counter $0.3901 (cap $1.00, passed as `--max-spend`). OpenRouter key usage rose from $32.1067 to $32.4968 ($0.3901). Credit left: $7.50.

**Counts.** 4 concepts, 4 accepted by the pipeline (at attempts 2, 2, 1, 3). In review: 1 kept as is, 2 revised, 1 dropped; 1 item built by hand to reach 150.

| Item | Subtype | Field | Status | Change and reason |
|---|---|---|---|---|
| `otbasy_ar_2025.kk.p00046.c1` (аралық қарыз) | near_synonyms | banking | as_is | Stem is general bridge financing, no programme rules, no «ара-» root; distractors are other loan structures (tranche, subordinated, revolving), none broader than the key. A critic warned that «уақытша» is close in meaning to «аралық» (warning only). |
| `ardfm_insurance_market_reform_2026.kk.p00041.c4` (тоғыспалы субсидиялау) | interpret_in_context | insurance | revised | A «Тәуекелдің бір бөлігін және оны өтеу жауапкершілігін басқа ұйымға қайта табыстау» (stiff calque «қайта табыстау»; it also described reinsurance, which the hand-built item tests) → «Сақтандыру жағдайы кезінде залалды сақтанушы мен сақтандырушы арасында үлеспен бөлісу» (loss sharing, same length). |
| `otbasy_ar_2025.kk.p00250.c8` (үш қорғаныс желісі) | pick_instrument | corporate_finance_risk | revised | B «Тәуекел-аппетит стратегиясы» (loan word mixed into the term) → «Тәуекел-тәбет шеңбері», as in batch-02's residual-risk item. «Төрт көз қағидаты» keeps a number among the distractors so «Үш» alone does not single out the key. |
| `otbasy_ar_2025.kk.p00212.c8` (ЖТСМ) | near_synonyms | banking | **dropped** | The writer made the key «Номиналды пайыздық мөлшерлеме» and put ЖТСМ, the concept, among the distractors, where the stem's own words («несиенің толық құнын көрсететін ЖТСМ») rule it out. The item no longer tested ЖТСМ, nominal vs real rate is already in final/, and fixing it would change the key's meaning. It also mixed «несие/қарыз». |
| `ardfm_insurance_market_reform_2026.kk.p00028.c4` (қайта сақтандыру) | near_synonyms | insurance | **hand_built** | Built by hand (no LLM call, not seen by the critics) from the verbatim sentence «Коммерциялық сақтандыру ұйымдарын мемлекет қайта сақтандырады, бұл ауқымды тәуекелдерге байланысты негізделген.» of an already-mined passage. Reinsurance is not tested anywhere in final/; pilot-03 tried it (`p00014.c1`) and gave up only because critics flagged typos in that passage. Distractors: coinsurance, mutual insurance, double insurance, all two words with «сақтандыру», so no option is singled out by form. Insurance was the thinnest field. |

Letters were kept as rendered; audit-01 later re-shuffled them.

**Free checks on all 150.** `tools/checks.run_checks` was re-run on every row of final/ (draft rebuilt from the row; excerpt span found from `context_kk`). Two errors, both false positives in pilot items: the mined term was an abbreviation («ETF», «ККЗ») and the items spell it out («Биржалық инвестициялық қор», «Күтілетін кредиттік зиян»). Warnings: 99 terms not in §2, 6 stems over 35 words, 4 keys more than 30% longer than the distractors (pilot-03 to pilot-05 items, below the error threshold, unchanged). `topup-01` added to `mining.exclude_runs`.

### For the native reviewer (topup-01, read first)

- `ardfm_insurance_market_reform_2026.kk.p00028.c4` (қайта сақтандыру): hand-built and never seen by a critic. Check that the stem («өзі қабылдаған ... тәуекелдің бір бөлігін ... береді») separates reinsurance from «Ортақ сақтандыру» (coinsurance) clearly, and the wording overall.
- `otbasy_ar_2025.kk.p00046.c1` (аралық қарыз): the passage's term is Otbasy's interim loan in the housing-savings system; the item asks for general bridge financing. Check that «аралық қарыз» is the natural general term (vs «көпір қарызы»), and whether «уақытша» makes it too easy.
- `ardfm_insurance_market_reform_2026.kk.p00041.c4` (тоғыспалы субсидиялау): is «тоғыспалы» the established word (vs «өзара субсидиялау»)? The excerpt explains the cause (flat premium), so check it does not state the key.
- `otbasy_ar_2025.kk.p00250.c8` (үш қорғаныс желісі): check «Тәуекел-тәбет шеңбері» and «Өкілеттіктер матрицасы» as Kazakh terms; a critic noted the three described roles make the count easy.

## audit-01 (2026-12-14): fixes from the pre-freeze audit, 150 → 144

Fixes for [docs/archive/audits/track_a_audit.md](../../../docs/archive/audits/track_a_audit.md), made by a coding agent (Claude) by hand with no model calls, against the §8 Track A critic block and §2. Input: final/ at ce5f683. A native speaker has not reviewed these changes. On every item changed here, `critic_warnings` and `critic_scores` describe the text before this edit. They were not re-run, because that needs paid calls. Each changed item's `change_note` ends with an `audit-01 (2026-12-14): …` part.

**MAJOR items fixed (10).** `#` is the line number in the audit (old) and in items.jsonl now (new). No key's meaning changed.

| Old # → new # | Item | Audit finding | Change |
|---|---|---|---|
| 107 → 101 | `enpf_ar_2025.kk.p00048.c2` (нысаналы үлес) | «Инвестициялық шектеу» defensible (stem showed only selling down to 20%) | Stem rebalances both ways (sell above 20%, buy back below), which a ceiling never requires. «Инвестициялық шектеу» → «Шекті үлес» (same ceiling reading, same length as the others). |
| 3 → 3 | `kase_ar_2025.kk.p00044.c1` (ұзақмерзімді кредиттік рейтинг) | Stem paraphrased the key («өтеу мерзімі бір жылдан асатын») | Stem gives a Fitch triple: «BBB» (long-term scale), «F2» (short-term scale), outlook «Тұрақты». Each distractor matches one part. |
| 6 → 6 | `ardfm_insurance_market_reform_2026.kk.p00032.c1` (тәуекелге бағдарланған қадағалау) | Key the only balanced «both» option; distractors had absolute words | Distractors are three real supervisory models with no absolute words (formula-based compliance, reactive supervision, prior approval of tariffs). Every option mentions «қатер». Key reworded with the same meaning. |
| 50 → 47 | `ardfm_insurance_market_reform_2026.kk.p00003.c1` (залалдылық) | «Табыстылық», «Өтімділік» implausible | Four insurance ratios: combined ratio, claims frequency, expense ratio. Key «Залалдылық» → «Залалдылық коэффициенті» to match their form. |
| 58 → 55 | `enpf_ar_2025.kk.p00044.c1` (өзгермелі мөлшерлеме) | Stem defined «өзгермелі» | Defining clause dropped; asks for the type both coupons share. «Тиімді мөлшерлеме» → «Инфляцияға индекстелген мөлшерлеме» (fits one formula only), «Нақты мөлшерлеме» → «Нақты сыйақы мөлшерлемесі». |
| 103 → 97 | `enpf_ar_2025.kk.p00013.c4` (ынтымақты зейнетақы) | «бюджет қаражаты есебінен» ruled out the funded and voluntary options | The stem keeps the Kazakhstan fact (paid from current budget revenue, amount set by past wage and length of service). The distractors are now options a budget does not rule out: «Ерікті» → «Кәсіптік зейнетақы», «Жинақтаушы» → «Әлеуметтік зейнетақы» (non-contributory and not wage-related, like the basic pension). A first draft described pay-as-you-go through current workers' contributions; that does not fit Kazakhstan's budget-paid solidarity pension, so it was dropped. |
| 105 → 99 | `enpf_ar_2025.kk.p00039.c1` (индекстік басқарудағы активтер) | Stem ruled out active management; trust and external management were on another axis | Stem describes replication and tracking error. Distractors are management styles: active, absolute-return, liability-matched. |
| 111 → 105 | `halyk_ar_2023.kk.p00069.c3` (CIR) | Stem named the numerator and denominator | Stem asks for the operating-efficiency ratio where lower is better. Distractors: cost of risk (also lower-is-better), net interest margin, interest expense over operating income. |
| 113 → 107 | `halyk_ar_2023.kk.p00308.c8` (IBNR) | Key paraphrased the stem | Stem describes how the reserve is estimated: in aggregate from development triangles, not claim by claim like RBNS; large in liability lines. «Сақтандыру сыйлықақыларының резерві» → «Ірі залалдарға арналған тұрақтандыру резерві». |
| 149 → 143 | `otbasy_ar_2025.kk.p00250.c8` (үш қорғаныс желісі) | Stem listed three roles; key starts with «Үш» | Stem describes only internal audit's place, so the number has to be known. |

**Dropped (6).** These could not be fixed without changing the key's concept. Top-up slots: banking 3, monetary_macro 2, public_finance_tax 1.

| Old # | Item | Field | Why |
|---|---|---|---|
| 17 | `ardfm_insurance_market_reform_2026.kk.p00033.c1` (реттеу ортасы) | banking | The key «Реттеу ортасы» is not a recognisable name for a regulatory sandbox. The source passage uses it, so another term would not be grounded. |
| 25 | `halyk_ar_2023.kk.p00099.c2` (несие портфелі) | banking | «Несие портфелі» is everyday Kazakh for loans given. No stem makes it depend on the term. |
| 33 | `kase_ar_2025.kk.p00085.c2` (инфляция деңгейі) | monetary_macro | Inflation as a definition is everyday knowledge. Four other inflation items remain. |
| 92 | `nbk_mpr_2026_08.kk.p00007.c1` (нысаналы трансферттер) | public_finance_tax | «Нысаналы» is transparent, and the real confusion (guaranteed vs targeted transfer) is a National Fund rule. It also mirrored another item. |
| 94 | `otbasy_ar_2025.kk.p00023.c1` (бастапқы жарна) | banking | Everyday meaning (TERM_NOT_NEEDED). |
| 102 | `enpf_ar_2025.kk.p00011.c8` (медиандық жалақы) | monetary_macro | A median is school maths, not a finance term. |

**Term consistency (one form across final/).** These are the choices for the native reviewer. Items in source excerpts (`context_kk`) keep the source's wording.

| Concept | Chosen | Replaced | Basis | Items changed (new #) |
|---|---|---|---|---|
| risk appetite | «тәуекел-тәбет» | «тәуекел-аппетит» | Already in 2 of 3 items; avoids the loan word | 46 (key) |
| gap analysis | «ГЭП-талдау» | «GAP-талдау» | Already in 2 of 3 items; Cyrillic | 90 |
| coinsurance | «ортақ сақтандыру» | «бірлескен сақтандыру» | Hand-built reinsurance item; reviewer to confirm | 16 |
| insurance premium | «сыйлықақы» | «жарна» | Most items and the IBNR/UPR reserve names. «Жарна» stays for pension contributions. The «тоғыспалы субсидиялау» excerpt (new #141) keeps the source's «сақтандыру жарнасын». | 18, 49 |
| income | «кіріс» | «табыс» | §2 (income: кіріс preferred). Checked: in this item and its ENPF passage, «табыс» means income, never profit: «таза комиссиялық табыс» is net fee income (21 − 1), and «операциялық табыс» is the fund's total operating income (54,1 млрд, of which net fee income is 19,9). Net profit stays «Таза пайда», untouched. No other item swapped «табыс». | 7 (key and one distractor) |
| residual value | «тарату құны» | «таратылу құны» | §7.4 and Track B | 79 (key) |
| benchmark portfolio | «эталондық портфель» | «эталон портфель» | Adjective form, like «эталондық үлес» | 58 (key) |

Fixed terms that keep «табыс» are not changed: «корпоративтік табыс салығы» (§2), ENPF's «инвестициялық табыс» and «жоғалған табысты алмастыру коэффициенті».

**Key length.** Rank 1 is the longest option. A key tied with a distractor gets the better rank.

- Items touched here (18): before 4 / 8 / 5 / 1, after 6 / 3 / 4 / 5.
- All of final/:
  - before (150): 28 / 45 / 50 / 27, χ² = 11.0, p = 0.012.
  - after (144): 28 / 39 / 47 / 30, χ² = 6.4, p = 0.09.
- The audit counted ties against the key, by letter order. By that rule the counts are 25 / 34 / 56 / 35 before and 20 / 41 / 48 / 35 after (p = 0.008).
- Untouched items were not rewritten for length, so most of the skew toward middle-length keys remains.

**Re-shuffle (seed 20261214).** One seeded re-shuffle of all 144:
- `rng = random.Random(20261214)`. Shuffle the list `"ABCD" * 36` to get the gold letters, one per row in file order.
- Then, for each row in file order, `rng.shuffle` its three distractors (taken in old-letter order). They fill the free letters in A–D order.
- Gold letters are now A 36 / B 36 / C 36 / D 36.
- Option letters named in `change_note` and in `critic_warnings` (`location`, `explanation`, `suggested_fix`) were remapped to the new letters, and so were the per-item tables in this file.
- 6 older notes quote an option's text from before a curator revision (for example «D "old" → "new"»). Their letter now names the same slot, which holds the revised text.

**Code check.** The check for a term missing from the question and options gave false alarms when the mined term was an abbreviation and the item spells it out («ETF», «ККЗ»). `tools/checks.abbreviation_spelled_out` now accepts:
- consecutive words whose initials spell the abbreviation («Күтілетін кредиттік зиян»);
- the words the passage puts before «(ABBR)» («биржалық инвестициялық қорлардың (ETF)»).

There is a test in `tests/test_checks.py`.

**Free checks on all 144.**
- `tools/checks.run_checks` was re-run on every row: 0 errors.
- Warnings, all already there before audit-01: 4 keys more than 30% longer than the average distractor (new #3, 7, 9, 16), 6 stems over 35 words, terms not in §2.
- No mixed loan words. Latin in options only in the six acronym items already noted in the audit.
- `uv run pytest`: all tests pass.

### For the native reviewer (audit-01, read first)

- New terms to confirm: «Құрама коэффициент» (combined ratio), «Жиілік коэффициенті», «Шекті үлес», «Ірі залалдарға арналған тұрақтандыру резерві» (equalisation reserve), «Кәсіптік зейнетақы», «Әлеуметтік зейнетақы», «Абсолюттік кірістілікке бағдарланған активтер», «Міндеттемелерге сәйкестендірілген активтер», «Инфляцияға индекстелген мөлшерлеме».
- New #97 (ынтымақты зейнетақы): the stem now says the pension is paid from the budget, as in Kazakhstan. Check that «Әлеуметтік зейнетақы» and «Базалық зейнетақы» are both clearly wrong once «бұрынғы жалақысы» is in the stem.
- New #3: check that «BBB» with no national-scale suffix reads as an international long-term rating, and the Kazakh for outlook («болжам»).
- New #105 (CIR): check that «операциялық тиімділік» rules out cost of risk for an expert.
- The term choices in the table above, especially «ортақ сақтандыру» and «тәуекел-тәбет».

## external-review-01 (2026-12-14): external GPT-6 review, 144 → 144

Input: final/ at d10e02e and the external GPT-6 review in [docs/archive/audits/gpt_review.md](../../../docs/archive/audits/gpt_review.md). The review's `#` is the current line in items.jsonl, the same `#` used here; every item was matched by concept as well.

The review's sources are unverified, so its drafts were treated as ideas, not text to paste. Each term change was checked against our extracted sources (`extract/out/*/kk.md`, gitignored, rebuilt from `sources.yaml`). Where both variants are attested, the grounding source's form is used, and nothing was normalised across final/ for consistency alone.

The work was done by a coding agent (Claude) by hand, under the §8 Track A critic block, with no paid calls. A native speaker has not reviewed these changes. As in audit-01, `critic_warnings` and `critic_scores` on changed items describe the text before this edit. Each changed item's `change_note` ends with an `external-review-01 (2026-12-14): …` part, which gives the reason and the source.

**Result.**
- 21 items changed. 0 dropped. No key changed meaning and no gold letter moved: A/B/C/D are still 36 each, so no re-shuffle.
- New field `requires_local_knowledge` on all 144 items (true for 8, below).
- Blind pack for re-review: [docs/archive/audits/blind_pack_er01.md](../../../docs/archive/audits/blind_pack_er01.md), with stems and options only.

**Four tests, applied to every changed item.**
- **T** (technical): the finance is right.
- **L** (linguistic): established, natural Kazakh, with terms from §2 or the grounding source.
- **U** (uniqueness): each option was read separately against the new stem; exactly one is defensible.
- **C** (construct): a fluent speaker with no finance cannot get the key from morphology, literal meaning, elimination or cues. This includes §8 ANSWER_LEAK (no key root in the stem; the key is not the longest option) and DISTRACTOR_IMPLAUSIBLE.

No item was made easier to remove an ambiguity. Several drafts in the review were not used because they put the key's root into the stem; each case is listed under each item.

### Changed items

**Technical fixes (applied).**

| # | id | Concept | Before → after | Reason | Source | T / L / U / C |
|---|---|---|---|---|---|---|
| 90 | `otbasy_ar_2025.kk.p00041.c2` | VaR | «…берілген ықтималдық деңгейінде (мысалы, 99%) портфельдің ұшырауы мүмкін ең жоғары шығын мөлшерін есептейді» → «…портфель шығыны берілген ықтималдықпен (мысалы, 99%) асып кетпейтін шекті шаманы есептейді» | VaR is a loss quantile, not the maximum possible loss | Item passage: «…ықтималдық-статистикалық тәсіл (VaR)» | ✓ / ✓ / ✓ (expected loss, stress test and gap analysis are not quantiles) / ✓ («шығын» is shared only with distractor A) |
| 47 | `ardfm_insurance_market_reform_2026.kk.p00003.c1` | loss ratio | «клиенттерге жасаған сақтандыру төлемдерінің сол кезеңдегі сақтандыру сыйлықақыларына» → «болған сақтандыру жағдайлары бойынша шығындарының (төленген сомалар мен шығын резервтерінің өзгерісі) сол кезеңге тиесілі сақтандыру сыйлықақыларына» | Incurred claims over earned premiums; cash paid over premiums received is a payout ratio | Item passage: «залалдылықтың өсуі» | ✓ / ✓ (no corpus form for "earned premium", so it is described, not named) / ✓ (combined adds expenses; frequency counts claims; the expense ratio has no claims) / ✓ («залал», the key's root, is kept out of the stem; «шығын» vs «Шығыстар» lures non-experts) |
| 67 | `halyk_ar_2023.kk.p00365.c2` | RWA | «тиісті коэффициенттерге көбейтіп қайта бағалады … бұл қаражат жиынтығы» → «әрқайсысын … тиісті коэффициентке көбейтіп, нәтижелерін қосты … бұл сома» | Risk weighting is not revaluation | Item passage (the weighting groups) | ✓ / ✓ / ✓ / ✓. GPT's «тәуекел коэффициенттерін қолдана отырып есептеді» was not used: «тәуекел», «отырып» and «есептел-» would repeat the key. |
| 100 | `enpf_ar_2025.kk.p00043.c1` | YTM | «…инвестор алатын, … күтілетін табыс көрсеткіші» → «…ұстаған жағдайда күтілетін, … жылдық пайыздық көрсеткіш» | YTM is a yield, not an income amount | ENPF passage (YTM 11,97% жылдық) | ✓ / ✓ / ✓ (current yield ignores the pull to par) / ✓. GPT's «кірістілік» was not used: it would rule out both «мөлшерлеме» options by wording. Term kept (ENPF's own, GPT: OK). |
| 107 | `halyk_ar_2023.kk.p00308.c8` | IBNR | Stem rewritten. Before: estimated from development triangles, not claim by claim; large in liability lines. After: «Сақтандырушы шығындар даму үшбұрыштары арқылы болған сақтандыру жағдайлары бойынша түпкі шығындар сомасын болжайды да, одан осы күнге дейін төленген соманы және залалды реттеушілер әр іс бойынша жеке бағалаған резервтерді шегереді. Қалған сома қандай резервке жатқызылады?» | Triangles also project RBNS, so D was defensible. IBNR = ultimate − paid − case reserves. | Halyk passage: the IBNR and RBNS development tables | ✓ / ✓ (check «залалды реттеушілер», «әр іс бойынша») / ✓ (D is the subtracted case reserves; UPR is unexpired cover; equalisation is smoothing) / ✓. Never says «not reported», so A cannot be read off D's negation; a non-expert is drawn to D ("not settled"). GPT's draft («әлі келіп түспеген талаптар») was not used: it states the key. |
| 129 | `nbk_mpr_2025_11.kk.p00006.c4` | tax relief | C «Салықтық шегерімдер» → «Салықтық берешекті қайта құрылымдау» | The Tax Code defines «салықтық жеңілдік» as an advantage given as a rate cut, exemption, **deductions** or adjustments, so C was a second key | `tax_code_2026` (definition); debt restructuring: 9 hits, a court procedure for overdue debt | ✓ / ✓ / ✓ / ✓ (to a non-expert, restructuring looks like relief) |
| 136 | `nbk_mpr_2026_08.kk.p00035.c2` | gold-purchase mirroring | «сол көлемде» → «алтынға жұмсалған теңге сомасына балама мөлшерде». Key «…бейтараптандыру операциялары» → «…айналау операциялары». | The volume was ambiguous. The key now uses the grounding source's term. | Evidence quote: «алтын сатып алуды айналау операциялары»; NBK MPR 2025-11: «айналау операциялары аясында … балама сомада шетел валютасын сату». «бейтараптандыру»: 0 hits. | ✓ / ✓ / ✓ / ✓ (better: «бейтараптандыру» echoed the stem's "prevent excess money growth"; «айналау» does not) |
| 138 | `otbasy_ar_2025.kk.p00133.c1` | interest-rate gap analysis | «өзінің сезімтал активтері мен міндеттемелерін» → «сыйақы мөлшерлемесіне сезімтал активтері мен міндеттемелерін»; «сыйақы мөлшерлемелерінің өзгеруі» → «мөлшерлемелердің өзгеруі» | "Sensitive" had nothing to be sensitive to | Item passage | ✓ / ✓ / ✓ / ✓ |
| 115 | `kase_ar_2025.kk.p00106.c1` | retained earnings | «құрылғаннан бергі таза табысының … жинақталған бөлігі» → «құрылғаннан бергі жинақталған таза қаржылық нәтижесінің … қалған бөлігі» | Retained earnings also absorb losses; «қаржылық нәтиже» is profit or loss and excludes OCI | «қаржылық нәтиже» attested in 7 sources | ✓ / ✓ / ✓ (OCI is now clearly outside) / ✓. GPT's «таза пайда» and «бөлінбеген бөлігі» were not used: both repeat the key («Бөлінбеген пайда»), and no distractor has «пайда». |
| 114 | `kase_ar_2025.kk.p00104.c1` | non-deliverable futures | «биржада валюта бағамына негізделген туынды…» → «…негізделген стандартталған туынды…» | Separates it from the OTC non-deliverable forward (C) | «стандартталған»: Halyk, KASE | ✓ / ✓ / ✓ / ✓. Only this was taken from GPT's draft; the rest was stylistic. |
| 116 | `kase_ar_2025.kk.p00128.c8` | counterparty risk | Stem rewritten. Before: «Биржалық саудада мәміленің екінші тарапы төлем қабілетсіздігіне ұшырап…». After: «Биржада корпоративтік облигациялар бойынша мәміле жасалды. Есеп айырысу күні сатып алушы брокер төлем қабілетсіздігіне ұшырап, облигациялар үшін келісілген соманы төлей алмады. Сатушы үшін іске асқан бұл тәуекел қалай аталады?» | The defaulting party is the trading participant, not the issuer (D) | KASE passage: clearing members' «Қарсы әріптестің тәуекелдері», banks and brokers | ✓ / ✓ / ✓ / ✓ (better: the old «мәміленің екінші тарапы» paraphrased «қарсы әріптес» word for word). The issuer is not said to be solvent, which would rule out D by wording. |
| 117 | `kase_results_q2_2026.kk.p00007.c4` | primary dealers | Stem rewritten. Before: one 50 bn issue with a placement and quoting agreement. After: «Қаржы министрлігі бірнеше банкке мемлекеттік бағалы қағаздар нарығында ресми мәртебе берді. Олар әр аукционда облигацияларды тұрақты сатып алуға және кейін биржада сол облигациялар бойынша үнемі сатып алу-сату бағаларын ұсынуға міндеттенді. Бұл ұйымдар қалай аталады?» | Underwriting and market making overlap; the standing status from the issuer decides it | KASE Q2 2026 passage (primary dealers: steady demand plus two-way quotes) | ✓ / ✓ / ✓ (market makers have no issuer status or auction duty; underwriters work issue by issue) / ✓. GPT's «бастапқы нарықта» was not used: it repeats «Бастапқы». |
| 125 | `kaztransoil_ar_2023.kk.p00561.c4` | CFC | «Ол елдегі салықтың тиімді мөлшерлемесі 8%-ды құрайтындықтан, бұл бейрезиденттің пайдасы … қосылады» → «салық жүктемесі төмен елде … Салық кодексіндегі шарттар орындалғандықтан, бұл бейрезидент дивиденд төлемесе де, оның пайдасының тиісті үлесі … қосылады» | No reliance on thresholds. The figures alone do not trigger inclusion; only the proportional share is included. | KTO passage (БШК rules); `tax_code_2026` (539 hits) | ✓ / ✓ / ✓ (30% kept, so «еншілес» stays wrong; associate is the accounting label, not the tax one) / ✓. GPT's «бақылау жасайды» was not used: it repeats «Бақыланатын». |
| 94 | `ardfm_insurance_market_reform_2026.kk.p00002.c4` | mandatory social insurance | «жұмыс берушілердің арнайы қорға аударатын міндетті төлемдері» → «арнайы қорға төленетін әлеуметтік аударымдар» | The established term; contributors are not only employers | «әлеуметтік аударым»: `tax_code_2026` (7) | ✓ / ✓ / ✓ (better: "employers' mandatory payments to a fund" also fit occupational pension contributions, C) / ✓. GPT's added «әлеуметтік тәуекелдер» was not used: a second «әлеуметтік» pulls towards A and B. |
| 98 | `enpf_ar_2025.kk.p00016.c4` | subsistence minimum | «Адамның … қажеттіліктерін өтеуге жететін ең аз табысты ақшамен бағалайтын көрсеткіш» → «Бір адамның ең қажетті азық-түлікке, тауарлар мен қызметтерге жұмсайтын шығындарын өтеуге қажетті ең төменгі ақшалай табыс шамасы» | Awkward wording | ENPF passage | ✓ / ✓ / ✓ (minimum wage is a legal pay floor, not a basket cost) / ✓ («Ең төменгі» is shared with B) |
| 86 | `nbk_mpr_2025_11.kk.p00007.c3` | quasi-fiscal (квазибюджеттік) sector | Stem rewritten. Before: state-controlled holdings as a group. After: «Ұлттық холдингтер мен даму институттары Үкіметтің тапсырмасы бойынша жеңілдікті несиелер беріп, ірі жобаларды қаржыландырады, бірақ бұл шығыстар мемлекеттік бюджетте көрсетілмейді. Фискалдық саясатты талдауда мұндай қызметті атқаратын ұйымдар қандай секторға жатқызылады?» | State ownership alone is not quasi-fiscal. The stem now describes quasi-fiscal activity. «Квазимемлекеттік сектор» deliberately not used. | NBK passage: «квазибюджеттік сектор тарапынан қосымша ынталандыру» | ✓ / ✓ / ✓ (extra-budgetary funds and general government do not include public corporations) / ✓ («бюджетте көрсетілмейді» lures non-experts to A) |
| 135 | `nbk_mpr_2026_08.kk.p00031.c5` | debt service | «…қызмет көрсету» термині нені білдіреді?» → «…қызмет көрсету» Қазақстанның бюджет шығыстарының жіктелуінде нені білдіреді?» | In general usage debt service includes principal (C); in the budget classification it does not | NBK passage; review B.1 (Budget Code, unverified here) | ✓ / ✓ / ✓ / ✓. Options unchanged; GPT's longer D adds nothing that decides the item. **Local.** |
| 95 | `ardfm_insurance_market_reform_2026.kk.p00032.c9` | ORSA (ТЖБ) | «олардың қаржылық тұрақтылыққа әсерін» → «олардың капитал жеткіліктілігі мен төлем қабілеттілігіне әсерін» | Ties ORSA to own capital and solvency, so B (risk-management system) is less defensible | Same passage: Solvency II, «төлем қабілеттілігі капиталына қойылатын талаптар» | ✓ / ✓ / ✓ / ✓ («жеткілікті» is shared with A, a lure). Term kept (below). |
| 142 | `otbasy_ar_2025.kk.p00046.c1` | Otbasy interim housing loan | Stem and options rewritten. Before: generic bridge financing until long-term funding is approved; A/B/C subordinated, revolving and tranche loans; key «Аралық қарыз». After: «Тұрғын үй құрылыс жинақтары жүйесінде салымшы ең төменгі қажетті соманы бір мезетте салды, бірақ ең аз жинақтау мерзімі әлі өтпеген. Банк оған қазір пәтер сатып алу үшін шарттық сома шегінде қаражат береді. Мұндай қаржыландыру қалай аталады?»; A «Тұрғын үй қарызы», B «Алдын ала тұрғын үй қарызы», C «Тұрғын үй төлемі», D «Аралық тұрғын үй қарызы» | Matches Otbasy's product. The old stem's «уақытша … бекітілгенше» and generic distractors let «аралық» give the key away. | Otbasy AR 2025 p00042 (same document): interim loan = minimum sum (≥50% of the contract sum) saved early or in one lump, before the 3-year term; preliminary = still saving up to 50%; housing loan = all conditions met. The item's passage p00046 names all three. | ✓ / ✓ / ✓ (A needs the term; B needs the minimum not yet saved; C is a state payment, not bank funding) / ✓ («аралық» and «алдын ала» both read as "before the main loan"). **Local.** |

**Terminology (verify first; changed only where the grounding source supports it).**

| # | id | Before → after | Source |
|---|---|---|---|
| 46 | `otbasy_ar_2025.kk.p00262.c1` | Key D «Тәуекел-тәбет» → «Тәуекел-аппетит» | Otbasy (grounding): «тәуекел-аппетит» 43, «тәуекел-тәбет» 4. The evidence quote itself says «Тәуекел-аппетит». This reverses audit-01's choice for this item. |
| 143 | `otbasy_ar_2025.kk.p00250.c8` | B «Тәуекел-тәбет шеңбері» → «Тәуекел-аппетит шеңбері» | Otbasy: «тәуекел-аппетит шеңбері» 1, «…стратегиясы» 10. «Шеңбер» kept: a framework is a closer distractor for "model" than a strategy. |

Four tests for both: ✓ / ✓ / ✓ / ✓. Neither form shares a root with the stem.

### Checked, not changed

| Item / term | GPT said | Decision and reason |
|---|---|---|
| #119 risk appetite (distractor A) | Standardise to «тәуекел-аппетит» | Kept «Тәуекел-тәбет». The grounding source (KazTransOil) has neither form; «тәуекел-тәбет» is attested (Halyk 32, KMG 2). No global normalisation. |
| #47 A combined ratio | «Аралас коэффициент» | Kept «Құрама коэффициент». Neither form is in our sources (GPT cites prg.kz, unverified). Flagged for native review. |
| #107 C equalisation reserve | «Тұрақтандыру резерві» | Kept «Ірі залалдарға арналған тұрақтандыру резерві». No form is in our sources. It stays clearly wrong for the new stem either way. Flagged. |
| #95 ORSA term | «Тәуекелдер мен төлем қабілеттілігін өзіндік бағалау» | Kept «Тәуекелдерді жеке бағалау». The grounding passage's own term: «тәуекелдерді жеке бағалауды (ТЖБ)». The stem fix above covers the technical point. |
| #116 term | «Контрагенттің кредиттік тәуекелі» | Kept «Қарсы әріптестің тәуекелдері». Both are attested (Halyk: «контрагенттің кредиттік» 2), and the grounding KASE passage uses this form. |
| #132 primary income | «Бастапқы кірістер балансы / шоты» | Kept «Кірістер балансы». «Бастапқы кірістер» has 0 hits in our sources; NBK (grounding) writes «кірістер балансы» 4 times. The stem lists only primary-income flows and the secondary-income account (A) is a distractor, so the key is unique. Flagged. |
| #142 term | Keep «аралық қарыз» | Kept the root: the key is now the passage's «аралық тұрғын үй қарызы». |
| «Жарна» rule | No pension-only rule | No item misuses it. Premiums are «сыйлықақы»; #141's excerpt keeps the source's «сақтандыру жарнасын». No change. |
| Drafts for #107, #117, #125, #67, #100, #115 | Reworded stems | Not pasted. Each puts a key root into the stem or rules out distractors by wording (see each row above). The technical point was applied in our own wording. |
| Items marked OK, purely stylistic points, #146, coupon subsidy | — | Left as is. #146 and the coupon-subsidy item do not exist. |
| Recommended terminology table | Adopt across final/ | Not adopted as a global standard. Used item by item, only where the grounding source agrees. |

**Dropped: none.** By field: accounting_ifrs 0, capital_markets 0, corporate_finance_risk 0, insurance 0, public_finance_tax 0, pensions_social 0, banking 0, monetary_macro 0. Every flagged item could be fixed without changing its concept, its grounding or (judged by hand) its difficulty.

### `requires_local_knowledge`

The flag is `true` when picking the key, or ruling out a distractor, needs Kazakhstan-specific law, regulation, institutions or products, beyond general finance and the stem. Count: **8 of 144** (`false` for 136):
- #14 Еурохаттама
- #91 бюджеттік кредит (Budget Code principles; vs state borrowing)
- #97 ынтымақты зейнетақы
- #118 көлденең мониторинг (vs KZ tax-control forms)
- #135 debt service in the budget classification
- #136 gold-purchase mirroring
- #137 мемлекеттік сыйлықақы on housing savings
- #142 Otbasy interim housing loan

Not flagged, because general knowledge picks the key even where the item has Kazakh context: #22 «сыйақы мөлшерлемесі», #55 TONIA, #96 ЖТС, #98 subsistence minimum (АЕК is only a distractor), #117 primary dealers, #125 CFC, #126 өсімпұл, #134 budget rules.

**Grounding note (#142).** The new stem relies on product rules from passage p00042 of the same annual report, not on the item's own passage p00046 (which only names the three products). The id still follows p00046, like every other id. Under §8 a reader could raise OUTSIDE_KNOWLEDGE; it is meant to be local and is flagged as such.

### Free checks

- `tools/checks.run_checks` on all 144 (each row as an MCQDraft against its passage, with the passage hash and the `context_kk` match checked too): **0 errors**.
- Warnings on changed items: terms not in §2 (as before), and stems over 35 words in #95, #125 and #142.
- Gold letters: A 36, B 36, C 36, D 36. No re-shuffle (rule: only if a letter is off by more than ±4).
- Key-length rank (1 = longest, ties to the key):
  - changed items (21): 5 / 5 / 4 / 7 before, 4 / 6 / 6 / 5 after;
  - all 144: 27 / 40 / 49 / 28.
- Status: 89 revised (7 as_is → revised here), 54 as_is, 1 hand_built.
- `uv run pytest`: 453 passed.

### For the native reviewer (external-review-01, read first)

- Do the blind pack first, before reading any notes.
- New wording to check:
  - #107 «залалды реттеушілер әр іс бойынша жеке бағалаған резервтер» and «түпкі шығындар сомасы»;
  - #47 «сол кезеңге тиесілі сақтандыру сыйлықақылары» (earned premium, described rather than named);
  - #115 «таза қаржылық нәтиже»;
  - #142 «бір мезетте салды», «ең аз жинақтау мерзімі»;
  - #116 «іске асқан тәуекел».
- Terms still open: «Құрама» vs «Аралас коэффициент» (#47), the equalisation reserve's name (#107 C), «Кірістер балансы» vs «Бастапқы кірістер балансы» (#132), and «тәуекел-аппетит» (#46, #143) next to «тәуекел-тәбет» (#119).
- #136: confirm that «айналау операциялары» is the form an NBK reader expects.
- #142: confirm the distinction between interim and preliminary loans matches Otbasy's current terms.

## topup-02 (2026-12-14): 144 → 150

Fills the six audit-01 drops by field: banking 3, monetary_macro 2, public_finance_tax 1. Reviewed by hand by a coding agent (Claude) against the §8 Track A critic block, §2, and the traps listed in audit-01 and external-review-01. A native speaker has not reviewed these items yet. No new sources. Tax Code, KMG, KEGOC and KDIF passages were not used.

**Candidates.** 10 concepts from passages already mined in earlier runs (batch-01 and pilot-01 `mined_candidates.jsonl`), none in final/ or near a final/ key, none a dropped concept. Two are batch-01 give-ups that CURATION had marked salvageable (жинақтау нормасы, базалық салықтық шегерім). Each concept got a `writer_hint` naming its own traps, the distractors to use and avoid, and the general trap list; see `runs/topup-02/concept_queue.jsonl`.

**Spend.** Run counter $0.6686 (cap $1.00, `--max-spend 1.00`). No paid calls in review.

**Pipeline result.** 8 accepted, 2 gave up. In review: 6 kept (5 revised, 1 as is), 2 rejected.

### Kept

T/L/U/C = technical, linguistic, uniqueness, construct; ✓ = passes after the edit shown.

| # | Item | Concept | Field | Source | Origin | Status | Edit and reason | T/L/U/C |
|---|---|---|---|---|---|---|---|---|
| 145 | `otbasy_ar_2025.kk.p00252.c1` | ICAAP (капитал жеткіліктілігін бағалаудың ішкі процесі) | banking | otbasy_ar_2025 (+ halyk_ar_2023.kk.p00337) | pipeline | revised | Stem rewritten. The pipeline stem paraphrased the key («өзіне қанша меншікті қаражат қажет екенін ... дербес анықтайды»), so a word-matcher could pick it. It now gives what only ICAAP covers: concentration risk and banking-book interest rate risk that the regulatory minimum does not cover, stress scenarios, and the Pillar 2 supervisory review. It has no capital, adequacy, assessment, internal or process word. D «Кредиттік тәуекелді бағалаудың стандартталған тәсілі», which the stem's «барлық елеулі тәуекелдер» ruled out, → «Қаржылық тұрақтылықты қалпына келтіру жоспары». ILAAP and the contingency funding plan (both from the same passage) are kept. | ✓/✓/✓/✓ |
| 146 | `halyk_ar_2023.kk.p00294.c1` | minimum reserve requirements | banking | halyk_ar_2023 | pipeline | revised | «Ақша-несие саясатында» → «Ақша-кредит саясатында» (form in final/ and the NBK and Halyk sources). Distractors are other bank requirements (open FX position limit, countercyclical buffer, LCR). LCR is wrong because it is a prudential ratio of liquid assets to outflows, not a set share of deposits held at the central bank. The stem's «өтімділік» shares a root with distractor D, which pulls away from the key, not toward it. | ✓/✓/✓/✓ |
| 147 | `otbasy_ar_2025.kk.p00135.c2` | provisions-to-loans ratio | banking | otbasy_ar_2025 | pipeline | revised | «ықтимал шығындарды жабуға арналған қор» (not a banking term) → «күтілетін кредиттік шығындарға құрылған резервтер»; the year's charge reworded to match. The four ratios give 0,09%, 50%, 0,27% and 0,54% from the stem's figures, so matching 0,27% needs the definitions. «резерв» does not single out the key, because B also names provisions. | ✓/✓/✓/✓ |
| 148 | `nbk_mpr_2026_08.kk.p00023.c3` | leading indicator | monetary_macro | nbk_mpr_2026_08 | pipeline | revised | B «Базалық индикатор» (not part of the indicator classification) → «Контрциклдік индикатор» (a real class; stock indices, the yield spread and PMI are procyclical). The stem lists textbook leading indicators and says nothing about timing, so the literal meaning of «озыңқы» does not help. | ✓/✓/✓/✓ |
| 149 | `nbk_mpr_2026_08.kk.p00034.c2` | household saving rate | monetary_macro | nbk_mpr_2026_08 | pipeline | revised | The stem defined the ratio in words, which paraphrased the key and ruled out all three distractors by its own words (three critic warnings). It is now a two-year scenario: saving rate 4,68/40 = 11,7% (the passage's figure), average propensity to consume 88,3%, marginal propensity to save 29%, marginal propensity to consume 71%. All four can be computed from the stem, so only the definitions separate them. C «Ішкі жинақтың ЖІӨ-ге қатынасы», which needed GDP the stem does not give, → «Тұтынуға шекті бейімділік». | ✓/✓/✓/✓ |
| 150 | `enpf_ar_2025.kk.p00056.c1` | basic tax deduction | public_finance_tax | enpf_ar_2025 | pipeline | as_is | Text unchanged; options C and D swapped to place the key. The stem (a fixed sum in MCI multiples taken off monthly pay) has no word that fits only the key. The investment, social and property deductions are each tied to a specific expense or investment. | ✓/✓/✓/✓ (L: see native-reviewer notes) |

On #145 and #149 the stored `critic_warnings` and `critic_scores` describe the pipeline text before these edits. They were not re-run, because that needs paid calls. requires_local_knowledge is false for all six: a generalist banker, economist or tax practitioner knows each concept, and the MCI in #150 is only the unit of the amount.

### Rejected

| Concept | Item id | Field | Pipeline | Why not kept |
|---|---|---|---|---|
| second-round effects (қайталама әсерлер) | `nbk_mpr_2026_08.kk.p00016.c1` | monetary_macro | accepted | Literal elimination: «Тікелей әсер» and «Бастапқы баға шокы» name the first impact, and the stem describes a later chain, so «қайталама» (secondary) can be picked from its plain meaning. The key is also the only plural option. Better distractors (wage-price spiral, cost-push inflation) would be a second defensible answer. |
| non-oil deficit (мұнай емес тапшылық) | `nbk_mpr_2025_11.kk.p00022.c1` | public_finance_tax | accepted (3rd attempt) | The only clue is that National Fund transfers are oil money, which is Kazakhstan-specific. «оған қатысты экспорттық баждар» is unclear. The public-finance slot went to #150, which needs no local knowledge. |
| loan modification (модификация) | `halyk_ar_2023.kk.p00300.c2` | banking | gave up | Attempt 1: two implausible distractors. Attempt 2: evidence quote not verbatim. Attempt 3: TERM_NOT_NEEDED. Also borderline accounting_ifrs rather than banking. |
| money multiplier (M3/M0) | `nbk_mpr_2025_11.kk.p00032.c1` | monetary_macro | gave up | All three attempts failed validation: the mined term «M3/M0» appeared in neither the stem nor the options. |

Also not queued: Stage 3 ratio (near repeat of problem loans, #59), capital adequacy ratio (near Tier 1 and RWA, #66 and #67), liquidity absorption (near sterilisation, #136), LTV «К/К» (the slash-form key can be matched by dividing the stem's two amounts), and SICR (accounting rather than banking).

### Letters, length, checks

- Gold letters: new keys placed A, B, C, D, A, D (distractor order in each item chosen by hand; no existing item re-shuffled). Totals: A 38, B 37, C 37, D 38.
- Key length rank (1 = longest, ties to the key) for the six new items: 0 / 1 / 2 / 3, so no key is the longest. All 150: 27 / 41 / 51 / 31 (χ² = 9.3, p ≈ 0.03; 144 before: 27 / 40 / 49 / 28, χ² = 9.2, p ≈ 0.03). The middle-length skew comes from older items and is unchanged.
- `tools/checks.run_checks` on all 150 rows: 0 errors. New warnings: stems over 35 words (#145, #147, #149), terms not in §2.
- `uv run pytest`: 453 passed. `topup-02` added to `mining.exclude_runs`.

### For the native reviewer (topup-02, read first)

- #145: «Базель II-нің екінші компоненті» for Pillar 2, and «Қаржылық тұрақтылықты қалпына келтіру жоспары» (recovery plan; not attested in our extracts). Check that «банктік портфельдегі пайыздық тәуекел» reads as interest rate risk in the banking book.
- #146: is «Ең төменгі резервтік талаптар» (Halyk's form) the usual name, or «міндетті резервтік талаптар»? Check «Өтімділікті өтеу коэффициенті» for LCR.
- #148: «Қатар жүретін индикатор» and «Кешігетін индикатор» as the Kazakh classification terms, and «Контрциклдік индикатор».
- #149: the propensity terms «Тұтынуға орташа бейімділік», «Жинақтауға шекті бейімділік», «Тұтынуға шекті бейімділік».
- #150: whether «Инвестициялық», «Әлеуметтік», «Мүліктік салықтық шегерім» are natural as deduction names in Kazakh (they exist in other tax systems; plausible as distractors but not Kazakhstan's own list).

## final-fix-01 (2026-12-14): last fix round, 150 → 145

Input: final/ at 4660f10 and two blind reviews of the 27 items changed in external-review-01 and topup-02. Both reviews matched every key. They also found items a fluent speaker with no finance knowledge could still answer. The reviews:
- [docs/archive/audits/blind_review_er01.md](../../../docs/archive/audits/blind_review_er01.md), by Opus.
- The GPT-6 blind review (`gpt_blind_review_er01.md`). It was not in the repo or on the remote when this round ran, so its findings were taken from the task list built from it. GPT marks every Kazakhstan-specific item MAJOR; by design those are allowed when `requires_local_knowledge` is true, and none was dropped for that alone.

A coding agent (Claude) did the work by hand, under the §8 Track A critic block and §2, with no paid calls. A native speaker has not reviewed these changes. As in audit-01, the stored `critic_warnings` and `critic_scores` on changed items describe the text before this edit. Each changed item's `change_note` ends with a `final-fix-01 (2026-12-14): …` part.

**Four tests**, applied to every touched item:
- **T** (technical): the finance is right.
- **L** (language): natural, established Kazakh. Where the source has a form, the source's form is used.
- **U** (unique): exactly one defensible answer.
- **C** (construct): a fluent speaker with no finance cannot get the key from word roots, literal meaning, a paraphrase in the stem, matching a given result by arithmetic, length or elimination.

An item that could not pass all four was dropped. No item was made easier to remove an ambiguity.

**Numbering.** `#` is the line in items.jsonl. Old numbers are those of the reviews (150 items); new numbers are after this round (145). For an old item n, new = n − (drops below n).

### Changed items

| Old → new | id | Before → after | Reason | T / L / U / C |
|---|---|---|---|---|
| 100 → 97 | `enpf_ar_2025.kk.p00043.c1` (YTM) | Stem «…мерзімі аяқталғанға дейін қолда ұстаған жағдайда күтілетін…» → the rate that equates the PV of future coupons and face value with today's market price, averaged by portfolio share. Key «Өтелуі тиіс орташа алынған кірістілік» → «Өтеуге дейінгі орташа сараланған кірістілік». All options «Орташа сараланған …». A «…дисконттық мөлшерлеме» → D «…жиынтық кірістілік» (letters: A coupon rate, C current yield, D total return). | Only the key mentioned redemption, matching the stem's "until maturity". Requested term: «өтеуге дейінгі кірістілік» is attested in KASE Q2 2026 (chart label «өтеуге дейінгі кірістілік, жылдық %»), «орташа сараланған» in KASE and Halyk. The discount-rate distractor could be read as the rate the new stem describes. | ✓ / ✓ (flag: «ағымдағы кірістілік» 0 hits, kept from before) / ✓ (coupon rate ignores price; current yield ignores the pull to par; total return is realised, not the rate solving price = PV) / ✓ (no «өте-» root in the stem; «бүгінгі нарықтық бағасы» lures to «ағымдағы», «купондар» to A). Key is the longest option, 42 vs 37 characters (under the 20% rule). |
| 107 → 104 | `halyk_ar_2023.kk.p00308.c8` (IBNR) | «шығындар даму үшбұрыштары» → «шығындардың даму үшбұрыштары» | Genitive, as in Halyk's «шығындардың даму динамикасы» | ✓ / ✓ / ✓ / ✓ |
| 115 → 112 | `kase_ar_2025.kk.p00106.c1` (retained earnings) | Stem «…таза қаржылық нәтижесінің акционерлерге дивиденд ретінде таратылмай, меншікті капиталда қалған бөлігі…» → «Есепті жылы компанияның таза қаржылық нәтижесі 12 млрд теңге болды, ал шетелдегі еншілес ұйымының қаржылық есептілігін теңгеге аударудан 3 млрд теңге оң бағамдық айырма туындады. Жыл соңында осы 12 млрд теңге меншікті капиталдың қай бабына жатқызылады?» Options unchanged. | "Not distributed as dividends" paraphrased «бөлінбеген». Now the reader must know that profit for the year closes to retained earnings and translation differences go to OCI. | ✓ / ✓ (check «қай бабына жатқызылады») / ✓ (OCI takes the 3 bn, not the 12 bn; share premium and charter capital come from share issues) / ✓ (three options say «кіріс»/«пайда»/«капитал»; the stem's FX difference pulls to B) |
| 116 → 113 | `kase_ar_2025.kk.p00128.c8` (counterparty risk) | All options «…тәуекелдері» → «…тәуекелі» | The stem describes one realised risk. Evidence quote keeps the source's plural. | ✓ / ✓ / ✓ / ✓ |
| 138 → 134 | `otbasy_ar_2025.kk.p00133.c1` (interest-rate gap) | Stem «…зерттеп, … шығын қаупінің қандай уақыт аралығында қалыптасатынын анықтауды көздейді…» → «…мөлшерлемесі қайта белгіленетін мерзімдеріне қарай уақыт аралықтарына топтастырып, әр аралықтағы активтер мен міндеттемелер сомаларын салыстырады…» | The stem now describes the method (repricing buckets, compared per bucket), which separates it from duration analysis. It does not say «айырма» (gap). | ✓ / ✓ (check «мөлшерлемесі қайта белгіленетін мерзім» for the repricing date) / ✓ / ✓ (ГЭП is opaque; duration, stress test and NIM are all rate-risk tools) |
| 148 → 142 | `nbk_mpr_2026_08.kk.p00023.c3` (leading indicator) | key_terms_kk «Базалық индикатор» → «Контрциклдік индикатор» | Matched the options | n/a (metadata) |
| 150 → 143 | `enpf_ar_2025.kk.p00056.c1` (basic tax deduction) | requires_local_knowledge false → true; status as_is → revised | The fixed MCI amount and the deduction list are Kazakhstan's Tax Code | n/a (tag) |

**Checked, not changed.**

| Old → new | Item | Requested | Decision |
|---|---|---|---|
| 95 → 93 | ORSA | Key → full form covering risk and solvency, e.g. «Тәуекелдер мен төлем қабілеттілігін өзіндік бағалау», if our sources support it | **Kept «Тәуекелдерді жеке бағалау» and flagged it.** Our sources do not attest the full form: «өзіндік бағалау» has 0 hits. The grounding ARDFM passage defines «тәуекелдерді жеке бағалауды (ТЖБ)», the only attested form. The full form would also repeat the stem's «төлем қабілеттілігі» (ANSWER_LEAK), and at 51 characters it would be the longest option by far (the code's error threshold). Solvency is already covered by the stem («капитал жеткіліктілігі мен төлем қабілеттілігіне әсерін»). |
| 135 → 131, 136 → 132, 142 → 138 | debt service, gold-purchase mirroring, interim loan | Confirm requires_local_knowledge = true | Confirmed, all true. |

### Dropped (7)

D = 7: five in step 1 and two in step 2. That is more than 5, so two items were added (below) to reach 145.

| Old # | id | Concept | Field | Why it fails |
|---|---|---|---|---|
| 67 | `halyk_ar_2023.kk.p00365.c2` | RWA («Тәуекелді ескере отырып есептелген активтер») | banking | C. The key's name says what it is ("assets computed taking risk into account"). Any faithful stem (asset weights for a capital-adequacy ratio) signals risk. Distractors were either ruled out by the stem's words (capital is the numerator, book value is unweighted, provisions are not assets) or, for other asset aggregates, were off the "weighted by risk" dimension. Same-dimension terms are not attested (HQLA, earning assets: 0 hits). |
| 94 | `ardfm_insurance_market_reform_2026.kk.p00002.c4` | mandatory social insurance | pensions_social | C. "Social" + "insurance" for a contribution-funded fund that replaces lost income is its literal meaning. A harder stem would have to rely on Kazakh payment rules, a different concept. |
| 98 | `enpf_ar_2025.kk.p00016.c4` | subsistence minimum | pensions_social | C. «Күнкөріс» is everyday Kazakh and the concept is public knowledge. Two distractors (MCI, CPI) were not minimum incomes. A same-family replacement (poverty line) is defined from the subsistence minimum in Kazakhstan, so it would be a second key. |
| 129 | `nbk_mpr_2025_11.kk.p00006.c4` | tax relief | public_finance_tax | C. «Жеңілдік» has the same meaning in everyday Kazakh, and "reduce or exempt" in the stem points to it. A narrower term would change the concept. |
| 146 | `halyk_ar_2023.kk.p00294.c1` | minimum reserve requirements | banking | C. A "share of deposits that must be kept at the central bank" is the everyday meaning of «резерв», whatever the stem's wording. Both reviewers called it easy. |
| 147 | `otbasy_ar_2025.kk.p00135.c2` | provisions-to-loans ratio | banking | C, arithmetic. With 0,27% in the stem, a reader computes and matches. Without the value, the stem must describe "the share of the loan book covered by provisions", which is the key's literal name («Провизиялардың кредиттік портфельдегі үлесі»). It is a compositional label, not a term of art. |
| 149 | `nbk_mpr_2026_08.kk.p00034.c2` | household saving rate | monetary_macro | C, arithmetic. With 11,7% in the stem, (40 − 35,32)/40 is the obvious calculation and «жинақтау» is the obvious word. Without the value, "the share of income not consumed" rules out both consumption options by wording, leaving average vs marginal saving. |

By field: banking 3, pensions_social 2, public_finance_tax 1, monetary_macro 1.

### Added (2, hand-built)

Same four tests. Both were built by hand from a verbatim sentence of a passage already mined in earlier runs. No LLM call was made, and the critics have not seen them. The fields with the fewest items after the drops were tried first:
- **pensions_social (15):** every candidate failed. The sufficiency threshold, lump-sum payments, projected benefit, risk capacity, strategic allocation and DB/DC plans all have names that state their literal meaning. Conditional pension accounts could not be checked technically. A custodian item would repeat #19's option set.
- **banking (16):** transition risk is already #92 and output gap #85. The custodian item had the same problem as above.

| New # | id | Concept | Field | Key | Distractors | T / L / U / C | Local |
|---|---|---|---|---|---|---|---|
| 144 | `otbasy_ar_2025.kk.p00042.c1` | ЖТСМ, the annual effective rate a bank must disclose (all borrower payments) | banking | B «Жылдық тиімді сыйақы мөлшерлемесі» | A «Жылдық тиімді пайыздық мөлшерлеме» (textbook EAR, compounding only), C «Тиімді пайыздық мөлшерлеме» (IFRS EIR), D «Нақты сыйақы мөлшерлемесі» (real rate) | ✓ / ✓ / ✓ / ✓ | true |
| 145 | `kase_results_q2_2026.kk.p00007.c1` | (Macaulay) duration | capital_markets | A «Дюрация» | B «Өтеуге дейінгі мерзім», C «Орташа өлшенген өтеу мерзімі» (WAL), D «Купондық кезең» | ✓ / ✓ / ✓ / ✓ | false |

Notes on the two items:
- **#144 (ЖТСМ).** Style guide §5.1 names this exact difference as one a Track A item can test (§2 lists all three rate names).
  - Stem: an 18% nominal rate, plus a one-time fee and a monthly account fee; the rate the regulator requires in the loan contract.
  - Evidence: «…сыйақы мөлшерлемесі - жылдық 3,5%-дан 5%-ға дейін (ЖТСМ 3,6%-дан 6,9%-ға дейін)».
  - C: an expert separates the three «тиімді» rates only by what each includes and who uses it. «Нақты» lures a reader who takes it to mean "actual". No result is given, so nothing can be matched by arithmetic.
  - Related items: #22 has ЖТСМ as a distractor (its key is the contract rate), so the pair is related but tests different concepts. ЖТСМ was also topup-01's dropped `otbasy_ar_2025.kk.p00212.c8`. That drop was for a writer error (wrong key), and batch-02 marked the concept salvageable with these distractors.
- **#145 (duration).**
  - Stem: each payment's time is weighted by its PV share of the price; the result is in years and underlies price sensitivity.
  - Evidence: «KASE_KZ3_DUR – индекстің дюрациясы, жыл;».
  - C: «Дюрация» is opaque and the shortest option. The stem's «мерзім» and «көбейтіліп … қосылды» (a weighted average) pull toward B and C.
  - U: WAL weights principal only; time to maturity is the final date; the coupon period is the gap between coupons.

### Letters, length, checks

- Gold letters: A 37, B 36, C 36, D 36 (the drops took out A 2, B 2, C 1, D 2; the new keys were placed at B and A). No edited item moved its key, and no item was re-shuffled.
- Key length rank (1 = longest, ties to the key), all items: 150 before: 27 / 41 / 51 / 31 (χ² = 9.3, p ≈ 0.03); 145 after: **27 / 40 / 48 / 30** (χ² = 7.6, p ≈ 0.05). Touched items: #97 1, #104 1 (options unchanged), #112 2, #113 4, #134 4, #144 1 (tied with A), #145 4.
- `tools/checks.run_checks` on all 145 rows (each row as an MCQDraft against its passage, passage hash and `context_kk` span checked): **0 errors**. Warnings: 13 stems over 35 words (new: #144, #145, #112), 4 keys over 30% longer than the distractors on average (older items, unchanged), terms not in §2.
- `uv run pytest`: 469 passed.

### Coverage after final-fix-01 (145 items)

Target: every field ≥ 10%, no source above 19%. Both are met.

| Field | Before (150) | Dropped | Added | After (145) | Share |
|---|---|---|---|---|---|
| accounting_ifrs | 21 | 0 | 0 | 21 | 14.5% |
| capital_markets | 20 | 0 | +1 | 21 | 14.5% |
| corporate_finance_risk | 19 | 0 | 0 | 19 | 13.1% |
| insurance | 18 | 0 | 0 | 18 | 12.4% |
| banking | 19 | −3 | +1 | 17 | 11.7% |
| public_finance_tax | 18 | −1 | 0 | 17 | 11.7% |
| monetary_macro | 18 | −1 | 0 | 17 | 11.7% |
| pensions_social | 17 | −2 | 0 | 15 | 10.3% |
| **All** | **150** | **−7** | **+2** | **145** | |

| Source | Items | Share |
|---|---|---|
| kaztransoil_ar_2023 | 27 | 18.6% |
| halyk_ar_2023 | 22 | 15.2% |
| kase_ar_2025 | 18 | 12.4% |
| enpf_ar_2025 | 18 | 12.4% |
| ardfm_insurance_market_reform_2026 | 17 | 11.7% |
| otbasy_ar_2025 | 16 | 11.0% |
| nbk_mpr_2025_11 | 13 | 9.0% |
| nbk_mpr_2026_08 | 10 | 6.9% |
| kase_results_q2_2026 | 3 | 2.1% |
| ardfm_insurance_guarantee_explainer_2022 | 1 | 0.7% |

`requires_local_knowledge`: **10 of 145**: #14 Еурохаттама, #90 бюджеттік кредит, #95 ынтымақты зейнетақы, #115 көлденең мониторинг, #131 debt service, #132 gold-purchase mirroring, #133 мемлекеттік сыйлықақы, #138 interim housing loan, #143 basic tax deduction (new flag), #144 ЖТСМ (new item).

Subtypes: near_synonyms 74, pick_instrument 43, interpret_in_context 28. Status: 88 revised, 54 as_is, 3 hand_built. **Final count: 145.**

## Coverage after topup-02 (150 items; superseded by final-fix-01 above)

Target: every field 10–25% of final/, no source above 19%. Both are met.

| Field | Pilots | batch-01 | batch-02 | topup-01 | audit-01 | topup-02 | Total | Share |
|---|---|---|---|---|---|---|---|---|
| accounting_ifrs (accounting & reporting, IFRS) | 11 | 4 | 6 | 0 | 0 | 0 | 21 | 14.0% |
| capital_markets | 5 | 9 | 6 | 0 | 0 | 0 | 20 | 13.3% |
| banking | 6 | 8 | 4 | 1 | −3 | 3 | 19 | 12.7% |
| corporate_finance_risk | 7 | 6 | 5 | 1 | 0 | 0 | 19 | 12.7% |
| insurance | 8 | 5 | 3 | 2 | 0 | 0 | 18 | 12.0% |
| public_finance_tax (public finance & tax) | 3 | 6 | 9 | 0 | −1 | 1 | 18 | 12.0% |
| monetary_macro (monetary policy & macro) | 6 | 5 | 7 | 0 | −2 | 2 | 18 | 12.0% |
| pensions_social (pensions & social funds) | 3 | 6 | 8 | 0 | 0 | 0 | 17 | 11.3% |
| **All** | **49** | **49** | **48** | **4** | **−6** | **6** | **150** | |

| Source | Items | Share |
|---|---|---|
| kaztransoil_ar_2023 | 27 | 18.0% |
| halyk_ar_2023 | 24 | 16.0% |
| enpf_ar_2025 | 19 | 12.7% |
| kase_ar_2025 | 18 | 12.0% |
| ardfm_insurance_market_reform_2026 | 18 | 12.0% |
| otbasy_ar_2025 | 16 | 10.7% |
| nbk_mpr_2025_11 | 14 | 9.3% |
| nbk_mpr_2026_08 | 11 | 7.3% |
| kase_results_q2_2026 | 2 | 1.3% |
| ardfm_insurance_guarantee_explainer_2022 | 1 | 0.7% |

Subtypes: near_synonyms 78, pick_instrument 44, interpret_in_context 28. Status: 55 as_is, 94 revised, 1 hand_built. Gold letters: A 38, B 37, C 37, D 38 (audit-01 re-shuffle for the first 144; topup-02 keys placed by hand). Key length rank (1 = longest): 27 / 41 / 51 / 31. requires_local_knowledge: 8 true, 142 false.
