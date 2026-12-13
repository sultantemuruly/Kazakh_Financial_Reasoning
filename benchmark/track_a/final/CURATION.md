# Track A: curated items (pilot-03 to pilot-05, batch-01 onward)

Each item carries a `field` (one of the eight Track A fields below), set by hand from what the item tests, not from the source. The coverage table at the end is refreshed after every batch.

## Pilots (pilot-03, pilot-04, pilot-05)

Curated on 2026-12-13 by a coding agent (Claude), by hand and with no model calls, against the Track A critic block in [style guide §8](../../../docs/kazakh_style_guide.md) and the preferred terms in §2. Pilots 01 and 02 are left out: they used old prompts and lenient critics, and the full run redoes their concepts. A native speaker has not reviewed these items yet.

- Input: every accepted item in `runs/pilot-0{3,4,5}/final_candidates.jsonl` (56 items; `runs/` is gitignored).
- Output: [`items.jsonl`](items.jsonl), one `TrackAItem` per line (schema in `schemas.py`), plus `source_run`, `original_id`, `status` (`as_is` / `revised`) and `change_note`. `id` equals `original_id`. `near_duplicates` from postprocess is removed (no item had one).
- Every kept item was re-run through the free code checks (`tools/checks.run_checks`: leak check, made-up abbreviation check, Latin letters, question ending, term present, lengths; plus the excerpt-leak check for items with an excerpt). No item has a check error. `validation_warnings` holds the new check warnings.
- On revised items, `critic_warnings` and `critic_scores` are the pilot critics' output on the **pre-edit** text. They were not re-run, since that would mean paid calls.
- No answer was changed. Gold letters were not re-shuffled, so they are unbalanced for now (A 16, B 13, C 11, D 9); `postprocess.py`'s seeded re-shuffle balances them when these items join the full run's items.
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
| pilot-05 | `A.enpf_ar_2025.kk.p00080.c1` | interpret_in_context | TERM_NOT_NEEDED: the fee and salary-deduction distractors were ruled out by everyday words. New distractors are meanings the word parts could carry: an amount credited to the account (state inflation compensation) and the invested money itself; D (total balance) kept. Key unchanged. |
| pilot-05 | `A.halyk_ar_2023.kk.p00099.c2` | pick_instrument | SOUNDS_TRANSLATED: «жеке тұлғаларды қаржыландыруға … бөлді», «Клиенттер мерзімінде қайтаруға тиіс осы жиынтық қаражат … бабын құрайды» → plainer wording. |
| pilot-05 | `A.halyk_ar_2023.kk.p00235.c1` | pick_instrument | TERM_WRONG: removed the made-up abbreviations «(ННШ)», «(ТТҚ)», «(ДКТ)»; dropped the real «(ККЗ)» too, so the key is not the only option with an abbreviation. One term for credit: stem «несие портфеліндегі қарыздар» → «кредит портфелі», option A «несиелік» → «кредиттік» (the key's word). |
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
| pilot-05 | `A.nbk_mpr_2026_08.kk.p00037.c1` | interpret_in_context | §2 one term per item: options mixed «салым» and «депозит» for the same thing; now «депозит» throughout, as in the excerpt. MULTIPLE_CORRECT risk: B (share of USD deposits) was a narrower version of the key; now the exchange-rate weakening pace. Key unchanged. |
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
| `A.halyk_ar_2023.kk.p00365.c2` | pick_instrument | banking | §2 one term per item: D said «несиелік қоржын» while the stem says «несие портфелі»; now «несие портфелі». |
| `A.kase_ar_2025.kk.p00027.c1` | near_synonyms | capital_markets | MULTIPLE_CORRECT: «Клирингілік функциялар» was defensible (the clearing centre guarantees settlement), and the key was the longest option. Now asks which participant does this; distractors are other market participants (market maker, custodian, broker). Key concept unchanged. |
| `A.kase_ar_2025.kk.p00066.c1` | interpret_in_context | capital_markets | ANSWER_LEAK (single-out) / TERM_NOT_NEEDED: «жасыл» means environmental in everyday Kazakh and the key was the only environmental option. Distractors are now other environment-linked bonds (sustainability-linked, bond of an eco company with general use of proceeds, catastrophe bond). Key shortened to the same length as the others, same meaning. |
| `A.kase_ar_2025.kk.p00125.c1` | pick_instrument | capital_markets | ANSWER_LEAK (code: key over 30% longer): B and C now also name a «… мөлшерлемесі», like the key. |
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

- `ardfm_insurance_market_reform_2026.kk.p00027.c1` (сақтандырумен қамту): D (premiums to GDP) is what «insurance penetration» means internationally. The excerpt (3,2% nationally, 7,7% in Almaty, for housing) points to the share of insured objects, so the key holds, but check the reading.
- `nbk_mpr_2025_11.kk.p00008.c1` (инфляциялық күтулер): «Инфляциялық болжам» is close; the stem's «пікірі мен бағалауы» of agents points to expectations.
- `nbk_mpr_2025_11.kk.p00018.c1` (негізгі капиталға инвестициялар): «Жалпы инвестициялар» is broader (adds inventories), not the same; check it reads that way.
- `kaztransoil_ar_2023.kk.p00456.c2` (өзге жиынтық кіріс), revised: the new distractor «Жиынтық кіріс» (total comprehensive income) includes profit or loss, so it does not fit «not recognised in profit or loss»; check it is not read as a second key.
- `kaztransoil_ar_2023.kk.p00570.c1` (трансфертті баға белгілеу бойынша бақылау): in management accounting «трансферттік баға» means internal prices (option A); «бақылау» and the excerpt point to tax control.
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

## Coverage (after batch-01, 98 items)

Target: every field 10–25% of final/, no source above 20%.

| Field | Pilots | batch-01 | Total | Share |
|---|---|---|---|---|
| accounting_ifrs (accounting & reporting, IFRS) | 11 | 4 | 15 | 15% |
| capital_markets | 5 | 9 | 14 | 14% |
| banking | 6 | 8 | 14 | 14% |
| insurance | 8 | 5 | 13 | 13% |
| corporate_finance_risk | 7 | 6 | 13 | 13% |
| monetary_macro (monetary policy & macro) | 6 | 5 | 11 | 11% |
| pensions_social (pensions & social funds) | 3 | 6 | 9 | **9%** (below 10%) |
| public_finance_tax (public finance & tax) | 3 | 6 | 9 | **9%** (below 10%) |

| Source | Items | Share |
|---|---|---|
| halyk_ar_2023 | 18 | 18% |
| kaztransoil_ar_2023 | 17 | 17% |
| ardfm_insurance_market_reform_2026 | 15 | 15% |
| kase_ar_2025 | 12 | 12% |
| enpf_ar_2025 | 10 | 10% |
| nbk_mpr_2025_11 | 10 | 10% |
| otbasy_ar_2025 | 9 | 9% |
| nbk_mpr_2026_08 | 5 | 5% |
| ardfm_insurance_guarantee_explainer_2022 | 1 | 1% |
| kase_results_q2_2026 | 1 | 1% |

Gold letters in batch-01: A 13, B 12, C 12, D 12 (postprocess re-shuffle). Pilot letters are still unbalanced (see above).
