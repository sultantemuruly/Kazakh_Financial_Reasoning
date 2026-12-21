# Review: batch-03

The third and last planned batch of dataset1, run on 2026-12-21 with the setup agreed in `review/batch-02.md` §10: prompts `writer_v3` and `critic_v2`, the models and the writer's reasoning effort (medium) from `config.yaml`, leak threshold 0.21, the `excluded_names` filter, the whole-term excerpt rules and the «excerpt lacks the term» flag, the term rejects, `terms.same_concept`, 3 tasks per term with the agreed task shares and forms, and `exclude_runs: [pilot-01, batch-01, batch-02]`. Before the batch, one targeted mining run (`mine-03`) added terms for monetary_macro (batch-02's P3). The run folders (`runs/mine-03/`, `runs/batch-03/`) stay on the build machine (gitignored). Every figure below comes from their `mined_terms.jsonl`, `queue_stats.json`, `summary.md`, `leak.md` and `llm_calls.jsonl`, or from scripts run over them. batch-03 is **not** added to `exclude_runs`, and the final build has not been started.

Reviewer: Claude (coding agent), 2026-12-21.

**In short.** All 335 queued terms were processed within the cap: **961 accepted, 960 clean** after the leak check. dataset1 now has **2,519 clean examples**, just above the target of about 2,500. Spend was $6.85 (mining $0.03, batch $6.82), and the key has $4.11 left. The excerpt fix did what it was meant to do: the critic now rejects 7.7% of excerpt tasks, down from batch-02's 11.4% and back to batch-01's level, and no reject rests on an excerpt without the term. Every field is inside the 8–25% band, but pensions_social sits exactly at the edge (8.0%), because the pool has no more pensions_social terms. No code, prompt, threshold or config value changed.

## 1. Changes since batch-02

- The decisions of `review/batch-02.md` §10, committed in e048fa8 before this batch: whole-term matching (`common.full_term_in_text()`) in `excerpt()`, the miner's check and the queue's own-passage check; the «excerpt lacks the term» leak flag; the `terms.same_concept` groups; `exclude_runs: [pilot-01, batch-01, batch-02]`; the 82 examples on mis-cut excerpts dropped.
- Nothing changed for batch-03 itself: no prompt, threshold, check, config value or code. mine-03 used the existing `--sources` option and the skip of already-mined passages, as the brief expected.

## 2. The term list

### mine-03

Dry run, then the paid run on unmined passages of `nbk_fsr_2025` and `nbk_ar_2025`: 125 passages (the run skipped the 550 passages earlier mine runs had already mined; 16 to 109 per source), 125 miner calls, **$0.0279** (cap $0.25).

- Terms returned: 565; kept 558 (7 not in the passage under the whole-term rule).
- Kept per field, before dedup: banking 205, monetary_macro 153, capital_markets 70, corporate_finance_risk 55, public_finance_tax 48, accounting_ifrs 21, pensions_social 6.
- After the same rejects, stem and root dedup, same-concept groups, document cap, `exclude_runs`, the excluded-names filter and the whole-term check as every other term, **mine-03 adds 180 terms** to the list (591 → 771). I measured this by building the term list with and without the mine-03 rows; without them it gives exactly batch-02's 591.

| field | left before mine-03 | left after mine-03 | gain |
|---|---:|---:|---:|
| banking | 186 | 255 | +69 |
| insurance | 16 | 16 | 0 |
| capital_markets | 62 | 83 | +21 |
| monetary_macro | 5 | 57 | **+52** |
| public_finance_tax | 79 | 98 | +19 |
| pensions_social | 5 | 6 | +1 |
| accounting_ifrs | 154 | 159 | +5 |
| corporate_finance_risk | 84 | 97 | +13 |
| **total** | **591** | **771** | **+180** |

monetary_macro gained 52 terms, which is what the brief wanted. Insurance gains nothing, because NBK reports name few insurance terms that are not already used.

### The batch-03 queue

`term_queue.py --run batch-03 --terms 335`: 335 terms. Task types: distinguish 302, name_term 201, explain_in_context 251, passage_question 151, define 100 (1,005 tasks, exactly the target shares).

**Check against the brief.** Round-robin takes **all 16 insurance and all 6 pensions_social terms**. monetary_macro gets 52 of its 57, the same as each large field, not "every remaining" term as the brief expected. That is because mine-03 lifted it from 5 to 57. The other five fields get 52 or 53 each. The per-source cap (20% of 335 = 67) is reached by `nbk_fsr_2025` with exactly 67 terms; the next largest are `nbk_ar_2025` 40 and `tax_code_2026` 34. Before the paid run I checked this against the brief and went ahead, since the intent (thin fields used up, monetary_macro well above the minimum) holds.

**Terms with no excerpt task.** None. Since the batch-02 fix, `term_queue.py` drops a term whose own passage has no sentence with the whole term, so no queued term needs its excerpt tasks taken away. This time the rule dropped **8 mined terms** from the list before the queue was picked. The leak check confirms the result: 0 of 371 excerpt examples lack the term (§4).

Processed terms per field, legal / mined (all 335 processed; the run ended with «queue finished»):

| field | legal | mined | total |
|---|---:|---:|---:|
| banking | 17 | 36 | 53 |
| insurance | 3 | 13 | 16 |
| capital_markets | 25 | 27 | 52 |
| monetary_macro | 0 | 52 | 52 |
| public_finance_tax | 34 | 18 | 52 |
| pensions_social | 5 | 1 | 6 |
| accounting_ifrs | 0 | 52 | 52 |
| corporate_finance_risk | 0 | 52 | 52 |
| **total** | 84 | 251 | **335** |

**Terms left after batch-03** (if batch-03 is added to `exclude_runs`): **436**. banking 202, accounting_ifrs 107, public_finance_tax 46, corporate_finance_risk 45, capital_markets 31, monetary_macro 5, **insurance 0**, **pensions_social 0**.

One term, «міндетті медициналық сақтандыру жарналары», has no accepted example: the critic rejected all three tasks (§3).

## 3. Tasks

| | count |
|---|---:|
| Tasks written (335 terms × 3) | 1,005 |
| Rejected by code checks | 9 |
| Rejected by the critic | **35** (32 WRONG_ANSWER, 2 NOT_SUPPORTED, 1 WRONG_TERM) |
| Near-duplicates (within the run) | 0 |
| **Accepted** | **961** (2.87 per term) |
| Flagged by the leak check (§4) | 1 |
| **Clean** | **960** (2.87 per term) |
| Near-duplicates of pilot-01, batch-01 or batch-02 examples (step 4) | **0** |

**Code rejects:** name_term giveaway 7, distinguish second term not in the question 2. As in earlier batches, most name_term giveaways come from a shared head word or prefix rather than a real giveaway: «банктік шот» (the question says «банктегі», R5 in §6), «құжатсыз бағалы қағаз» («қағазға»), «үлестік тұрғын үй құрылысы» («үй», «Құрылыс»), «қосылған құн салығы» and «кейінге қалдырылған табыс салығы» («салық», «салықтық»), «қайта бағалау» («бағаға»). One is a real giveaway: the question for «мүлікті сенімгерлік басқаруды құру туралы акт» says «Сенімгерлік басқарушы … мүлікті басқаруға». The two distinguish rejects are real: the question names only one of the two terms.

**Critic rejects by task type:** explain_in_context 16, passage_question 15, distinguish 3, define 1. By form, the most are explain_in_context *role* (7) and passage_question *consequence* (7). That is 3.5% of the tasks sent to the critic (batch-02 5.2%, batch-01 3.4%).

**Did the excerpt fix lower critic rejects on excerpt tasks?** Yes. Counted from each run's `examples.jsonl` and `rejected.jsonl`:

| run | excerpt tasks sent to the critic | critic rejects | rate | other tasks: rate |
|---|---:|---:|---:|---:|
| batch-01 | 276 | 20 | 7.2% | 0.7% |
| batch-02 | 352 | 40 | **11.4%** | 1.0% |
| batch-03 | 402 | 31 | **7.7%** | 0.7% |

In batch-02, 18 of the 40 rested on an excerpt without the term. In batch-03, none do: every excerpt holds the whole term. (batch-02's review gave the split as explain_in_context 27 / passage_question 13. Its `rejected.jsonl` as it stands now gives 29 / 11. The total of 40 is the same.)

**I read all 35 critic rejects** (C-numbers are positions in `rejected.jsonl`):

- **I agree with 15 as clear errors.** Reversed roles or causation: a social insurance participant described as the payer when the law says the person *for whom* contributions are paid (C3, R1); the fall in market activity given as the *result* of the widening spread when the excerpt gives it as the cause (C7, R2). Real GDP growth defined as «инфляцияны есепке алмағандағы», the opposite of its meaning (C20, R3). The board of directors deciding ordinary dividends, when the excerpt names the general meeting (C30). A non-resident trustee called a «foreign citizen» (C35, residence is not citizenship). Deposits «protected by the state», when the excerpt names the Fund (C36). Any deposit called a bank account (C41). «Only» banks rated BBB- or higher, when the excerpt says the main part of the funds (C42). Also: the management board where the excerpt names the board of directors (C5); «корпоративтік шот» read as the Fund's social media account (C11); a sharp rise in yuan pairs where the excerpt says the mix changed «шамалы» (C12); pension withdrawals said to go mainly to housing purchases, when the excerpt says 37% went to Otbasy deposits (C18); the share of investment read as the share of growth (C24); uncertainty «increased» where the excerpt says it «remained high» (C32); spending said to fall more than income, a claim the excerpt does not make (C37).
- **17 are strict but defensible.** The answer adds a purpose, reason or consequence that the excerpt does not state. The addition is usually plausible general knowledge, but the task asks what *the text* says. Examples: the board created a risk-manager post «to improve management» (C38, C39); the official exchange rate «must» be used for tax conversions (C16, true under the Tax Code, but not in the excerpt); large enterprises have «thousands of jobs» (C25); «бас ұйым» identifies «the main decision maker in the financial market» (C28). The others are C0, C2, C4, C6, C13, C17, C19, C21, C22, C23, C29 and C31. Most are on *role*, *why* and *consequence* forms over excerpts that only list facts (a board's decisions, a definitions article). The question invites a reason the text does not give. See §9.
- **1 I disagree with: C8** (R4 in §6), a distinguish task on «міндетті медициналық сақтандыру жарналары» vs «… аударымдары». The answer (the employee's 2% withheld from salary is a *жарна*, the employer's own payment an *аударым*) matches how the law on compulsory social health insurance uses the two words. The critic followed a KDIF financial statement line that lists a 2% «жарналар» among the Fund's own staff costs, which is looser usage.
- **2 are unclear: C9 and C10**, on the same term and excerpt. Both answers say the 2% is withheld from employees' pay. That fits the law but not the excerpt, which presents it as the Fund's own expense. Since the tasks ask about the excerpt, the rejects are defensible.

None is a style rejection. The critic was wrong in 1 of 35, about the same as batch-02 (1 of 45).

### Accepted per task type and field

| task_type | accepted | share | target |
|---|---:|---:|---:|
| distinguish | 297 | 31% | 30% |
| name_term | 194 | 20% | 20% |
| explain_in_context | 235 | 24% | 25% |
| passage_question | 136 | 14% | 15% |
| define | 99 | 10% | 10% |

Accepted per field: banking 150, capital_markets 151, monetary_macro 150, public_finance_tax 149, accounting_ifrs 153, corporate_finance_risk 147 (15–16% each), insurance 45 (5%), pensions_social 16 (2%). Insurance and pensions_social are small in this batch because only 16 and 6 such terms were left. Their overall shares are in §8.

**Variety of wording.** The assigned forms are followed: distinguish situation 150, difference 75, contrast 72; name_term which_term 50, what_called 49, name_it 48, scenario 47; explain_in_context means 61, explain 61, sense 58, role 55; passage_question why 57, relation 41, consequence 38; define 24–25 each. «… айырмашылығы неде?» appears in 17 of 297 distinguish questions. The most common two-word opening of a distinguish question appears 6 times. name_term questions ending «қалай аталады?»: 76 of 194 (39%, batch-02 41%). name_term answers opening «Бұл –» 51 and «Бұл жағдайда сөз» 35 of 194. explain_in_context questions still mostly start «Осы үзінді…» (215 of 235), and 42 contain «нені білдіреді». These are close to batch-02's figures, so the wording has not drifted.

Mean example length: 109.3 words (108.6 for the clean examples). About 284,000 training tokens (chars / 3). Warnings: «қайтарым» (an avoided calque, style guide §3.4) in 2 questions and 2 answers, and 2 case suffixes on a bare number («0-ден», «4-тен»; both are correct forms, §3.3 table).

**Cross-run duplicates (step 4).** I checked batch-03's 960 clean examples against the 1,559 clean examples of pilot-01, batch-01 and batch-02 with generate.py's rule (char 6-gram Jaccard of question + answer, excerpt removed, ≥ `dedup_jaccard` 0.60). **No pair reaches 0.60**: max 0.314, 95th percentile 0.197, median 0.122. The highest pair is two distinguish tasks on different VTB terms from neighbouring passages. Nothing is dropped.

## 4. The leak check

- 961 examples checked, **1 flagged**: `d1.law_securities_market.p00008.0533aa.t1.distinguish` («орталық контрагент» vs «орталық депозитарий»). It shares two word 8-grams with `A.kase_ar_2025.kk.p00027.c1`: «сатушы үшін сатып алушы, ал сатып алушы үшін сатушы». That is the standard description of a central counterparty, so the example did not copy the item. But the Track A item asks for the name of exactly that role, with «Орталық контрагент» as the key, so the example teaches the tested definition in the item's own words. **Dropping it is right.**
- **Excluded-name flags: 0.** The queue filter dropped 68 terms whose own passage names an excluded organisation.
- **«Excerpt lacks the term» flags: 0** of 371 examples with an excerpt.
- Shared word 8-grams with Track A or Track B: 1 example (above). 13-gram share in a blocklisted document: max **0.021** (limit 0.10).
- Jaccard of question + answer: median 0.063, 95th percentile 0.113, max **0.210** (0.2098, just under the threshold, so not flagged); the next highest is 0.199. Excerpt against Track A contexts (371 examples): median 0.036, max 0.084.
- **My reading of the 0.2098 example**, `d1.air_astana_fs_h1_2026.p00023.2b477b.t1.distinguish`: it asks whether tax payable in later years because of book-tax differences is current or deferred income tax. Its closest item, `A.halyk_ar_2023.kk.p00322.c1`, asks for the name of tax amounts from temporary differences, with «Кейінге қалдырылған салық активтері мен міндеттемелері» as the key and current income tax as a distractor. It is the same concept and the same contrast, in different words, and the answer gives the standard IFRS meaning. It is a borderline case, not a copy. The threshold is fixed for this batch, so it stays. I note it in case you want to drop it by hand in the final build.
- **Calibration recheck.** The rewordings still score 0.223–0.458. `--calibrate` again proposes 0.22, but the examples near the gap (0.2098 here, and batch-02's 0.221 true near-copy) argue for keeping **0.21**.
- Term overlap (reported only): 22 of 334 terms with examples match a Track A `key_terms_kk` entry (for example «базалық инфляция», «кросс-дефолт», «күтілетін кредиттік зияндар», «тиімді пайыздық мөлшерлеме», «қайталама нарық», «әділ құн»), and 20 of 145 Track A items have a matching term. Some matches are loose («кірістер» ~ «кірістілік»).

## 5. Spend

| | $ |
|---|---:|
| mine-03 (125 miner calls) | 0.0279 |
| batch-03 writer | 6.5512 |
| batch-03 critic | 0.2663 |
| **Total** | **6.8454** (the key's usage moved by $6.845, from $46.05 to $52.89) |
| batch-03 per term | 0.0204 |
| batch-03 per accepted example | 0.0071 |
| batch-03 per clean example | 0.0071 |

Per term is down from batch-02's $0.0219: the writer's output averaged 2,742 tokens a call (2,040 of them reasoning), against 2,990 in batch-02. The dry run had estimated $7.28.

**Balance: limit $57, usage $52.89, $4.11 left.** The key limit was $57 when I first read it before the batch, with $10.92 left, above the brief's $8 stop line.

## 6. Examples

Excerpts are cut to their first 25 words, as in earlier reviews. A1–A15 are drawn from the §7 sample.

### Accepted: three per task type

**A1.** `d1.bcc_ar_2024.p00073.b6f55b.t1.distinguish` — term «өмірді сақтандыру», second term «жазатайым оқиғалардан сақтандыру», form situation, insurance, mined

> **user:** Клиент өзі қайтыс болған жағдайда кез келген себеппен немесе белгілі бір жасқа толғанда отбасына ақша төленетін полис сатып алды. Бұл жағдайда полисті жазатайым оқиғалардан сақтандыру деу керек пе, әлде өмірді сақтандыру ма?
>
> **assistant:** Бұл – өмірді сақтандыру, себебі ол адамның өмірінің соңына дейін немесе белгілі бір жасқа жеткенше қорғайды және өлімнің кез келген себебін қамтиды. Жазатайым оқиғалардан сақтандыру тек кенеттен болған оқиға салдарынан жарақат алу немесе қайтыс болу жағдайында ғана төлем жасайды, сондықтан бұл жағдайға сәйкес келмейді.

**A2.** `d1.nbk_fsr_2025.p00085.9a0f64.t1.distinguish` — term «көші-қон сальдосы», second term «табиғи өсім», form situation, monetary_macro, mined

> **user:** Бір жыл ішінде қалаға 12 мың адам көшіп келіп, 4 мың адам басқа өңірге қоныс аударды. Осы келіп-кеткен халық санының арасындағы 8 мың адамға тең айырманы көші-қон сальдосы деу керек пе, әлде табиғи өсім бе?
>
> **assistant:** Бұл айырма – көші-қон сальдосы, себебі ол белгілі бір аумаққа көшіп келгендер мен одан көшіп кеткендер санының айырмасын көрсетеді. Табиғи өсім – туғандар мен қайтыс болғандар санының арасындағы айырма, сондықтан бұл жағдайда ол қаладағы жаңа туған нәрестелер мен қайтыс болған адамдардың статистикасына ғана қатысты болады.

**A3.** `d1.tax_code_2026.p00421.c4e424.t1.distinguish` — term «пайда салығы», second term «корпоративтік табыс салығы», form situation, public_finance_tax, legal_definition

> **user:** Қазақстандық компания шетелдегі филиалы арқылы сол елдің заңнамасына сәйкес өзінің тапқан кірісінен мемлекетке салық төледі. Бұл төлемді пайда салығы деу керек пе, әлде корпоративтік табыс салығы ма?
>
> **assistant:** Бұл жағдайда төленген сома – пайда салығы, себебі ол шет мемлекеттің заңнамасы бойынша төленетін, Қазақстандағы табыс салығына балама салық. Корпоративтік табыс салығы – Қазақстан Республикасының аумағында заңды тұлғалардың кірісінен алынатын ішкі салық, сондықтан бұл термин шетелде төленген салыққа тікелей қолданылмайды.

**A4.** `d1.kdif_fs_2023.p00066.aa53f4.t2.name_term` — term «елеулі ықпал», form what_called, accounting_ifrs, mined

> **user:** Инвестордың басқа ұйымның қаржылық және операциялық саясаты туралы шешімдер қабылдауға қатысу құқығы бар, бірақ ол бұл процесті толық бақылай алмайтын жағдай қалай аталады?
>
> **assistant:** Елеулі ықпал – инвесторға компанияны толық бақылауға алмай-ақ оның басқару процесіне қатысуға мүмкіндік беретін құқық. Бұл әдетте инвестор ұйымның дауыс беретін акцияларының жиырма немесе одан да көп пайызына иелік еткен кезде туындайды.

**A5.** `d1.khc_ar_2025.p00124.661aaf.t2.name_term` — term «ішкі капиталдың жеткіліктілігін бағалау», form what_called, corporate_finance_risk, mined

> **user:** Ұйымның өзіне тән барлық тәуекелдерін сандық түрде есептеп, оларды жабуға меншікті қаржы ресурстарының жететін не жетпейтінін талдау процесі қаржыда қалай аталады?
>
> **assistant:** Бұл ішкі капиталдың жеткіліктілігін бағалау деп аталады. Мұндай процесс барысында компания ықтимал шығындарды жабу үшін қолындағы бар ресурстардың нақты тәуекелдер деңгейіне сәйкестігін тексереді.

**A6.** `d1.baiterek_ar_2024.p00317.85865f.t2.name_term` — term «әлеуметтік облигациялар», form name_it, capital_markets, mined

> **user:** Тек қоғамдық мәселелерді шешуге және халықты қолдау жобаларын қаржыландыру үшін шығарылатын мақсатты қарыздық бағалы қағаздарды білдіретін терминді атап беріңізші.
>
> **assistant:** Бұл – әлеуметтік облигациялар. Олар эмитентке тұрғын үй, білім беру, денсаулық сақтау немесе жұмыспен қамту сияқты нақты қоғамдық маңызы бар мақсаттарды іске асыру үшін нарықтан қарыз қаражатын тартуға мүмкіндік береді.

**A7.** `d1.nbk_fsr_2025.p00054.d0d1e5.t2.explain_in_context` — term «борыштық қаржыландыру», form explain, corporate_finance_risk, mined

> **user:** Мәтін үзіндісі: «2025 жылы қарыздарды өтеудің едәуір көлеміне байланысты бюджетті борыштық қаржыландыруға деген жалпы қажеттілік өсті. Қаржы министрлігі теңгедегі облигациялар арқылы 6,03 трлн теңге және еурооблигациялар арқылы …» *(excerpt from `nbk_fsr_2025.kk.p00054`, 123 words, shortened here)*
>
> Осы үзіндідегі «борыштық қаржыландыру» терминін мәтінге сүйене отырып түсіндіріп беріңізші.
>
> **assistant:** Мұнда борыштық қаржыландыру – мемлекеттік бюджеттің шығыстарын жабу үшін инвесторлардан қарыз қаражатын тарту процесі. Мәтінге сәйкес, Қаржы министрлігі бұл мақсатта ішкі және сыртқы нарықтарда құнды қағаздар, яғни облигациялар шығарып, қаржыландыруды жүзеге асырған. Бұл тартылған қаражат бюджеттің қажеттіліктерін және бұрынғы қарыздарды өтеуді қамтамасыз етеді.

**A8.** `d1.samruk_kazyna_ar_2025.p00056.9c9ea7.t3.explain_in_context` — term «инвестициялық шешім», form explain, corporate_finance_risk, mined

> **user:** Мәтін үзіндісі: «ҚМГ ел экономикасы үшін елеулі мультипликативтік әсерге ие мұнай-газ химиясы бағытын дамытуды жалғастыруда. Атырау облысындағы арнайы экономикалық аймақта жылдық қуаты 1,25 млн тонна полиэтилен зауытының …» *(excerpt from `samruk_kazyna_ar_2025.kk.p00056`, 133 words, shortened here)*
>
> Осы үзіндідегі «инвестициялық шешім» ұғымын түсіндіріп беріңізші.
>
> **assistant:** Мұнда инвестициялық шешім – компанияның магистральдық құбырлар салу жобасына нақты қаражат бөліп, оны іске асыруды бастау туралы түпкілікті келісімі. Мәтінге сүйенсек, бұл жобаның дайындық кезеңінен тікелей жүзеге асыру кезеңіне көшуіне негіз болған маңызды қадамды білдіреді.

**A9.** `d1.nbk_ar_2025.p00006.4bb723.t2.explain_in_context` — term «қаржы жүйесінің тұрақтылығы», form sense, monetary_macro, mined

> **user:** Мәтін үзіндісі: «Ұлттық Банк – Қазақстанның екі деңгейлі банк жүйесінің жоғары деңгейін білдіретін елдің орталық банкі. Оның қызметі Конституциямен және «Қазақстан Республикасының Ұлттық Банкі туралы» Заңмен, Қазақстан …» *(excerpt from `nbk_ar_2025.kk.p00006`, 126 words, shortened here)*
>
> Осы үзіндіде «қаржы жүйесінің тұрақтылығы» қандай мағынада қолданылған?
>
> **assistant:** Мұнда қаржы жүйесінің тұрақтылығы – банктердің, қаржы ұйымдары мен нарықтардың іркіліссіз, сенімді әрі қалыпты жұмыс істеу жағдайы. Мәтін бойынша бұл ұғым Ұлттық Банктің басты мақсаты саналатын инфляцияны тежеуге қол жеткізу үшін орындалатын маңызды қосалқы міндеттердің бірін білдіреді.

**A10.** `d1.nbk_fsr_2025.p00158.ca3818.t2.passage_question` — term «пассив», form why, accounting_ifrs, mined

> **user:** Мәтін үзіндісі: «Міндеттемелерді тиімді басқару қаржылық тұрақтылық үшін өте маңызды. Активтер мен пассивтердің мерзімділігін теңгерімді трансформациялауды қамтамасыз ету – банк жүйесінің негізгі функциясы. Экономиканы тұрақты кредиттеуді қолдау …» *(excerpt from `nbk_fsr_2025.kk.p00158`, 121 words, shortened here)*
>
> Неліктен үзіндіде айтылған депозиттер мен капитал банк балансының пассив бөлігін құрайды?
>
> **assistant:** Пассив ұғымы ұйымның қаражатты қайдан алғанын, яғни оның барлық міндеттемелері мен меншікті капиталын білдіреді. Депозиттер банк үшін клиенттерден уақытша тартылған қарыз қаражаты болып табылады, ал капитал құрылтайшылардың салған үлесін көрсетеді, сондықтан олардың екеуі де банктің қорландыру көзі ретінде пассивте көрсетіледі.

**A11.** `d1.air_astana_ar_2025.p00484.688dad.t2.passage_question` — term «ақша ағындары», form relation, accounting_ifrs, mined

> **user:** Мәтін үзіндісі: «негізгі сома мен пайыздардың төлемі ғана болып-болмағанын бағалау Бұл бағалау процесі мақсаттарында «негізгі сома» бастапқы танылуы кезінде қаржылық активтің әділ құны болып белгіленеді. «Пайыздар» уақытша …» *(excerpt from `air_astana_ar_2025.kk.p00484`, 141 words, shortened here)*
>
> Осы үзіндіде қаржылық активтің негізгі сомасы мен пайыздары ұғымдары келісімшартта қарастырылған ақша ағындарымен қалай байланысады?
>
> **assistant:** Үзінді бойынша, қаржылық активтің келісімшарттық талаптарына сәйкес келетін ақша ағындары тек негізгі сома мен оның өтелмеген бөлігіне есептелген пайыздардың төлемдерінен ғана құралуы тиіс. Бұл байланыс төлемдердің тек ақшаның уақытша құнын, тәуекелдерді және пайда маржасын өтейтіндей болуын қамтамасыз етіп, активтен түсетін нақты қаражаттың сипатын анықтау үшін қолданылады.

**A12.** `d1.kdif_ar_2023.p00061.1973a3.t3.passage_question` — term «эталондық қоржын», form relation, capital_markets, mined

> **user:** Мәтін үзіндісі: «Активтерді бағалы қағаздар нарығының кәсіби қатысушылары болып табылатын жеке сенімгерлік басқарушы компаниялардың басқаруымен бәсекелестік ортаға беру үшін тиісті нормативтік құжаттарға өзгерістер бекітілді, сондай-ақ Директорлар кеңесі …» *(excerpt from `kdif_ar_2023.kk.p00061`, 147 words, shortened here)*
>
> Мәтінге сәйкес, қор активтерін жеке басқарушыларға беру мен эталондық қоржынды әзірлеу арасында қандай байланыс бар?
>
> **assistant:** Қор өз активтерін жеке сенімгерлік басқарушыларға берген кезде, олардың жұмыс нәтижесін бағалайтын нақты өлшем керек. Эталондық қоржын осындай өлшем қызметін атқарады. Сондықтан Қор активтерді басқаруға бермес бұрын, алдымен эталонды әзірлеп, оны ресми іске қосуды міндетті шарт ретінде белгілеген.

**A13.** `d1.kegoc_fs_2023.p00082.e7bae3.t3.define` — term «қайталама орналастыру», form simple, capital_markets, mined

> **user:** Қаржы нарығындағы қайталама орналастыру терминін қарапайым сөзбен түсіндіріп беріңізші.
>
> **assistant:** Қайталама орналастыру – акциялары биржада бұрыннан сатылып жүрген компанияның жаңа акцияларды қосымша шығарып, инвесторларға ұсынуы. Бұл рәсім компанияға бизнесті одан әрі дамытуға немесе басқа да мақсаттарға қажетті қосымша қаражат тартуға көмектеседі.

**A14.** `d1.eurasia_insurance_fs_2024.p00066.b439cb.t3.define` — term «есепті күннен кейінгі оқиғалар», form what_is, accounting_ifrs, mined

> **user:** Халықаралық қаржылық есептілік стандарттарында есепті күннен кейінгі оқиғалар деген не?
>
> **assistant:** Есепті күннен кейінгі оқиғалар – ұйымның есепті кезеңі аяқталған күн мен қаржылық есептілік жариялауға бекітілген күн аралығында орын алатын маңызды жағдайлар. Олар есепті күнге дейін болған шарттарды растайтындықтан түзетуді талап ететін оқиғалар, сондай-ақ есепті күннен кейін пайда болғандықтан тек ескертпелерде ашып көрсетілетін оқиғалар болып екіге бөлінеді.

**A15.** `d1.air_astana_fs_h1_2026.p00023.b6928b.t3.define` — term «уақытша айырмашылықтар», form purpose, accounting_ifrs, mined

> **user:** Қаржыда уақытша айырмашылықтар деген не және ол көрсеткіш қандай мақсатта қолданылады?
>
> **assistant:** Уақытша айырмашылықтар – бұл актив немесе міндеттеменің бухгалтерлік баланста көрсетілген құны мен салық салу мақсатында есептелген сомасы арасындағы айырма. Олар компанияның болашақта төлейтін немесе үнемдейтін кейінге қалдырылған табыс салығын дәл анықтау үшін қажет. Бұл ұғым ұйымның нақты салықтық міндеттемелерін қаржылық есептілікте дұрыс көрсету мақсатында қолданылады.

### Rejected (four by the critic, one by code)

R1–R3 are critic rejects I agree with: a reversed role, a reversed cause, and real GDP defined backwards. R4 is the one critic reject I disagree with (§3). R5 is a code reject (name_term giveaway) that I count as a false positive: «банк» matched inside «банктегі».

**R1.** `d1.social_code.p00011.88e426.t2.explain_in_context` — term «міндетті әлеуметтік сақтандыру жүйесіне қатысушы», form means, pensions_social, legal_definition — critic WRONG_ANSWER: The answer says the participant is the person who makes the contributions (жасап тұратын), but the excerpt defines the participant as the person for whom contributions are paid (өзі үшін әлеуметтік аударымдар төленетін), so the payer and recipient are reversed.

> **user:** Мәтін үзіндісі: «110) мүгедектігі бар бала – тыныс-тіршілігінің шектелуіне және әлеуметтік жағынан қорғау қажеттігіне алып келетін, ауруларға, мертігулерге (жаралануға, жарақаттарға, контузияларға), олардың зардаптарына, бұзылуына байланысты организм функциялары …» *(excerpt from `social_code.kk.p00011`, 154 words, shortened here)*
>
> Осы үзіндіде «міндетті әлеуметтік сақтандыру жүйесіне қатысушы» қандай мағынада қолданылған?
>
> **assistant:** Мәтінге сәйкес, бұл ұғым жұмыс берушісі немесе өзі арнайы аударымдар жасап тұратын жеке тұлғаны білдіреді. Егер адамның өмірінде кодексте көрсетілген қауіп-қатерлер, мәселен ауру немесе жұмыссыздық туындаса, осы мәртебе арқылы ол тиісті әлеуметтік төлемдерге қол жеткізе алады. Яғни, бұл жүйедегі қаржылық қорғанысты пайдаланушы негізгі тұлға.

**R2.** `d1.nbk_fsr_2025.p00068.e9c221.t3.passage_question` — term «спрэд», form consequence, capital_markets, mined — critic WRONG_ANSWER: The excerpt says the decline in market participants' activity caused the dynamic, but the answer reverses this and claims the spread instability caused the drop in activity.

> **user:** Мәтін үзіндісі: «Бұл ретте қисық пішіні салыстырмалы түрде көлбеу болып қалды, бұл мөлшерлемелердіың қысқа мерзімді және ұзақ мерзімді динамикасы бойынша теңгерімді күтулердің сақталғанын көрсетті. Негізгі өзгеріс кірістілік …» *(excerpt from `nbk_fsr_2025.kk.p00068`, 141 words, shortened here)*
>
> Мәтінде айтылғандай, қысқа және ұзақ мерзімді бағалы қағаздар арасындағы теріс спрэдтің кеңеюі нарық қатысушыларының әрекетіне қандай салдар әкелді?
>
> **assistant:** Теріс спрэдтің кеңеюі қысқа мерзімді құралдардың кірістілігі ұзақ мерзімді қағаздардан асып түскенін, яғни қалыпты нарық жағдайының бұзылғанын білдіреді. Осы тұрақсыздықтың салдарынан нарық қатысушыларының бастапқы және қайталама сауда-саттықтағы белсенділігі төмендеп кетті. Нәтижесінде нарықта тек шектеулі институционалдық инвесторлар ғана өз позицияларын сақтап қалды.

**R3.** `d1.nbk_fsr_2025.p00139.86300b.t3.passage_question` — term «нақты ЖІӨ өсуі», form why, monetary_macro, mined — critic WRONG_TERM: The answer describes real GDP growth as measured 'инфляцияны есепке алмағандағы', which is the opposite of its meaning (adjusted for inflation), although the excerpt's 5.1% to 4.6% decline is correctly cited.

> **user:** Мәтін үзіндісі: «Бұл талдаудың мақсаты Қазақстанның банк секторының нақты болжамды құруда емес, гипотетикалық қолайсыз макроэкономикалық жағдайларға тұрақтылығын бағалау болып табылады. Осыған байланысты модельдеу нәтижелері аналитикалық сипатта болады. …» *(excerpt from `nbk_fsr_2025.kk.p00139`, 138 words, shortened here)*
>
> Неге үзіндіде экономикалық белсенділіктің баяулауы дәл осы нақты ЖІӨ өсуі көрсеткішінің 5,1%-дан 4,6%-ға төмендеуі арқылы сипатталады?
>
> **assistant:** Өйткені нақты ЖІӨ өсуі инфляцияны есепке алмағандағы тауарлар мен қызметтерді өндірудің нақты көлемін білдіреді. Егер бұл көрсеткіш төмендесе, елдегі нақты өндіріс пен қызмет көрсету қарқыны азайып жатыр деген сөз. Сондықтан банк секторының тұрақтылығын тексеруге арналған модельде экономиканың шын мәнінде баяулауын көрсететін негізгі фактор ретінде осы ұғым қолданылады.

**R4.** `d1.kdif_fs_2023.p00046.0b1d81.t1.distinguish` — term «міндетті медициналық сақтандыру жарналары», second term «міндетті медициналық сақтандыру аударымдары», form situation, insurance, mined — critic WRONG_ANSWER: Excerpt 1 records the employer's own 2% medical insurance payment as міндетті медициналық сақтандыру жарналары, so the answer's assignment of the employer's payment to аударымдар conflicts with the excerpt's usage.

> **user:** Жұмыс беруші қызметкердің жалақысын есептеу кезінде медициналық сақтандыру қорына өз қаражатынан белгілі бір сома төлейді, сондай-ақ қызметкердің табысынан 2% ұстап қалады. Бұл төлемдердің қайсысын міндетті медициналық сақтандыру жарналары, ал қайсысын міндетті медициналық сақтандыру аударымдары деп атау керек?
>
> **assistant:** Қызметкердің табысынан ұсталған 2% төлем – міндетті медициналық сақтандыру жарналары, себебі оны қызметкер өз айлығынан төлейді. Ал жұмыс берушінің өз қаражатынан төлеген сомасы міндетті медициналық сақтандыру аударымдарына жатады, өйткені бұл жұмыс берушінің тікелей міндеттемесі саналады және ол қызметкердің жалақысынан шегерілмейді.

**R5.** `d1.law_payments.p00003.6768f9.t2.name_term` — term «банктік шот», form name_it, banking, legal_definition — code check: name_term: the question contains the term

> **user:** Клиенттің банктегі қаражатының қозғалысын есепке алатын және оған қаржылық қызметтер көрсету үшін ашылатын жеке жазбаны білдіретін терминді атаңыз.
>
> **assistant:** Бұл – банктік шот. Ол арқылы банк клиенттің ақшасын қабылдайды, сақтайды және аударымдар мен төлемдер сияқты түрлі қаржылық операцияларды жүзеге асыруын қамтамасыз етеді. Сонымен қатар, ол банк пен тұтынушы арасындағы шарттық қатынастардың заңды дәлелі ретінде қызмет етеді.

## 7. My reading of 30 clean examples

A stratified sample of 30 clean examples (6 per task type, seed 20261221), each read against the excerpts the writer saw and the legal definition, when there is one.

| | of 30 |
|---|---:|
| Grounded | 28 |
| Correct | 28 |
| Natural Kazakh | 28 |

- **S21** (`d1.tax_code_2026.p00273.b011b1.t2.passage_question`, «кірістер»): the excerpt is about lawyers in a law office keeping their own records of property and income. The question asks why each lawyer must keep their own record. The answer reasons from the term, but it calls income «пайда өсімі», a gain in profit. That blurs кіріс and пайда, which the style guide keeps apart (§2.1). The term is barely tested. Weakly grounded, and partly wrong.
- **S11** (`d1.kazakhtelecom_ar_2022.p00312.164aa5.t2.name_term`, «өтелетін сома»): the question describes the recoverable amount as the higher of net sale proceeds and «future cash flows from use». Value in use is the *present value* of those flows, so the question leaves out the discounting. The answer is right.
- **S13** (`d1.nbk_fsr_2025.p00042.ce1f1d.t3.explain_in_context`, «мүлік салығы»): the answer says the tax is paid «for buildings and structures». That is true in general, but the excerpt only lists the tax among revenue lines, so this part is not grounded.
- **S08** (`d1.eurasia_insurance_fs_2024.p00059.db7847.t2.name_term`, «пайыздық мөлшерлеменің өзгеру тәуекелі»): correct, but the answer calls a risk a «көрсеткіш» (an indicator). That is a small wording slip.
- **S16** (`d1.nbk_ar_2025.p00009.5c0783.t3.explain_in_context`, «инфляциялық күтілу»): correct, but «тұтынушылардың … күдігі артып» uses «күдік» (suspicion) where «күтулері» or «болжамдары» is meant.
- **S19** (`d1.jusan_fs_2024.p00057.a78c26.t3.passage_question`, «пайдалы қызмет мерзімі»): the question says «шектелген материалдық емес активтер», cutting «… пайдалы пайдалану мерзімі шектелген …». A reader can follow it, but it is clipped. The answer is good.
- **S30** (`d1.eurasia_insurance_fs_2024.p00049.034dbd.t3.define`, «салық салынатын база»): the answer gives the tax-law meaning (taxable income after deductions), while the excerpt uses the IAS 12 sense (the amount attributed to an asset or liability for tax). Both are real meanings, and the question names «қаржы және салық есебі», so I count it as correct. Not an error, but the excerpt's sense is not the one taught.

The rest read well. The situation tasks are again the strongest part: S03 (12,000 arrivals and 4,000 departures give a net migration of 8,000, against natural increase), S04 (the Tax Code's «пайда салығы» as a *foreign* tax on profit, against Kazakhstan's corporate income tax) and S06 (an equipment write-down after a price fall is an impairment, not amortisation) each test a real contrast with a concrete case. The monetary_macro terms from mine-03 (S15, S16, S24, S25) are correct and follow the NBK texts. S24 keeps the excerpt's point exactly: Q4 demand far above supply, while actual placements stayed near the volume offered. The define tasks on IFRS terms (S27 events after the reporting period, with both kinds; S29 temporary differences) are textbook-correct.

## 8. Running totals

Clean examples (accepted, not leak-flagged), by run:

| run | accepted | clean |
|---|---:|---:|
| pilot-01 | 169 | 166 |
| batch-01 | 658 | 613 |
| batch-02 | 822 | 780 |
| batch-03 | 961 | 960 |
| **total** | 2,610 | **2,519** |

(The earlier runs' clean counts are after the excluded-name and mis-cut-excerpt drops of 8879472 and e048fa8.)

Per field (target 8% to 25% each):

| field | pilot-01 | batch-01 | batch-02 | batch-03 | total | share |
|---|---:|---:|---:|---:|---:|---:|
| banking | 27 | 75 | 95 | 150 | 347 | 13.8% |
| insurance | 19 | 75 | 91 | 45 | 230 | 9.1% |
| capital_markets | 23 | 79 | 101 | 150 | 353 | 14.0% |
| monetary_macro | 16 | 81 | 101 | 150 | 348 | 13.8% |
| public_finance_tax | 23 | 69 | 95 | 149 | 336 | 13.3% |
| pensions_social | 17 | 72 | 97 | 16 | 202 | **8.0%** |
| accounting_ifrs | 23 | 78 | 100 | 153 | 354 | 14.1% |
| corporate_finance_risk | 18 | 84 | 100 | 147 | 349 | 13.9% |

Every field is inside the 8–25% band. pensions_social is at 8.02%, the edge, because its terms come from the Social Code and are all used. Insurance is at 9.1%.

Per task type:

| task_type | pilot-01 | batch-01 | batch-02 | batch-03 | total | share | target |
|---|---:|---:|---:|---:|---:|---:|---:|
| distinguish | 50 | 200 | 257 | 296 | 803 | 31.9% | 30% |
| name_term | 32 | 134 | 167 | 194 | 527 | 20.9% | 20% |
| explain_in_context | 42 | 136 | 170 | 235 | 583 | 23.1% | 25% |
| passage_question | 25 | 76 | 101 | 136 | 338 | 13.4% | 15% |
| define | 17 | 67 | 85 | 99 | 268 | 10.6% | 10% |

The excerpt tasks are about 2 points under target each, because the critic rejects fall there and because the mis-cut-excerpt drops after batch-02 were all excerpt tasks. About 721,000 training tokens in all (chars / 3).

## 9. Proposal for the final build (not built)

**P1. Merge into one `dataset1.jsonl`, then split.** A new `dataset1/build.py`, with no network or LLM calls, would:

1. Read `runs/<run>/examples.jsonl` for the runs listed in a new config key `build.runs: [pilot-01, batch-01, batch-02, batch-03]`, and keep the examples with `leak_flagged` false. effort-low and effort-med are test runs and stay out.
2. **Cross-run dedup** here, with generate.py's `dedup()` rule (char 6-gram Jaccard of question + answer, excerpt removed, ≥ `dedup_jaccard` 0.60), in a fixed run order, keeping the earlier example. Today it drops nothing (max 0.314 across runs, §3), so it is a safeguard for the record. The report lists any drop.
3. Optionally drop a hand list `build.drop_ids` (empty unless you decide otherwise, for example for the 0.2098 borderline example in §4).
4. **Split by term, seeded**: shuffle the distinct `term_id`s with `seeded(seed, "split")` and take terms into `dev` until it holds 5% of the examples (about 126), **stratified by field** so each field keeps its share in both splits. This matters for pensions_social, which is at 8.0%: an unstratified dev could push its train share under 8%. All tasks on one term land in the same split. Terms that name one concept (`same_concept`) are already one term each, so no concept spans both splits.
5. Write `out/dataset1.jsonl` (all, with `split` set), `out/train.jsonl` and `out/dev.jsonl`, sorted by `id` so the files are byte-stable. Like dataset2, they stay gitignored. A test runs the build twice with different hash seeds and compares the files byte for byte.

**Record fields** (DESIGN.md's format, which matches dataset2's names): `id`, `term_id`, `messages`, `task_type`, `task_form`, `with_passage`, `term_kk`, `term2_kk`, `term_origin`, `field`, `source_id`, `passage_id`, `support_passage_ids`, `excerpt_passage_id`, `run`, `split`, `writer_model`, `writer_reasoning`, `critic_model`, `critic_verdict`, `prompt_versions`. I would leave out `critic_reason`, `warnings` and the per-example `leak` block, because they describe the build, not the example. The report summarises them, and the run folders keep them.

**P2. The committed `dataset1/report.md`**, written by `build.py`, as DESIGN.md's Outputs section and dataset2's final statistics:

- Command, seed, Python and uv versions, code commit.
- Counts: per run (accepted, leak-flagged, clean, cross-run duplicates dropped, final), per split, per field and per task type with shares against the targets, per task form, legal and mined terms, number of terms.
- Critic pass rates per run and per task type, and the code-reject reasons.
- The leak check over the merged set: flags by reason (8-gram, 13-gram, Jaccard, excluded name, excerpt lacks the term), median, 95th percentile and max Jaccard with the closest Track A items, the threshold and its calibration, and the sentence that a score under the threshold is not proof of zero leakage.
- Term overlap with Track A (reported only).
- Mean words, training tokens (chars / 3) per split.
- Prompt versions used per run (pilot-01 used writer_v1 / critic_v1, batch-01 writer_v2 / critic_v2, batch-02 and batch-03 writer_v3 / critic_v2), and the total spend.
- **SHA-256** (first 16 hex) of `dataset1.jsonl`, `train.jsonl` and `dev.jsonl`.
- `pytest` result.

DESIGN.md would then get a short «Final statistics» section like dataset2's, and `exclude_runs` would get batch-03.

**P3. Size: no top-up needed.** 2,519 clean examples meet the ~2,500 target (DESIGN.md planned ~3,400; the agreed target after batch-02 was ~2,500). After a 5% dev split, train has about 2,390. A top-up is possible: 436 terms are left, mostly banking (202) and accounting_ifrs (107). But it would add nothing to the thin fields (insurance and pensions_social have no terms left), it would push their shares under 8%, and the key has only $4.11. I do not recommend it.

**P4. Optional, for any future batch: soften the *role*, *why* and *consequence* forms on fact-only excerpts.** 17 of the 35 critic rejects (§3) are answers that supply a reason or purpose the excerpt does not give, mostly on excerpts that only list decisions or definitions. A writer instruction («if the excerpt states no reason, say what the text does state and stop») or giving such passages *means* / *sense* forms would lower these. As this is the last batch, I only note it.

**P5. Keep the rest:** writer_v3, critic_v2 (1 wrong reject in 35), the 0.21 threshold, the whole-term rule (0 excerpt flags), the name_term check (7 rejects, 6 of them false positives from shared head words: a small cost).

Not done, as the brief says: batch-03 is not in `exclude_runs`, and the final build has not started.
