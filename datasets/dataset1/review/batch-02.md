# Review: batch-02

The second batch of dataset1, run on 2026-12-19 with exactly the setup agreed in `review/batch-01.md` §11: prompts `writer_v3` and `critic_v2`, the models and the writer's reasoning effort (medium) from `config.yaml`, leak threshold 0.21, the `excluded_names` filter, the Latin-letter and repeated-word term rejects, 3 tasks per term with the agreed task shares and forms, and `exclude_runs: [pilot-01, batch-01]`. Before the batch, one targeted mining run (`mine-02`) added terms for the thin fields. The run folders (`runs/mine-02/`, `runs/batch-02/`) stay on the build machine (gitignored). Every figure below comes from their `mined_terms.jsonl`, `queue_stats.json`, `summary.md`, `leak.md` and `llm_calls.jsonl`, or from scripts run over them. batch-02 is **not** added to `exclude_runs`, and batch-03 has not been started.

Reviewer: Claude (coding agent), 2026-12-19.

**In short.** 293 of 300 terms processed (stopped by the $6.50 cap), **822 accepted, 821 clean** after the leak check. dataset1 now has **1,641 clean examples**. Spend was $6.45 (mining $0.03, batch $6.42), and the key has $8.95 left. The main finding is a **code bug in how the excerpt is chosen** (§3, §9 P1): for about 17% of the terms with excerpt tasks, the excerpt shown does not contain the term. It explains 18 of the 40 critic rejects on excerpt tasks and touches 40 accepted examples here and 41 in earlier runs. I have not changed the code. The brief says to report rather than change a check, so the fix and what to do with those 81 examples are proposals for you to decide.

## 1. Changes since batch-01

- **Targeted mining options in `mine_terms.py`** (step 1 of the brief), with two tests in `tests/test_dataset1.py`:
  - `--sources a,b,c` mines only the listed source ids. An unknown id stops the run.
  - Every mining run now skips passages that an earlier `runs/mine-*/` folder already sent to the miner. They are read from its `mined_terms.jsonl` and from the logged miner requests in its `llm_calls.jsonl`, because a passage that returned no terms leaves no row in `mined_terms.jsonl`. All 400 mine-01 passages were found this way. A rerun of the same run id keeps its own passages, so its calls replay from the cache.
  - The change is one option, one filter and a helper (about 40 lines), so it stayed within the brief's limit.
- Nothing else changed: no prompt, threshold, check or config value. `config.yaml` is as committed in 8879472.

## 2. The term list

### mine-02

Dry run, then the paid run on unmined passages of `nbk_ar_2025`, `nbk_fsr_2025`, `kdif_ar_2021` to `kdif_ar_2025`, `eurasia_insurance_fs_2024`, `eurasia_insurance_fs_2025` and `khc_ar_2025`: 150 passages (12 to 16 per source; kdif_ar_2021 had only 12 eligible unmined passages), 150 miner calls, **$0.0328** (cap $1.00).

- Terms returned: 626; kept 623 (2 not in the passage, 1 too long).
- Kept per field, before dedup: banking 167, insurance 154, corporate_finance_risk 99, accounting_ifrs 87, monetary_macro 76, capital_markets 29, public_finance_tax 6, pensions_social 5.
- After the same rejects, stem and root dedup, document cap, `exclude_runs` and the excluded-names filter as every other term, **mine-02 adds 133 terms** to the list (759 → 892).

| field | left before mine-02 | left after mine-02 | gain |
|---|---:|---:|---:|
| banking | 189 | 225 | +36 |
| insurance | 38 | 55 | **+17** |
| capital_markets | 92 | 99 | +7 |
| monetary_macro | 12 | 42 | **+30** |
| public_finance_tax | 112 | 116 | +4 |
| pensions_social | 40 | 41 | **+1** |
| accounting_ifrs | 178 | 193 | +15 |
| corporate_finance_risk | 98 | 121 | +23 |
| **total** | **759** | **892** | **+133** |

pensions_social gains almost nothing because its source is the Social Code (legal definitions); the reports mined here are banking, insurance and NBK reports.

### The batch-02 queue

`term_queue.py --run batch-02 --terms 300`: 300 terms, round-robin over fields, 37 or 38 per field, at most 20% from one source (the largest: law_securities_market 29, social_code 33, tax_code_2026 28). Task types: distinguish 270, name_term 180, explain_in_context 225, passage_question 135, define 90 (exactly the target shares).

**Check against the brief.** The brief expected batch-02 to use every remaining monetary_macro term and almost all insurance and pensions_social terms. With mine-02 the thin fields are no longer that thin, so round-robin gives every field the same 37–38: batch-02 takes 38 of 42 monetary_macro, 38 of 55 insurance and 37 of 41 pensions_social. That keeps the intent (thin fields nearly used up, their shares held at 12%), so I went ahead.

The run stopped at its cap after **293 terms**: «spent $6.4210 + reserve $0.08 per term would pass $6.50». The 7 unprocessed terms, one from each field except public_finance_tax, stay available for batch-03.

Processed terms per field, legal / mined:

| field | legal | mined | total |
|---|---:|---:|---:|
| banking | 15 | 22 | 37 |
| insurance | 8 | 29 | 37 |
| capital_markets | 29 | 8 | 37 |
| monetary_macro | 0 | 37 | 37 |
| public_finance_tax | 28 | 9 | 37 |
| pensions_social | 32 | 4 | 36 |
| accounting_ifrs | 0 | 36 | 36 |
| corporate_finance_risk | 0 | 36 | 36 |
| **total** | 112 | 181 | **293** |

**Terms left after batch-02** (if batch-02 is added to `exclude_runs`): **599**. banking 188, accounting_ifrs 157, corporate_finance_risk 85, public_finance_tax 79, capital_markets 62, insurance 18, **monetary_macro 5**, **pensions_social 5**.

**Near-duplicate terms in the queue.** A few pairs name one concept in different words, and the root dedup cannot see it because the roots differ: «базистік тармақ» and «базистік пункт» (basis point), and five forms of KDIF's guaranteed compensation («кепілді өтем», «кепілдік берілген өтемді төлеу», «депозиторларға кепілдік берілген өтем», «өтем төлеу», «кепілдікті өтеу»). That is about 5 of 300 terms. I noticed it before the paid run and kept going rather than change the dedup on my own. Example-level dedup found no near-duplicates (§3), because the writer phrases each term's tasks differently. See §9 P3.

## 3. Tasks

| | count |
|---|---:|
| Tasks written (293 terms × 3) | 879 |
| Rejected by code checks | 12 |
| Rejected by the critic | **45** (42 WRONG_ANSWER, 3 NOT_SUPPORTED) |
| Near-duplicates (within the run) | 0 |
| **Accepted** | **822** (2.81 per term) |
| Flagged by the leak check (§4) | 1 |
| Near-duplicates of pilot-01 or batch-01 examples (step 4) | **0** |

**Code rejects:** name_term giveaway 9, distinguish term not in the question 2, distinguish second term not in the question 1. Several name_term giveaways are triggered by a generic head word or a prefix: «сақтандыру» in «аннуитеттік сақтандыру» (the question says «сақтандыру компаниясына»), and «банк» matching «банкрот» for «агент банк». These rules work as agreed, and the cost is a few tasks.

**Critic rejects by task type:** explain_in_context 27, passage_question 13, distinguish 4, define 1. That is 5.1% of the tasks sent to the critic, against 3.3% in batch-01. **I read all 45.**

- **I agree with 37** as clear errors. 13 of these are on a term the shown excerpt never uses (below). Others: a reversed direction (bonuses *earned for* buying a tariff, read as *spent on* it, twice; Sinoasia B&R *bought by* the bank, read as *buying* it); «кемінде жартысын» (at least half) restated as «жартысынан көбін» (more than half); 56% of an 86% sub-segment restated as more than half of all sole-proprietor debt; the secondary-market price called the placement price; insurers «excluding» war and nuclear events when the excerpt says they still pay the surrender value; «өтелмеген» for «алынбаған немесе жойылмаған» conviction; a savings deposit said to be harder to withdraw from than a term deposit; reasons invented for a figure the law only states («зейнетақының ең төмен мөлшері» set yearly «because of inflation»).
- **6 are strict but defensible:** the answer adds a plausible claim the excerpt does not make, such as «негізгі өлшемі» where the excerpt says «one of the measures», or «only» on working days where the excerpt describes an exception. They are C6, C9, C22, C25, C36 and C45 in my notes.
- **1 I disagree with:** `d1.nbk_ar_2025.p00011.e1916b.t1.distinguish` (R4 in §6). The question asks what to call *only the income-tax part* of a list of receipts, and the answer «салық түсімдері» is right. The critic read it as the whole list.
- **1 is unclear:** `d1.law_insurance_activity.p00007.fca344.t1.distinguish`. The critic says the answer puts insurers outside the professional participants, but the answer's «сақтандыру ұйымдарынан бөлек … да кіреді» includes them. The answer's other claim, that the subjects of insurance activity are «тек» (only) insurers, is doubtful in its own right, so dropping it costs little.

None is a style rejection. One critic in 45 being wrong is close to batch-01's record.

**The excerpt bug.** In 13 of the 37 clear errors, and 18 of the 40 critic rejects on excerpt tasks, the excerpt the user sees does not contain the term. The writer then invents a link («Мұнда сақтандыру агенті – мәтінде аталған … делдал», «Үзіндіде тікелей аталмаса да …»). There are two causes, both in code:

1. **Legal terms:** `common.excerpt()` cuts around the first sentence where `term_in_text()` is true, and `term_in_text()` needs only *half* of the term's words. In a definitions article an earlier item with «сақтандыру» wins over item 16 «сақтандыру агенті», so the excerpt shows items 11-1 and 12 (R1 in §6). Examples: «сақтандыру агенті», «сақтандыру брокері», «фискалдық деректер операторы», «тәуелсіз жұмыскер», «конструктивті бақылау», «бағалы қағаздарды номиналды ұстау».
2. **Mined terms:** `mine_terms.check_term()` uses the same half-match to confirm that a mined term is in its passage, so some mined terms are not in their passage at all: «ақша-кредит ортасы» from a passage with «макроқаржылық ортасы», «агент банк», «салымдардың долларлануы».

Measured with a stricter test (every content word of the term present in the excerpt, by its first letters):

| run | terms with excerpt tasks | excerpt lacks the term | accepted excerpt examples on those terms | critic rejects on excerpt tasks on those terms |
|---|---:|---:|---:|---:|
| pilot-01 | 48 | 1 | 1 of 68 | 0 of 0 |
| batch-01 | 220 | 35 | 40 of 252 | 6 of 20 |
| batch-02 | 278 | 46 | 40 of 312 | 18 of 40 |

The share is the same in batch-01, but there writer_v2 could still lean on excerpt 2. writer_v3 now restricts excerpt tasks to excerpt 1, which exposes the wrong cut. The critic catches about a third. The 40 accepted ones here are not all bad: I read 12, and most explain the term sensibly from the surrounding text. But they teach «in this text, X means …» about a text that does not use X. See §9 P1.

### Accepted per task type and field

| task_type | accepted | share | target |
|---|---:|---:|---:|
| distinguish | 257 | 31% | 30% |
| name_term | 167 | 20% | 20% |
| explain_in_context | 191 | 23% | 25% |
| passage_question | 121 | 15% | 15% |
| define | 86 | 10% | 10% |

explain_in_context is 2 points under target because most critic rejects fall there.

Accepted per field: banking 96, insurance 101, capital_markets 106, monetary_macro 108, public_finance_tax 102, pensions_social 102, accounting_ifrs 103, corporate_finance_risk 104 (12–13% each).

**Variety of wording.** The assigned forms are followed: distinguish situation 128, difference 65, contrast 64; name_term which_term 43, scenario 42, what_called 42, name_it 40; explain_in_context means 50, explain 48, sense 47, role 46; passage_question why 49, consequence 37, relation 35; define 21–22 each. «… айырмашылығы неде?» opens 12 of 257 distinguish questions. The most common two-word opening of a distinguish question appears 4 times. name_term questions ending «қалай аталады?»: 68 of 167 (41%, batch-01 40%). name_term answers opening «Бұл –» 41 and «Бұл жағдайда сөз» 29 of 167. explain_in_context questions still mostly start «Осы үзіндіде / Осы үзіндідегі» (167 of 191), and 26 of 191 are «… нені білдіреді?». These figures are about batch-01's, so no drift.

Mean example length: 107.8 words. About 243,000 training tokens (chars / 3). Warnings: 2 avoided terms, 1 case suffix on a bare number.

**Cross-run duplicates (step 4).** I checked batch-02's 822 accepted examples against the 827 of pilot-01 and batch-01 with generate.py's rule (char 6-gram Jaccard of question + answer, excerpt removed, ≥ `dedup_jaccard` 0.60). **No pair reaches 0.60**: max 0.255, 95th percentile 0.193, median 0.113. As the brief says, no cross-run check was added to the pipeline. It is worth adding before the final build, which merges all runs, but nothing needs dropping now.

## 4. The leak check

- 822 examples checked, **1 flagged**: `d1.acb_fs_2025.p00035.2829fd.t3.define`, Jaccard 0.221 with `A.kaztransoil_ar_2023.kk.p00468.c2`. The example defines «тиімді пайыздық мөлшерлеме әдісі» as the method for computing amortised cost and allocating interest income by discounting future cash flows. The Track A item asks for the name of exactly that method, with that term as the right option. **A true near-copy of the tested definition**, so dropping it is right.
- **Excluded-name flags: 0.** The queue filter keeps such passages out (it dropped 58 terms whose own passage names Otbasy Bank, Halyk Bank, KazTransOil or ENPF).
- Shared word 8-grams with Track A or Track B: **0**. 13-gram share in a blocklisted document: max **0.017** (limit 0.10).
- Jaccard of question + answer: median 0.064, 95th percentile 0.107, max 0.221; the next highest is 0.194. Excerpt against Track A contexts (312 examples): median 0.035, max 0.083.
- **Calibration recheck.** The rewordings still score 0.223–0.458. `--calibrate` proposes 0.22, the midpoint of the gap, but the one example in that gap is the true near-copy above. With 0.22 it would pass. **I propose keeping 0.21.**
- Term overlap (reported only): 19 of 293 terms match a Track A `key_terms_kk` entry (for example «ақша массасы», «төлем балансы», «тиімді пайыздық мөлшерлеме әдісі», «қайта сақтандыру», «үлестік қатысу әдісі»), and 21 of 145 Track A items have a matching term. Some matches are loose root matches («портфель» ~ «субпортфель», «капитал» ~ «капиталдандыру»).

## 5. Spend

| | $ |
|---|---:|
| mine-02 (150 miner calls) | 0.0328 |
| batch-02 writer | 6.1809 |
| batch-02 critic | 0.2401 |
| **Total** | **6.4538** (the key's usage moved by $6.454, from $39.59 to $46.05) |
| batch-02 per term | 0.0219 |
| batch-02 per accepted example | 0.0078 |
| batch-02 per clean example | 0.0078 |

Per term is up slightly from batch-01's $0.0212: the writer's output averaged 2,990 tokens a call (2,280 of them reasoning).

**Balance: limit $55, usage $46.05, $8.95 left.**

## 6. Examples

Excerpts are cut to their first 25 words, as in earlier reviews.

### Accepted: three per task type

#### distinguish

**A1.** `d1.law_securities_market.p00008.8e8c3a.t1.distinguish` — term «облигацияның номиналды құны», second term «облигацияның нарықтық құны», form situation, capital_markets, legal_definition

> **user:** Инвестор биржадан бағалы қағазды 950 теңгеге сатып алды, бірақ өтеу мерзімі келгенде эмитент оған проспектіде бекітілгендей тура 1000 теңге қайтарады. Осы 1000 теңгені облигацияның номиналды құны деу керек пе, әлде нарықтық құны ма?
>
> **assistant:** Мұндағы 1000 теңге – облигацияның номиналды құны, себебі ол шығарылым шарттарында айқындалған және эмитент қайтаруға міндетті тұрақты ақшалай мән. Облигацияның нарықтық құны – сұраныс пен ұсынысқа байланысты биржада қалыптасатын нақты сауда бағасы, яғни бұл жағдайда ол 950 теңгеге тең. Нарықтық баға тұрақты емес және номиналдан өзгеше болуы мүмкін.

**A2.** `d1.nbk_ar_2025.p00028.11e798.t1.distinguish` — term «коллекциялық монета», second term «инвестициялық монета», form situation, capital_markets, mined

> **user:** Азамат банктен таралымы шектеулі, дизайны ерекше және тарихи оқиғаға орайластырылған мерейтойлық металл ақша сатып алды. Оны инвестициялық монета деу керек пе, әлде коллекциялық монета ма?
>
> **assistant:** Бұл – коллекциялық монета, себебі ол шектеулі таралыммен шығарылған және ерекше дизайнға ие, негізінен жинақтау мен топтама жасауға арналған. Инвестициялық монета бағалы металдан жасалып, қаражатты сақтау және көбейту құралы ретінде қызмет етеді, оның құны дизайнына емес, құрамындағы металдың нарықтық бағасына тәуелді, сондықтан бұл жағдайға сәйкес келмейді.

**A3.** `d1.kdif_ar_2022.p00003.39eec0.t1.distinguish` — term «салымдардың долларлануы», second term «шетел валютасындағы депозит», form contrast, banking, mined

> **user:** Клиент банкте АҚШ долларымен шот ашты. Бұл жағдайды бірден «салымдардың долларлануы» деп атауға бола ма, әлде бұл тек «шетел валютасындағы депозит» пе? Осы екі ұғымның бір-бірінен қандай айырмашылығы бар?
>
> **assistant:** Жекелеген клиенттің доллармен шот ашуы шетел валютасындағы депозит болып саналады. Ал салымдардың долларлануы деп бүкіл банк жүйесіндегі барлық депозиттер көлеміндегі шетел валютасындағы салымдардың басым үлесін атайды. Яғни, біріншісі нақты бір қаржылық құралды білдірсе, екіншісі макроэкономикалық деңгейдегі көрсеткішті немесе жаппай құбылысты көрсетеді.

#### name_term

**A4.** `d1.nbk_fsr_2025.p00020.569b65.t2.name_term` — term «валюталық интервенция», form which_term, monetary_macro, mined

> **user:** Орталық банктің ұлттық ақша құнын тұрақтандыру немесе бағытын өзгерту мақсатында қор биржасында шетел ақшасын ірі көлемде сатып алу немесе сату әрекетін қандай терминмен атайды?
>
> **assistant:** Мұны валюталық интервенция деп атайды. Бұл макроэкономикалық құрал негізінен валюта бағамының күрт ауытқуларын жұмсарту және ішкі нарықтағы сұраныс пен ұсынысты теңестіру үшін қолданылады.

**A5.** `d1.social_code.p00009.3de57f.t2.name_term` — term «кедейлік шегі», form scenario, pensions_social, legal_definition

> **user:** Азаматтың отбасындағы бір адамға шаққандағы табысы өте аз болғандықтан, мемлекет оны арнайы бекітілген ең төменгі ақшалай көрсеткішпен салыстырып, қаржылай қолдау көрсетеді. Бұл жағдайда қандай әлеуметтік көрсеткіш туралы сөз болып отыр?
>
> **assistant:** Бұл жағдайда сөз кедейлік шегі туралы. Ол – мұқтаж азаматтарға мемлекеттік атаулы әлеуметтік көмектің мөлшерін анықтау үшін қолданылатын, бір адамға тиесілі кірістің ең төменгі шамасы.

**A6.** `d1.tax_code_2026.p00022.b6b7e6.t2.name_term` — term «борыштық бағалы қағаздар бойынша сыйлықақы», form which_term, public_finance_tax, legal_definition

> **user:** Қаржыда купондық қарыз құралдарының бастапқы орналастырылу немесе сатып алыну бағасы олардың номиналдық құнынан жоғары болған кезде пайда болатын оң айырманы не дейді?
>
> **assistant:** Мұны борыштық бағалы қағаздар бойынша сыйлықақы деп атайды. Бұл ұғым эмитент бағалы қағаздарды нарыққа шығарғанда немесе инвестор сатып алғанда, олардың нақты бағасы бастапқы белгіленген номиналдық бағасынан қымбат болған жағдайды көрсетеді.

#### explain_in_context

**A7.** `d1.eurasia_insurance_fs_2024.p00022.21dabf.t3.explain_in_context` — term «міндеттемелерді орындамау тәуекелі», form sense, corporate_finance_risk, mined

> **user:** Мәтін үзіндісі: «Әрбір есепті кезең аяқталған күні ұсталатын қайта сақтандыру шарттары тобының баланстық құны сақтандыру өтемінің қалған бөлігі бойынша активтің және туындаған сақтандыру шығындары бойынша активтің сомасы …» *(excerpt from `eurasia_insurance_fs_2024.kk.p00022`, 149 words, shortened here)*
>
> Осы үзіндіде «міндеттемелерді орындамау тәуекелі» қандай мағынада қолданылған?
>
> **assistant:** Мұнда міндеттемелерді орындамау тәуекелі – қайта сақтандырушы компанияның шарт бойынша өз мойнына алған сақтандыру өтемдерін жүзеге асыра алмау қаупі. Мәтінге сәйкес, топ болашақ ақша ағындарын есептегенде осы қауіпті міндетті түрде ескереді және оның әсерін пайда немесе залал құрамында таниды.

**A8.** `d1.nbk_fsr_2025.p00121.bc8466.t2.explain_in_context` — term «бөлшек несие портфелі», form role, banking, mined

> **user:** Мәтін үзіндісі: «Ипотекалық сегментте сұраныс құбылмалы болып, көбінесе мемлекеттік бағдарламаларға және пайыздық мөлшерлемелерді реттеуге тәуелді болды15. бастапқы жарна кезінде 3 жылға дейін пайдалануда болған автокөлік құралын сатып …» *(excerpt from `nbk_fsr_2025.kk.p00121`, 128 words, shortened here)*
>
> Осы үзіндідегі «бөлшек несие портфелі» нені білдіреді және ол мәтіндегі негізгі ойды түсіну үшін қандай рөл атқарады?
>
> **assistant:** Мұнда бөлшек несие портфелі банктердің жеке тұлғаларға берген барлық қарыздарының жалпы көлемін білдіреді. Үзіндіде бұл термин өте маңызды, себебі автор дәл осы халыққа берілген несиелердің сапасы нашарлағанын түсіндіреді. Осы портфельдің ішіндегі проблемалық қарыздар үлесінің 6,5%-ға дейін өскені несие тәуекелінің артқанын көрсетеді.

**A9.** `d1.law_payments.p00002.ca90c8.t2.explain_in_context` — term «ақша аударымдары жүйесі», form role, banking, legal_definition

> **user:** Мәтін үзіндісі: «1) ағымдағы шот – банктік шот шарты негізінде банк немесе банк операцияларының жекелеген түрлерін жүзеге асыратын ұйым ашатын банктік шот; 2) ақпараттық көрсетілетін банктік қызметтер …» *(excerpt from `law_payments.kk.p00002`, 149 words, shortened here)*
>
> Осы үзіндіде «ақша аударымдары жүйесі» қандай рөл атқарады және ол мәтіндегі төлемдерді іске асыру үшін неліктен маңызды?
>
> **assistant:** Мәтінде ақша аударымдары жүйесі банктер немесе басқа ұйымдар қаражатты жіберу үшін қолданатын арнайы орта ретінде көрсетілген. Оның басты рөлі – төлем жүйесі операторымен жасалған келісім негізінде клиенттердің операцияларын іс жүзінде орындауға мүмкіндік беретін технологиялық және бағдарламалық базаны қамтамасыз ету.

#### passage_question

**A10.** `d1.nbk_fsr_2025.p00026.575f01.t3.passage_question` — term «тікелей шетелдік инвестициялар», form consequence, monetary_macro, mined

> **user:** Мәтін үзіндісі: «2025 жылы елге тікелей шетелдік инвестициялар азайғаны байқалады, бұл елге валюта ұсынысының ағынын төмендетеді. Сонымен бір мезгілде резиденттердің шетелге инвестициялары өсті, бұл тікелей шетелдік инвестициялардың …» *(excerpt from `nbk_fsr_2025.kk.p00026`, 111 words, shortened here)*
>
> Мәтінде айтылғандай, тікелей шетелдік инвестициялар ағынының азаюы және резиденттердің шетелге бағытталған инвестицияларының өсуі экономика үшін қандай салдарға әкеледі?
>
> **assistant:** Бұл жағдай тікелей шетелдік инвестициялардың нетто-әкетілуін арттырады, яғни елден сыртқа шығатын капитал ішке кіретін қаражаттан көп болады. Оның салдарынан ішкі нарықта шетел валютасының ұсынысы азаяды. Ал бұрынғы инвесторларға кіріс төлеу міндеттемесі жалғасатындықтан, валютаға деген сұраныс күшейе түседі.

**A11.** `d1.social_code.p00006.6b32f0.t3.passage_question` — term «жан басына шаққандағы орташа кіріс», form relation, pensions_social, legal_definition

> **user:** Мәтін үзіндісі: «51) жалдамалы жұмыскер – жұмыс істелген уақыт не өндірілген тауардың бірлігі үшін не көрсетілген қызметтер үшін тәртіп пен төлемді тапсырыс беруші айқындайтын еңбек шарты бойынша …» *(excerpt from `social_code.kk.p00006`, 134 words, shortened here)*
>
> Үзіндіге сәйкес отбасының жиынтық кірісі мен оның мүшелері жан басына шаққандағы орташа кіріс арқылы өзара қалай байланысады?
>
> **assistant:** Жан басына шаққандағы орташа кіріс отбасының жалпы табысы мен оның мүшелерінің саны арасындағы математикалық қатынасты білдіреді. Яғни, отбасының бір айлық барлық түсімдері қосылып, ортақ сома шығарылады да, ол әрбір мүшеге теңдей бөлінеді. Нәтижесінде жиынтық табыстың әр адамға қанша көлемде тиесілі екені анықталады.

**A12.** `d1.tax_code_2026.p00025.fce007.t3.passage_question` — term «айлық есептік көрсеткіш», form why, public_finance_tax, legal_definition

> **user:** Мәтін үзіндісі: «Өзге де ұғымдар: 1) айлық есептік көрсеткіш – тиісті қаржы жылына арналған республикалық бюджет туралы заңда белгіленген және осы Кодексте айқындалған күнге қолданыста болатын айлық …» *(excerpt from `tax_code_2026.kk.p00025`, 137 words, shortened here)*
>
> Мәтінге сүйенсек, айлық есептік көрсеткішті қолдану кезінде неге оның нақты қай күні күшінде болғанын ескеру қажет?
>
> **assistant:** Айлық есептік көрсеткіш әрбір қаржы жылына арналған бюджет туралы заңмен бекітіледі және уақыт өте келе өзгереді. Салық немесе өзге де төлемдерді есептегенде қателік кетпеуі үшін, заң актісі сол шаманың қай кездегі мөлшерін алу керектігін нақты талап етеді.

#### define

**A13.** `d1.law_securities_market.p00002.027b57.t3.define` — term «делистинг», form what_is, capital_markets, legal_definition

> **user:** Делистинг деген не?
>
> **assistant:** Делистинг – бағалы қағаздарды қор биржасының ресми тізімінен шығару. Бұл процедура нәтижесінде компанияның акциялары немесе облигациялары сол алаңда бұдан былай ашық сатылмайды. Ол эмитенттің өз бастамасымен немесе биржа талаптарына сай болмаған жағдайда орын алуы мүмкін.

**A14.** `d1.social_code.p00013.07d5d7.t3.define` — term «тәуелсіз жұмыскер», form simple, pensions_social, legal_definition

> **user:** Тәуелсіз жұмыскер ұғымын қарапайым тілмен түсіндіріп беріңізші.
>
> **assistant:** Тәуелсіз жұмыскер – бұл табыс табу мақсатында қандай да бір жұмысты немесе қызметті өз бетінше атқаратын, алайда мемлекеттік органдарда ресми тіркелмеген адам. Оның қатарына тіркеуден өткен дара кәсіпкерлер, жеке практикамен айналысатындар немесе компания құрылтайшылары кірмейді.

**A15.** `d1.nbk_ar_2025.p00039.8f6524.t3.define` — term «қарыз алу құны», form what_is, corporate_finance_risk, mined

> **user:** Қаржы саласында қарыз алу құны деген не?
>
> **assistant:** Қарыз алу құны – жеке тұлғаның, компанияның немесе мемлекеттің несие және басқа да қарыз қаражатын тартуына, сондай-ақ оны пайдалануына байланысты жұмсайтын барлық шығындары. Оған негізінен пайыздар, банк комиссиялары және қарызды ресімдеуге қатысты басқа да төлемдер кіреді. Бұл көрсеткіш қаражат тартудың қаншалықты тиімді немесе қымбат екенін көрсетеді.

### Rejected (four by the critic, one by code)

R1–R3 are critic rejects I agree with. R1 shows the excerpt bug: excerpt 1 shows items 11-1 and 12 of the definitions article, while «сақтандыру агенті» is item 16. R4 is the one critic reject I disagree with. R5 is a code reject (name_term giveaway) that I count as a false positive: «банк» probably matched inside «банкрот».

**R1.** `d1.law_insurance_activity.p00006.89be63.t3.explain_in_context` — term «сақтандыру агенті», critic WRONG_ANSWER: Excerpt 1 never mentions insurance agents; it only defines the business reputation of persons, so the claims that the text names agents as direct contract-makers and that agents rely on company reputation are not in the excerpt.

> **user:** Мәтін үзіндісі: «11-1) құқықтарды (талаптарды) сенімгерлік басқару шарты – сервистік компания мен "Қазақстан Республикасындағы банктер және банк қызметі туралы" Қазақстан Республикасы Заңының 63-бабының 1-тармағында аталған тұлға немесе …» *(excerpt from `law_insurance_activity.kk.p00006`, 130 words, shortened here)*
>
> Осы үзіндіде сақтандыру агенті қандай рөл атқарады және ол мәтінде айтылғандар үшін неге маңызды?
>
> **assistant:** Мұнда сақтандыру агенті – мәтінде аталған сақтандыру ұйымдарының атынан келісімшарттарды тікелей жасайтын басты делдал. Үзіндіде сақтандыру ұйымдарының басшы қызметкерлерінің мінсіз іскерлік беделіне назар аударылады, ал агенттер компанияның беделіне сүйене отырып клиенттермен жұмыс істейтіндіктен, олардың рөлі ұйымның қызметі мен сенімділігін сақтауда өте маңызды.

**R2.** `d1.law_banks_2026.p00001.e8cd70.t2.explain_in_context` — term «бақылау», critic WRONG_ANSWER: The excerpt says the board condition is 'at least half' (кемінде жартысын), but the answer says 'more than half' (жартысынан көбін), misstating the excerpt's condition.

> **user:** Мәтін үзіндісі: «Осы Заңда мынадай негізгі ұғымдар пайдаланылады: № 352-VIII енгізіледі 2) әмбебап банк лицензиясы – уәкілетті органның банкке, Қазақстан Республикасының бейрезидент банкінің филиалына банк операцияларын және …» *(excerpt from `law_banks_2026.kk.p00001`, 132 words, shortened here)*
>
> Осы үзіндіде «бақылау» термині қандай мағынада қолданылған?
>
> **assistant:** Мұнда бақылау – бір тұлғаның басқа заңды тұлғаның немесе ұйымның қызметін толық билеп-төстеу және шешімдерін айқындау мүмкіндігі. Мәтінге сәйкес, бұл күй акциялардың елу пайыздан астамын иеленгенде немесе басқару органының жартысынан көбін сайлау құқығы болғанда туындайды.

**R3.** `d1.bcc_ar_2024.p00017.ba10e5.t2.explain_in_context` — term «тариф», critic WRONG_ANSWER: The excerpt says bonuses are earned for buying a tariff (тариф сатып алу үшін бонус алу), not that bonuses are spent to buy a tariff, so the answer reverses the direction.

> **user:** Мәтін үзіндісі: «ҚТЖ үшін біртұтас жеке шот бойынша төлемнің арнайы түрі іске асырылды, 3 млрд теңгеден астам сомаға 514 төлем жасалды. Цифрлық теңге жобасын іске асыру. Банктің …» *(excerpt from `bcc_ar_2024.kk.p00017`, 143 words, shortened here)*
>
> Осы үзіндідегі «тариф» терминінің мағынасын түсіндіріп беріңізші.
>
> **assistant:** Бұл мәтінде тариф – банктің клиентке ұсынатын қызметтер пакетінің бекітілген бағасы немесе шарты. Үзіндіге сәйкес, клиент бейілділік жүйесі аясында жинаған бонустарын осындай банк қызметтері жиынтығын сатып алуға жұмсай алады.

**R4.** `d1.nbk_ar_2025.p00011.e1916b.t1.distinguish` — term «салық түсімдері», critic WRONG_ANSWER: The situation lists CIT, fines and dividends together, so the answer's claim that the sum consists only of mandatory tax payments is false, and the collection fits the broader term мемлекеттік бюджет кірістері.

> **user:** Қаржы министрлігінің есебінде қазынаға заңды тұлғалардан түскен корпоративтік табыс салығы мен айыппұлдар, сондай-ақ мемлекеттік компаниялардың дивидендтері көрсетілген. Осылардың ішінде тек табыс салығынан түскен қаражатты мемлекеттік бюджет кірістері деу керек пе, әлде салық түсімдері ме?
>
> **assistant:** Бұл қаражат – салық түсімдері, себебі ол бюджетке төленетін міндетті салықтық төлемдерден ғана құралады. Ал мемлекеттік бюджет кірістері – ауқымдырақ ұғым, оған салықтардан бөлек, айыппұлдар, трансферттер және дивидендтер сияқты басқа да барлық түсімдер кіреді, сондықтан бұл термин тек салыққа ғана емес, жалпы жиналған сомаға қатысты қолданылады.

**R5.** `d1.kdif_ar_2021.p00041.427b25.t2.name_term` — term «агент банк», code check: name_term: the question contains the term

> **user:** Депозиттерге кепілдік беру қоры атынан банкрот болған қаржы ұйымының салымшыларына кепілдік берілген өтемді төлейтін, арнайы таңдалған қаржы ұйымы қаржыда қалай аталады?
>
> **assistant:** Агент банк деп депозиттерге міндетті кепілдік беру қорымен жасалған келісім негізінде салымшыларға өтем төлеу міндетін атқаратын тұрақты банкті атайды. Ол делдал ретінде әрекет етіп, азаматтардың өз ақшасын қауіпсіз әрі тез қайтарып алуына жағдай жасайды.


## 7. My reading of 30 accepted examples

A stratified sample of 30 clean examples (6 per task type, seed 20261219), each read against the excerpts the writer saw and the legal definition, when there is one.

| | of 30 |
|---|---:|
| Grounded | 28 |
| Correct | 29 |
| Natural Kazakh | 29 |

- **S04** (`d1.kdif_ar_2023.p00056.088f30.t1.distinguish`, «депозиттерді кепілдікпен қамту деңгейі» vs «депозит бойынша кепілдік өтемі»): a reasonable contrast, but neither excerpt uses the first term. Excerpt 1 is about KDIF's international work, a mined term not in its passage (the §3 bug). The definition given («the share of protected funds among all deposits») is one common reading. It is not grounded in anything the writer saw.
- **S19** (`d1.eurasia_insurance_fs_2025.p00022.4a30ca.t3.passage_question`, «қаржылық емес тәуекелге тәуекелдік түзету»): the question asks why the group does not disaggregate the change in the risk adjustment. The excerpt only states the policy. IFRS 17 lets an insurer choose, and the answer presents it as a necessity («ескерілуі қажет»). Not grounded and partly wrong.
- **S08** (`d1.eurasia_insurance_fs_2025.p00044.8272eb.t2.name_term`, «андеррайтинг тәуекелі»): correct, but the question has a broken clause, «жиналған сыйлықақылар болашақ төлемдерді жаппай қалу қаупі». A verb is missing («жаба алмай қалу»).
- Field labels, not errors in the text: «тарифтік смета» (S05, from KEGOC's statements) is labelled monetary_macro by the miner, and «коллекциялық монета» (S01) capital_markets. Mined fields are the miner's choice, and a few are loose.

The rest read well. The situation tasks are again the strongest part: S02 (a bond bought at 950 and redeemed at its face value of 1,000: nominal value vs market value) and S01 (a commemorative coin: collector vs investment coin, matching the NBK definition in excerpt 2) are concrete and test the contrast Track A cares about. The legal-definition tasks (S11, S12, S21, S24, S26) keep the law's conditions, including S26's list of who is *not* an independent worker. The monetary_macro terms from mine-02 (S06, S07, S22, S23) are textbook-correct, and the answers to excerpt tasks keep the direction of change (S22: falling FDI inflows → less FX supply, more demand).

## 8. Running totals

Clean examples (accepted, not leak-flagged), by run:

| run | accepted | clean |
|---|---:|---:|
| pilot-01 | 169 | 167 |
| batch-01 | 658 | 653 |
| batch-02 | 822 | 821 |
| **total** | 1,649 | **1,641** |

Per field (target 8% to 25% each):

| field | pilot-01 | batch-01 | batch-02 | total | share |
|---|---:|---:|---:|---:|---:|
| banking | 27 | 81 | 96 | 204 | 12.4% |
| insurance | 20 | 84 | 101 | 205 | 12.5% |
| capital_markets | 23 | 82 | 106 | 211 | 12.9% |
| monetary_macro | 16 | 82 | 108 | 206 | 12.6% |
| public_finance_tax | 23 | 75 | 102 | 200 | 12.2% |
| pensions_social | 17 | 84 | 102 | 203 | 12.4% |
| accounting_ifrs | 23 | 81 | 102 | 206 | 12.6% |
| corporate_finance_risk | 18 | 84 | 104 | 206 | 12.6% |

Every field is inside the 8–25% band.

Per task type:

| task_type | pilot-01 | batch-01 | batch-02 | total | share | target |
|---|---:|---:|---:|---:|---:|---:|
| distinguish | 50 | 200 | 257 | 507 | 30.9% | 30% |
| name_term | 32 | 134 | 167 | 333 | 20.3% | 20% |
| explain_in_context | 43 | 159 | 191 | 393 | 23.9% | 25% |
| passage_question | 25 | 93 | 121 | 239 | 14.6% | 15% |
| define | 17 | 67 | 85 | 169 | 10.3% | 10% |

If the 81 examples on mis-cut excerpts are dropped (§9 P1), the total is 1,560. explain_in_context falls to about 22% and passage_question to about 14%.

## 9. Proposals for batch-03

**P1. Fix the excerpt choice before batch-03, and decide on the 81 examples (recommended).** Evidence in §3: 46 of 278 excerpt terms in batch-02, and 35 of 220 in batch-01, got an excerpt without the term. They caused 18 of the 40 critic rejects on excerpt tasks, and 81 accepted examples (pilot-01 1, batch-01 40, batch-02 40) rest on them. Proposed code change, with tests, and no prompt or threshold change:
  - `excerpt()`: cut around the first sentence that contains *every* content word of the term, and fall back to the half-match only when no sentence has them all.
  - `term_queue.py`: when the term's own excerpt still lacks the term, give that term no excerpt task (it gets distinguish / name_term / define instead), or skip it.
  - `mine_terms.check_term()`: require every word of a mined term in its passage («not in passage» otherwise). This drops some mined terms from the list. I would report how many before batch-03.
  - The 81 examples: I recommend dropping them, as with the excluded-name examples. Most read sensibly, but they teach «in this text, X means …» about a text without X. That leaves 1,560 clean examples.

**P2. Term count and cap for batch-03.** At batch-02's 2.80 clean examples per term and $0.0219 per term:

| | keep the 81 | drop the 81 (P1) |
|---|---:|---:|
| clean examples now | 1,641 | 1,560 |
| needed for ~2,500 | ~860 | ~940 |
| terms | **~310** | **~335** |
| cap (terms × $0.0219 + $0.08 reserve, rounded up) | **$7.00** | **$7.50** |

Both fit the key's $8.95. With P1, fewer critic rejects on excerpt tasks should push the yield slightly above 2.80, so 335 terms is on the safe side. 599 terms are left. Round-robin will take all 5 monetary_macro, all 5 pensions_social and all 18 insurance terms, and the other ~300 come from banking, accounting_ifrs, corporate_finance_risk, public_finance_tax and capital_markets (about 55–60 each; capital_markets has 62). Projected final shares at ~2,500: monetary_macro and pensions_social about 8.7–8.8%, insurance about 10%, the other five about 14–15%. All stay within 8–25%, but monetary_macro and pensions_social sit just above the minimum.

**P3. Optional: a mine-03 for monetary_macro (≈ $0.03).** Unmined eligible passages are left in `nbk_fsr_2025` (about 110) and `nbk_ar_2025` (about 15). mine-02's 30 NBK passages added about 30 monetary_macro terms after dedup, so about 100 more passages could add several dozen. That lifts monetary_macro's share above the 8% edge. The new `--sources` option does it with no code change. pensions_social cannot be helped this way (Social Code only).

**P4. Optional: same-concept synonyms in the term dedup.** The queue had about 5 of 300 terms naming the same concept in other words (§2: «базистік тармақ» / «базистік пункт», the forms of «кепілдік берілген өтем»). A short synonym list in `config.yaml` (тармақ ~ пункт, өтем ~ өтеу) would merge them. The cost of leaving it is a few repeated concepts, not errors, so I rank it low.

**P5. Keep everything else.** writer_v3, critic_v2 (1 wrong reject in 45, against 37 clear errors caught), medium effort, the 0.21 threshold (the only example in the 0.21–0.22 gap is a true near-copy), and the name_term check (9 rejects, a few of them false positives).

**P6. Before the final build:** add the cross-run near-duplicate check (step 4) to the build step that merges runs. None were found between the three runs (max Jaccard 0.255), so it is a safeguard, not a fix.

Not done, as the brief says: batch-02 is not in `exclude_runs`, and batch-03 has not started.

## 10. Decisions after this review (2026-12-20)

Approved: P1 (fix the excerpt choice and drop the affected examples) and P4 (fold the same-concept terms); batch-02 added to `exclude_runs`. No mining and no batch-03. Done, with no LLM calls:

1. **Whole-term matching.** A new `common.full_term_in_text()` requires every word of the term (3+ letters, hyphenated words split, conjunctions such as «мен» left out). A word is found when a text stem starts with it, or the stemmer cut the text stem at most 2 letters shorter. It may also be the start of a text word with its final consonant alternating (рейтинк ~ рейтинг-, белк ~ белгі) or a verbal noun's final vowel dropped (орналастыру ~ орналастырылатын). A short text word that is only a prefix of the term's word does not count («қаржы» is not «қаржыландыру»). The loose `term_in_text()` stays for the task checks, where the writer may inflect the term.
   - `excerpt()` cuts around the first sentence with the whole term. It falls back to the half-match only when no sentence has the whole term, which can happen only in a supporting passage.
   - `mine_terms.check_term()` marks a mined term «not in passage» unless the passage holds the whole term.
   - `term_queue.py` drops a term whose own passage has no sentence with the whole term. 6 of the remaining mined terms go.
   - `leak_check.py` flags an example whose shown excerpt lacks the whole term («excerpt lacks the term»), and `leak.md` counts these flags and the excluded-name flags.
   - Tests: the matching rules (10 cases), the excerpt of a definitions article, the miner check, the queue drop, the concept groups and the leak flag.
2. **Dropped examples.** Rerunning `leak_check.py` on the three runs flags **82** examples for a mis-cut excerpt: pilot-01 1, batch-01 40 (a 41st was already flagged for an excluded name), batch-02 41. These are the 81 of §3 plus `d1.eurasia_insurance_fs_2024.p00041.23eeef.t2.explain_in_context`. That term is «сақтандыру төлемі», and its excerpt has «сақтандыру өтемақыларын төлеудің» but not «төлем». The earlier prefix test had passed it, and the whole-term rule does not.
3. **Same-concept terms.** `terms.same_concept` in `config.yaml` lists two groups: «базистік пункт» / «базистік тармақ», and 11 forms of «кепілдік берілген өтем». Dedup keeps one term per group, and a group's term used in an earlier run excludes the other forms. The batch-02 examples on these terms stay: they had no near-duplicates at example level (§3).
4. **`exclude_runs: [pilot-01, batch-01, batch-02]`.**

**Clean examples now: 1,559** (pilot-01 166, batch-01 613, batch-02 780). **Terms left: 591**: banking 186, accounting_ifrs 154, corporate_finance_risk 84, public_finance_tax 79, capital_markets 62, insurance 16, monetary_macro 5, pensions_social 5. Reaching about 2,500 needs about 940 more examples: about 335 terms at 2.80 per term, with a cap of about $7.50 (§9 P2).
