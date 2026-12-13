# Track A: curated pilot items (pilot-03, pilot-04, pilot-05)

Curated on 2026-12-13 by a coding agent (Claude), by hand and with no model calls, against the Track A critic block in [style guide §8](../../../docs/kazakh_style_guide.md) and the preferred terms in §2. Pilots 01 and 02 are left out: they used old prompts and lenient critics, and the full run redoes their concepts. A native speaker has not reviewed these items yet.

- Input: every accepted item in `runs/pilot-0{3,4,5}/final_candidates.jsonl` (56 items; `runs/` is gitignored).
- Output: [`items.jsonl`](items.jsonl), one `TrackAItem` per line (schema in `schemas.py`), plus `source_run`, `original_id`, `status` (`as_is` / `revised`) and `change_note`. `id` equals `original_id`. `near_duplicates` from postprocess is removed (no item had one).
- Every kept item was re-run through the free code checks (`tools/checks.run_checks`: leak check, made-up abbreviation check, Latin letters, question ending, term present, lengths; plus the excerpt-leak check for items with an excerpt). No item has a check error. `validation_warnings` holds the new check warnings.
- On revised items, `critic_warnings` and `critic_scores` are the pilot critics' output on the **pre-edit** text. They were not re-run, since that would mean paid calls.
- No answer was changed. Gold letters were not re-shuffled, so they are unbalanced for now (A 16, B 13, C 11, D 9); `postprocess.py`'s seeded re-shuffle balances them when these items join the full run's items.
- `mining.exclude_runs` in `config.yaml` is set to pilot-03, pilot-04 and pilot-05, so the full run skips these concepts. It reads each run's `concept_queue.jsonl`, so the 20 concepts those runs gave up on are skipped too, and so are the 7 dropped below.

## Counts

| Run | Subtype | as_is | revised | dropped | kept |
|---|---|---|---|---|---|
| pilot-03 | near_synonyms | 1 | 2 | 0 | 3 |
| pilot-03 | pick_instrument | 0 | 1 | 0 | 1 |
| pilot-03 | interpret_in_context | 0 | 1 | 0 | 1 |
| **pilot-03** | all | **1** | **4** | **0** | **5** |
| pilot-04 | near_synonyms | 1 | 2 | 0 | 3 |
| pilot-04 | pick_instrument | 0 | 1 | 0 | 1 |
| pilot-04 | interpret_in_context | 0 | 2 | 0 | 2 |
| **pilot-04** | all | **1** | **5** | **0** | **6** |
| pilot-05 | near_synonyms | 11 | 8 | 2 | 19 |
| pilot-05 | pick_instrument | 6 | 6 | 4 | 12 |
| pilot-05 | interpret_in_context | 2 | 5 | 1 | 7 |
| **pilot-05** | all | **19** | **19** | **7** | **38** |
| **Total** | | **21** | **28** | **7** | **49** |

Kept items by subtype: near_synonyms 25, pick_instrument 14, interpret_in_context 10.  
By topic: insurance 10, banking 9, accounting 8, monetary_policy 8, capital_markets 6, mortgages 4, pensions 4.  
Largest source share: halyk_ar_2023 9/49 (18%), under the 20% cap.

## Changes (revised items)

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

## Dropped items

| Run | Item | Subtype | Reason |
|---|---|---|---|
| pilot-05 | `A.enpf_ar_2025.kk.p00025.c1` | near_synonyms | OUTSIDE_KNOWLEDGE: the key («Біржолғы зейнетақы төлемдері») is the name of a Kazakhstan pension programme (withdrawal for housing or medical care), not general finance; and two distractors (insurance payments, contributions) are ruled out by everyday words. |
| pilot-05 | `A.halyk_ar_2023.kk.p00370.c2` | pick_instrument | Dedup with the fair-value item from the same passage (p00370.c1, whose stem describes this method); the key «Ақшалай қаражаттың дисконттық қозғалысы» is an awkward literal term and the only option not of the form «… бойынша бағалау». |
| pilot-05 | `A.kase_ar_2025.kk.p00090.c1` | pick_instrument | OUTSIDE_KNOWLEDGE / ANSWER_LEAK: «бірінші сыныпты өтімділік тізімі» is a KASE-internal list, and the stem's «тез сатуға болатын» singles out the only option about liquidity. |
| pilot-05 | `A.kaztransoil_ar_2023.kk.p00126.c1` | pick_instrument | Key not clearly right: the passage's «транзиттік сақтандыру тарифтері» are Red Sea war-risk premiums, which were largely charged on hulls, so «Кеме корпусын сақтандыру тарифі» is defensible (MULTIPLE_CORRECT); the stem's «жеткізу кезеңіндегі» also singles out «транзиттік». |
| pilot-05 | `A.nbk_mpr_2025_11.kk.p00028.c2` | interpret_in_context | Dedup: mirror of the «кредиторлық берешек» item from the same passage (p00028.c3, kept); the passage states this definition almost verbatim and the 15% figure in the stem is unused. |
| pilot-05 | `A.nbk_mpr_2026_08.kk.p00031.c1` | pick_instrument | ANSWER_LEAK (single-out by synonym): the stem removes «көмірсутек секторынан» revenue and the key is the only «мұнайлық емес» option; arithmetic also rules out «Жалпы тапшылық». Can't fix without rewriting the concept. |
| pilot-05 | `A.otbasy_ar_2025.kk.p00262.c2` | near_synonyms | TERM_NOT_NEEDED: «алаяқтық» has its everyday meaning (fraud) and the stem describes fraud in plain words, so the key is found without finance knowledge. |

## Kept as is: notes for the native reviewer

These pass §8 as they stand, but a reviewer should look first:

- pilot-05 `ardfm_insurance_market_reform_2026.kk.p00015.c2` (Еурохаттама): kept as general insurance knowledge (the European accident statement is used in many countries). If the reviewer sees it as a local programme rule, it is OUTSIDE_KNOWLEDGE and should go.
- pilot-04 `kaztransoil_ar_2023.kk.p00463.c2` (пайдалану құндылығы) and pilot-05 `ardfm_insurance_market_reform_2026.kk.p00027.c2` (мемлекеттік-жекешелік әріптестік): transparent terms whose stems paraphrase the word parts. They pass under §8's naming-question rule (no shared root, all options real terms of the same kind), but they are easy.
- pilot-05 `ardfm_insurance_market_reform_2026.kk.p00033.c1` (реттеу ортасы): the passage's name for the regulatory sandbox («реттеудің ерекше режимі»). In everyday Kazakh it also means just "regulatory environment".
- pilot-05 `kase_ar_2025.kk.p00031.c2` (капиталдандыру): the market-capitalisation sense, as in the KASE passage; §2 lists the word only for capitalisation of interest.
- Easy, although revised for other reasons: pilot-05 `kase_ar_2025.kk.p00085.c2` (инфляция деңгейі) and pilot-03 `kase_ar_2025.kk.p00044.c1` (ұзақмерзімді кредиттік рейтинг). «Бағалардың өсімі» is inflation in everyday Kazakh and two distractors are weak; «бір жылдан асатын» → «ұзақмерзімді» is close to everyday meaning. Both pass §8 but a reviewer may want harder versions.
- The other as-is items had only easy-item notes, or a single weak distractor (a WARNING under §8).
