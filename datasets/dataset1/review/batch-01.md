# Review: batch-01

The first batch of dataset1 after the pilot, run on 2026-12-19 with `writer_v2` and `critic_v2` and the changes agreed after `review/pilot-01.md`. Models as in `config.yaml`: writer `google/gemini-3.1-pro-preview` (Flex tier, reasoning effort medium), critic `anthropic/claude-haiku-5.5`. The run folders (`runs/effort-med/`, `runs/effort-low/`, `runs/batch-01/`) stay on the build machine (gitignored); every figure below comes from their `queue_stats.json`, `summary.md`, `leak.md` and `llm_calls.jsonl`. No further batch has been started.

Reviewer: Claude (coding agent), 2026-12-19.

## 1. Changes since pilot-01

Agreed after the pilot review:

- **Leak threshold 0.21** (char 6-gram Jaccard), set in `config.yaml`; rechecked in section 5.
- **writer_v2.** `term_queue.py` assigns each task a question form, by weight, so that no wording dominates (`task_forms` in `config.yaml`). Half the distinguish tasks are `situation`: a short case, then «which of the two terms fits it». The writer chooses the second term itself, one a learner would really confuse with the first; the neighbouring term from the source is only a hint. passage_question asks why or what follows, never for a list or a fact. Each name_term form fixes how the answer begins.
- **critic_v2.** For tasks with an excerpt, the critic checks every claim about the excerpt against its sentences: whose asset or liability, who pays and who receives, the direction of a change. For situation tasks, it checks that the chosen term fits. Still lenient on style.
- **name_term check loosened.** A question is rejected only if it contains the term's head word (its last content word) or more than half of its content words. One generic word of a multi-word term («банк» in «банк холдингі») is allowed.
- **Three tasks per term** (`tasks_per_term: [3, 3]`).
- **Thin fields not forced.** The 8% minimum is reported, not enforced (DESIGN.md updated).

Smaller changes made along the way:

- «қайтарымсыз» is no longer flagged as the avoided term «қайтарым».
- `exclude_runs` now excludes only the terms an earlier run processed, so terms a run left unprocessed when it hit its spend cap can be drawn again.
- More reject patterns (transport, subsoil, medical and disability terms such as «транзит», «көмірсутектерді дайындау», «әуе желісі», «медициналық-әлеуметтік сараптама»). They came up in the first draw of the effort-test queue, before anything was paid for.
- The dry-run estimate now uses the measured token counts.
- After batch-01, the frame word «қаржыда» is no longer treated as a giveaway (R5 below). This change applies from the next batch.

## 2. Reasoning effort: low vs medium

The same 10-term queue was written twice with writer_v2 and critic_v2, once with the writer's reasoning effort medium (`effort-med`) and once low (`effort-low`). Both arms got the same tasks and the same question forms.

| | medium | low |
|---|---:|---:|
| Accepted of 30 | 28 | 26 |
| Code rejects / critic rejects | 1 / 1 | 2 / 2 |
| Writer reasoning tokens | 19,730 | 14,508 |
| Cost per term | $0.0218 | $0.0185 |
| Accepted per dollar | 129 | 141 |

I read all 60 tasks side by side. Quality is about the same: each arm had one real error, and the critic caught it. Low was slightly worse on following instructions: one distinguish question in low never named the second term, and one answer ran to five sentences. Low saved only 15% per term, not the half I had guessed from the pilot's token counts, because the writer still reasons at length on low. That works out to about 9% more accepted examples per dollar, a difference 10 terms cannot separate from noise. **I kept medium.** Switching would buy about 20 more terms per $5 at some risk to quality.

The test runs used a draft of writer_v2 that let the writer choose how name_term answers begin. 8 of 11 then began «Бұл жағдайда сөз … туралы», so writer_v2 now fixes the opening per form. The two test runs are not part of the dataset. Their terms were not excluded, so batch-01 could draw them again.

## 3. Term list and batch

| Step | Legal | Mined | Total |
|---|---:|---:|---:|
| Input | 557 | 1,504 | 2,061 |
| After reject patterns (137), Social Code finance filter (44), too short (6) | | | 1,874 |
| After stem dedup | 414 | 735 | 1,149 |
| After shared-root dedup and document cap | 409 | 684 | 1,093 |
| Not used by pilot-01 (49 excluded) | | | **1,044** |

The batch-01 queue had 260 terms (round-robin over fields, at most 20% from one source). The run stopped at its spend cap after **232 terms**: «spent $4.9283 + reserve $0.08 per term would pass $5.00». The 28 unprocessed terms stay available.

Processed terms per field, legal / mined:

| field | legal | mined | total |
|---|---:|---:|---:|
| banking | 14 | 15 | 29 |
| insurance | 5 | 24 | 29 |
| capital_markets | 18 | 11 | 29 |
| monetary_macro | 4 | 25 | 29 |
| public_finance_tax | 22 | 7 | 29 |
| pensions_social | 25 | 4 | 29 |
| accounting_ifrs | 2 | 27 | 29 |
| corporate_finance_risk | 0 | 29 | 29 |

**Terms left for later batches: 812.** banking 212, accounting_ifrs 184, public_finance_tax 115, corporate_finance_risk 114, capital_markets 94, insurance 41, pensions_social 40, **monetary_macro 12**. Pilot plus batch-01 used 282 terms, so the list holds about 1,094 terms in all, short of the planned 1,150. At 2.84 accepted examples per term, all of it gives about **3,100 examples**, not 3,400. In later batches monetary_macro, insurance and pensions_social will run out, and their shares of the whole dataset will fall below 8% (as agreed, reported, not padded).

## 4. Tasks

| | count |
|---|---:|
| Tasks written (232 terms × 3) | 696 |
| Rejected by code checks | 15 |
| Rejected by the critic | **23** (18 WRONG_ANSWER, 5 NOT_SUPPORTED) |
| Near-duplicates | 0 |
| **Accepted** | **658** (2.84 per term) |
| Flagged by the leak check (section 5) | 1 |

Code rejects: name_term giveaway 6, distinguish term or second term not in the question 5, term not in the task 3, five sentences 1. All three «term not in the task» rejects come from two terms: a broken mined term («лизингтік мәмілелер лизинг», which the writer rightly shortened to «лизинг») and «кредиттік кепілдік».

Critic rejects by task type: explain_in_context 11, passage_question 9, distinguish 2, define 1. **I read all 23.** About 19 are clear errors: answers saying «мәтінге сәйкес» about something the excerpt does not say, a misattributed claim, «amortised cost = original cost», the cost of a new fuel put outside the company's control when the excerpt puts it inside, and «commercial banks create no money». Three of the 23 have one cause: the answer relied on excerpt 2, which the writer sees but the user does not. About 4 are strict but defensible, for example «only on approved data» where the excerpt is silent. None is a style rejection. critic_v1 rejected 0 of 169 in the pilot; critic_v2 rejects 3.3%, almost all of them justified.

| task_type | accepted | share | target |
|---|---:|---:|---:|
| distinguish | 201 | 31% | 30% |
| name_term | 134 | 20% | 20% |
| explain_in_context | 162 | 25% | 25% |
| passage_question | 94 | 14% | 15% |
| define | 67 | 10% | 10% |

Accepted per field: banking 83, insurance 85, capital_markets 82, monetary_macro 83, public_finance_tax 76, pensions_social 84, accounting_ifrs 81, corporate_finance_risk 84 (12–13% each; equal because every field still had terms).

**Variety of wording.** The forms are followed. Accepted distinguish tasks are situation 103, difference 51, contrast 47. In the pilot, 46 of 50 distinguish questions were «… айырмашылығы неде?»; now 8 of 201 are. The most common two-word opening of a distinguish question appears 4 times. name_term questions ending «қалай аталады?» fell from 29 of 32 to 53 of 134. name_term answers opening «Бұл –» fell from 27 of 32 to 36 of 134, plus 28 opening «Бұл жағдайда сөз». explain_in_context questions still mostly start «Осы үзіндіде / Осы үзіндідегі» (130 of 162), but the rest of the question varies by form. Only 30 of 162 are «… нені білдіреді?», against 37 of 45 in the pilot.

Mean example length: 109 words; about 195,000 training tokens. Warnings: 3 avoided terms, 1 case suffix on a bare number.

## 5. Leak check

- 658 examples checked, **1 flagged**: `d1.eurasia_insurance_fs_2025.p00037.ed368a.t1.distinguish`, Jaccard 0.258 with `A.halyk_ar_2023.kk.p00322.c1`. The example is a situation task asking whether a future tax amount from temporary differences is current or deferred tax. The Track A item asks what those amounts are called, with «кейінге қалдырылған салық …» and «ағымдағы табыс салығы …» among its options. That is a true near-copy of the tested distinction, so the threshold works as intended. The example is marked `leak_flagged` and is dropped from the dataset.
- Shared word 8-grams with Track A or Track B: 0. 13-gram share in a blocklisted document: max 0.040 (limit 0.10).
- Jaccard of question + answer: median 0.063, 95th percentile 0.119, max 0.258; the next highest is 0.193. Excerpt against Track A contexts: median 0.036, max 0.089.
- **Calibration recheck.** The rewordings still score 0.223–0.458. The ranges of rewordings and run examples now overlap, but only through the flagged example, which is itself close to a rewording. Every other example is under 0.20. **I propose keeping 0.21.**
- Term overlap (reported only): 16 of 232 terms match a Track A `key_terms_kk` entry, and 17 of 145 Track A items have a matching term.

## 6. Spend

| | $ |
|---|---:|
| Effort test, medium (10 terms) | 0.2175 |
| Effort test, low (10 terms) | 0.1849 |
| batch-01 writer | 4.7388 |
| batch-01 critic | 0.1895 |
| **Total** | **5.3307** (the key's usage moved by $5.347) |
| batch-01 per term | 0.0212 |
| batch-01 per accepted example | 0.0075 |

**Balance: $0.41 left of the $40 limit.** Nothing more can run before a top-up.

**Projection.** The remaining 812 terms at $0.0212 cost about $17.2, plus the 5.5% card fee: about **$18.2**, for about 2,300 more examples. A top-up of about $19 would finish the term list. With low effort it would be about $15.5.

## 7. Examples

Excerpts are cut to their first 25 words, as in the pilot review.

### Accepted: three per task type

### distinguish

**A1.** `d1.bcc_ar_2023.p00012.b3a279.t1.distinguish` — term «банк қызметтері», second term «қаржы қызметтері», form situation, banking, mined

> **user:** Клиент сақтандыру полисін рәсімдеу, брокерлік шот ашу және банктен несие алу үшін бірнеше ұйымға жүгінді. Осылардың барлығын жалпы банк қызметтері деуге бола ма, әлде қаржы қызметтері ме?
>
> **assistant:** Бұл жағдайда аталғандардың барлығы – қаржы қызметтері, себебі ол сақтандыруды, инвестициялауды және несиелеуді қамтитын кең ауқымды ұғым. Ал банк қызметтері – қаржы қызметтерінің бір бөлігі ғана, оған тек банктің депозиті немесе несиесі сияқты операциялар жатады, сондықтан сақтандыру мен брокерлік қызмет оған кірмейді.

**A2.** `d1.acb_fs_2025.p00035.3ec6ec.t1.distinguish` — term «кері РЕПО шарттары», second term «РЕПО шарттары», form contrast, capital_markets, mined

> **user:** «РЕПО шарттары» мен «кері РЕПО шарттары» бір мәміленің екі түрлі атауы ма, әлде бір-бірінен ерекшелене ме?
>
> **assistant:** Бұл екеуі бір мәміленің екі жағын білдіреді, сондықтан оларды бір ұғым деуге болмайды. РЕПО шарттары бойынша тарап бағалы қағаздарды сатып, ақша алады және кейін қағаздарды қайта сатып алуға міндеттенеді. Ал кері РЕПО шарттары бойынша екінші тарап бағалы қағаздарды сатып алып, ақша береді және кейін оларды бастапқы иесіне қайта сатуға міндеттеледі.

**A3.** `d1.tax_code_2026.p00099.4ea24a.t1.distinguish` — term «бейрезиденттің тұрақты мекемесі», second term «бейрезиденттің филиалы», form difference, public_finance_tax, legal_definition

> **user:** Бейрезиденттің тұрақты мекемесі мен бейрезиденттің филиалы бір-бірінен немен ерекшеленеді?
>
> **assistant:** Бейрезиденттің тұрақты мекемесі – шетелдік компанияның ресми құрылымдық бөлімше ашпай, кәсіпкерлік қызметін жүргізетін орны. Ал бейрезиденттің филиалы – заңды түрде тіркелген, бас компанияның функцияларын орындайтын нақты құрылымдық бөлімшесі. Негізгі айырмашылық осы ресми тіркелген бөлімшенің болуында немесе болмауында.

### name_term

**A4.** `d1.samruk_kazyna_ar_2025.p00363.3e6689.t2.name_term` — term «келтірілген құн», form name_it, accounting_ifrs, mined

> **user:** Болашақта күтілетін ақша ағындарының дисконтталған бүгінгі күндегі бағасын білдіретін қаржылық ұғымды атап беріңізші.
>
> **assistant:** Бұл – келтірілген құн. Ол алдағы уақытта түсетін немесе төленетін қаражаттың уақыт өте келе құнсыздануын ескере отырып, оның дәл қазіргі сәттегі нақты шамасын көрсетеді. Мұны есептеу үшін болашақ ақша ағындары белгілі бір мөлшерлеме бойынша дисконтталады.

**A5.** `d1.eurasia_insurance_fs_2024.p00044.c80ca4.t2.name_term` — term «зейнетақы аннуитеті», form name_it, pensions_social, mined

> **user:** Сақтанушы өзінің қордағы жинақталған ақшасын сақтандыру ұйымына аударып, оның есесіне өмір бойына немесе белгілі бір мерзім ішінде тұрақты табыс алуға мүмкіндік беретін сақтандыру терминін атаңыз.
>
> **assistant:** Бұл – зейнетақы аннуитеті. Ол бойынша сақтандыру ұйымы адамға қартайғанда өмір бойы немесе алдын ала келісілген уақыт ішінде мерзімді төлемдер жасау міндеттемесін алады.

**A6.** `d1.acb_fs_2025.p00035.3ec6ec.t2.name_term` — term «кері РЕПО шарттары», form scenario, capital_markets, mined

> **user:** Банк басқа қаржы ұйымына қысқа мерзімге ақша беріп, оның орнына кепіл ретінде бағалы қағаздарды сатып алды. Келісім бойынша банк белгілі бір уақыттан кейін сол бағалы қағаздарды алдын ала келісілген жоғарырақ бағамен қайта сатуға тиіс. Қаржыда бұл қандай мәміле?
>
> **assistant:** Бұл жағдайда сөз кері РЕПО шарттары туралы. Бұл ұйымның қолдағы бос ақша қаражатын қысқа мерзімге орналастырып, пайыз түрінде табыс табу үшін бағалы қағаздарды уақытша сатып алу операциясын білдіреді.

### explain_in_context

**A7.** `d1.law_payments.p00004.c9a595.t2.explain_in_context` — term «жүйелік маңызы бар төлем жүйелерінің мониторингі», form sense, banking, legal_definition

> **user:** Мәтін үзіндісі: «20) жөнелтуші – нұсқау беретін ақша жөнелтуші немесе бенефициар; 21) жүйелік маңызы бар немесе маңызды төлем жүйесінің жұмыс істеуін бағалау – осы төлем жүйесінің халықаралық …» *(excerpt from `law_payments.kk.p00004`, 145 words, shortened here)*
>
> Осы үзіндіде «жүйелік маңызы бар төлем жүйелерінің мониторингі» қандай мағынада қолданылған?
>
> **assistant:** Мұнда бұл ұғым Ұлттық Банктің ел үшін маңызды төлем жүйелерін ұдайы назарда ұстау процесін білдіреді. Ол жүйе арқылы ақша аударғанда туындауы мүмкін қауіптерді алдын ала көріп, оларды азайту және тиімді басқару үшін жүргізіледі. Сонымен қатар, бұл процесс жалпы төлем жүйелеріне қадағалау жүргізудің бір бөлігі екені көрсетілген.

**A8.** `d1.kdif_ar_2021.p00011.7728c4.t2.explain_in_context` — term «тәуекелге бағдарланған тәсіл», form explain, corporate_finance_risk, mined

> **user:** Мәтін үзіндісі: «2021 жылы Қор қатысушы банктердің жарналарының сараланған мөлшерлемелерін есептеу әдістемесін жақсарту және дамыту, сондай-ақ қатысушы банктердің қызметіне байланысты тәуекелдерді дәлірек болжау мақсатында қатысушы банктердің қаржылық …» *(excerpt from `kdif_ar_2021.kk.p00011`, 135 words, shortened here)*
>
> Осы үзіндідегі «тәуекелге бағдарланған тәсіл» терминінің мағынасын түсіндіріп беріңізші.
>
> **assistant:** Мұнда тәуекелге бағдарланған тәсіл қордың банктерді бағалауда олардың тек ағымдағы жағдайын ғана емес, болашақтағы ықтимал қауіптерін де ескеруін білдіреді. Осының негізінде қор қатысушы банктердің қызметіндегі тәуекел деңгейіне қарай кепілдік өтем төлемдеріне арналған жарналардың мөлшерлемесін әділ әрі саралап есептейді.

**A9.** `d1.acb_fs_2025.p00061.977339.t3.explain_in_context` — term «үлестік құрал», form explain, accounting_ifrs, mined

> **user:** Мәтін үзіндісі: «Акционерлік капитал Жай акциялар және өтелуге жатпайтын, артықшылықты акциялар капитал құрамында көрсетіледі. Бизнесті біріктіру жағдайларын қоспағанда, жаңа акцияларды шығаруға тікелей байланысты үшінші тараптардың қызметіне ақы …» *(excerpt from `acb_fs_2025.kk.p00061`, 127 words, shortened here)*
>
> Осы мәтіндегі «үлестік құрал» ұғымының мағынасын түсіндіріп беріңізші.
>
> **assistant:** Мұнда үлестік құрал – компанияның борышы емес, оның капиталының бір бөлігі ретінде есепке алынатын қаржылық келісімшарт. Мәтінге сәйкес, артықшылықты акциялардың шарттарында кепілді дивиденд төлеу міндеті болмаса, олар міндеттеме ретінде емес, активтердегі қалдық үлесті білдіретін осы санатқа жатқызылуы мүмкін.

### passage_question

**A10.** `d1.law_securities_market.p00100.db2342.t3.passage_question` — term «инвестициялық консультация беру», form consequence, capital_markets, legal_definition

> **user:** Мәтін үзіндісі: «1. Инвестициялық консультация беру деп дара инвесторларға бағалы қағаздармен және өзге де қаржы құралдарымен мәмілелер жасау жөнінде инвестициялық ұсынымдар (бұдан әрі – инвестициялық ұсыным) беру …» *(excerpt from `law_securities_market.kk.p00100`, 137 words, shortened here)*
>
> Егер брокерлік ұйым инвестициялық консультация беру қызметін ұсынса, бұл оның қызметкерлерінің әрекеттеріне қандай салдар әкеледі?
>
> **assistant:** Бұл қызметті көрсету брокерлік ұйым мен оның қызметкерлеріне үлкен жауапкершілік жүктейді. Олар инвестициялық ұсыным берген кезде барынша мұқият және адал болуы тиіс. Ең бастысы, олардың кез келген іс-әрекеті ұйымның емес, тек қана клиенттің мүддесін қорғауға бағытталуы қажет.

**A11.** `d1.social_code.p00004.86e162.t3.passage_question` — term «әлеуметтік төлемді алушы», form consequence, pensions_social, legal_definition

> **user:** Мәтін үзіндісі: «25) әлеуметтік келісімшарт – жұмыспен қамтуға жәрдемдесудің белсенді шараларына қатысушы мен еңбек мобильділігі орталығы (мансап орталығы) арасындағы, ал осы Кодексте көзделген жағдайларда жұмыспен қамтуға жәрдемдесудің …» *(excerpt from `social_code.kk.p00004`, 126 words, shortened here)*
>
> Міндетті сақтандыру жүйесіне қатысушы табысынан немесе жұмысынан айырылған жағдайда, оның әлеуметтік төлемді алушы мәртебесіне ие болуынан қандай салдар туындайды?
>
> **assistant:** Тұлға әлеуметтік төлемді алушы мәртебесіне ие болған кезде, ол Мемлекеттік әлеуметтік сақтандыру қорынан қаржылық қолдау алу құқығына ие болады. Яғни, қатысушы жұмысынан немесе кірісінен айырылған кезде, қор оның пайдасына ақшалай төлемдерді жүзеге асырып, жоғалтқан табысының орнын ішінара толтыруды қамтамасыз етеді.

**A12.** `d1.khc_ar_2025.p00071.53453c.t3.passage_question` — term «кепілдік жағдайы», form why, insurance, mined

> **user:** Мәтін үзіндісі: «2023 жылы Атырау қаласындағы «Elorda Residence» ТҮК (25,3 мың ш.м., 150 пәтер) бойынша кепілдік жағдайы орын алды, ал 2024 жылы біз өз міндеттемелерімізді толық көлемде …» *(excerpt from `khc_ar_2025.kk.p00071`, 122 words, shortened here)*
>
> Үзінді бойынша, жаңа кепілдік жағдайларының тіркелмеуі неге жобалардың тұрақтылығын дәлелдейді?
>
> **assistant:** Кепілдік жағдайы құрылыс салушылар қиындыққа ұшырап, жобаны өздігінен аяқтай алмай қалған кезде ғана туындайды. Оның жаңадан тіркелмеуі кепілдікке алынған барлық нысандардың жоспарға сай салынып жатқанын, яғни құрылыс компанияларының қаржылық жағдайы жақсы әрі кепілгердің араласуын қажет етпейтінін білдіреді.

### define

**A13.** `d1.nbk_fsr_2025.p00035.399e49.t3.define` — term «тұтыну шығысы», form purpose, monetary_macro, mined

> **user:** Экономикада «тұтыну шығысы» дегеніміз не және бұл көрсеткіш не үшін маңызды екенін түсіндіріп беріңізші.
>
> **assistant:** Тұтыну шығысы – халықтың өз қажеттіліктерін өтеу үшін тауарлар мен қызметтерді сатып алуға жұмсайтын барлық қаражаты. Ол экономиканың жағдайын бағалау үшін өте маңызды, себебі бұл көрсеткіш халықтың әл-ауқатын, ішкі сұраныстың деңгейін және елдегі жалпы ішкі өнімнің өсу әлеуетін тікелей көрсетеді.

**A14.** `d1.law_payments.p00004.c9a595.t3.define` — term «жүйелік маңызы бар төлем жүйелерінің мониторингі», form understand, banking, legal_definition

> **user:** Қаржыда жүйелік маңызы бар төлем жүйелерінің мониторингі дегенде нені түсінеміз?
>
> **assistant:** Бұл – мемлекеттің қаржы нарығы үшін аса маңызды төлем жүйелерінің жұмысын Ұлттық Банктің тұрақты түрде бақылауы. Оның негізгі мақсаты – ақша аударымдары кезінде кездесетін қателіктер мен тәуекелдерді уақытылы анықтау, басқару және олардың салдарын барынша азайту. Осылайша ол елдегі қаржылық тұрақтылықты қамтамасыз етуге көмектеседі.

**A15.** `d1.law_insurance_activity.p00005.2766ec.t3.define` — term «қайта сақтанушы (цедент)», form what_is, insurance, legal_definition

> **user:** Сақтандыру саласында қайта сақтанушы (цедент) деген не?
>
> **assistant:** Қайта сақтанушы (цедент) – өзіне алған сақтандыру тәуекелдерінің бір бөлігін немесе толығымен басқа сақтандыру компаниясына беретін ұйым. Бұл қадам компанияға өте үлкен шығындар қаупін азайтып, қаржылық тұрақтылығы мен міндеттемелерін сенімді басқаруға көмектеседі.

### Rejected (four by the critic, one by code)

R1–R4 are critic rejects I agree with. R5 is a false positive of the name_term check: «қаржыда» belongs to the `which_term` form, but it matched the head word «қаржыландыру». It is fixed for the next batch.


**R1.** `d1.bcc_fs_2024.p00091.f1cd31.t1.distinguish` — term «әділ құны бойынша бағаланатын қаржылық активтер», critic WRONG_ANSWER: The answer says amortized-cost assets are recorded at their original cost, which is false because amortized cost applies effective-interest amortization rather than keeping the original amount.

> **user:** Қаржылық есептілікте әділ құны бойынша бағаланатын қаржылық активтер мен амортизацияланған құны бойынша бағаланатын қаржылық активтердің бір-бірінен қандай айырмашылығы бар?
>
> **assistant:** Амортизацияланған құны бойынша бағаланатын қаржылық активтер негізгі борыш пен пайыздарды алуға бағытталғандықтан, бастапқы құнымен есепке алынады. Ал әділ құны бойынша бағаланатын қаржылық активтер нарықтағы ағымдағы бағасына қарай үнемі қайта бағаланып отырады. Сәйкесінше, біріншісінің құны есептілікте тұрақты болса, екіншісінің құны нарықтағы жағдайға байланысты өзгеріп тұрады.

**R2.** `d1.air_astana_ar_2025.p00514.af6759.t2.passage_question` — term «белгісіздік», critic WRONG_ANSWER: The answer says the cost of introducing new fuel is outside the group's direct control, but Excerpt 1 lists the SAF introduction and its cost among factors under the group's control, and only the customer, government and regulator assumptions are described as outside it.

> **user:** Мәтін үзіндісі: «және белгісіздіктің негізгі көздері Климаттың өзгеруі нәтижесінде Топ өзінің климаттық стратегиясын әзірлеп, бекітті, ол Топты 2050 жылға қарай нөлдік шығарындыларға қол жеткізуге міндеттейді. Бекітілген бизнес-жоспарлар …» *(excerpt 1, 141 words, shortened here)*
>
> Үзіндіде айтылған экологиялық талаптардың өзгеруі мен белгісіздік ұғымы өзара қалай байланысты?
>
> **assistant:** Белгісіздік мұнда экологиялық талаптар мен нарықтық шарттардың болашақта қалай өзгеретінін дәл болжау мүмкін еместігін көрсетеді. Топ нөлдік шығарындыларға жету үшін стратегия бекіткенімен, жаңа отынды енгізу құны немесе үкіметтердің шешімдері олардың тікелей бақылауында емес. Сондықтан бұл сыртқы факторлар стратегияның қандай шығынмен және қалай жүзеге асатынына белгісіздік тудырады.

**R3.** `d1.law_accounting.p00002.306725.t1.distinguish` — term «жария мүдделі ұйымдар», critic WRONG_ANSWER: The answer says the charity fund is not in the PIE list, but a charitable fund is most likely a 'нысаналы капитал қоры', which the excerpt explicitly lists as a public-interest organization.

> **user:** Бір компания банк қызметін көрсетеді және халықтан депозиттер қабылдайды, ал екіншісі – тек қайырымдылықпен айналысатын қор. Бұлардың қайсысын жария мүдделі ұйым, ал қайсысын коммерциялық емес ұйым деп атауға болады?
>
> **assistant:** Банк қызметін көрсететін компания – жария мүдделі ұйым, себебі ол қаржы ұйымы ретінде қоғам алдында жоғары жауапкершілікке ие және азаматтардың қаражатын басқарады. Ал қайырымдылық қоры – коммерциялық емес ұйым, өйткені оның негізгі мақсаты пайда табу емес, сондықтан ол заң бойынша жария мүдделі ұйымдар тізіміне кірмейді.

**R4.** `d1.acb_fs_2025.p00088.dee760.t3.explain_in_context` — term «салық декларациясы», critic WRONG_ANSWER: The shown Excerpt 1 never mentions a tax declaration or a mobile app, so the claim that 'the text says' the bank enables online submission rests on Excerpt 2, which the user did not see.

> **user:** Мәтін үзіндісі: «Корпоративтік табыс салығы бойынша шығыстар былайша көрсетілген: 2025 жылы Қазақстан Республикасының салық заңнамасына Қазақстан Республикасының 2025 жылғы 15 шілдедегі № 208-VIII Заңымен өзгерістер енгізілді, нәтижесінде …» *(excerpt 1, 121 words, shortened here)*
>
> Осы үзіндідегі «салық декларациясы» ұғымын түсіндіріп беріңізші.
>
> **assistant:** Мұнда салық декларациясы – азаматтардың өз кірістері мен мүліктері туралы мемлекетке есеп беруі үшін толтыратын ресми құжаты. Мәтін бойынша банк клиенттерге бұл құжатты салық органдарына бармай-ақ, тікелей мобильді қосымша арқылы онлайн тапсыру мүмкіндігін іске қосқаны айтылған.

**R5.** `d1.baiterek_ar_2024.p00317.e2642f.t2.name_term` — term «тұрақты қаржыландыру», code check: name_term: the question contains the term

> **user:** Экономикалық пайдадан бөлек, қоршаған ортаға зиянын тигізбейтін және қоғамға оң ықпал ететін жобаларға арнайы қаражат тартуды қаржыда не дейді?
>
> **assistant:** Оны тұрақты қаржыландыру дейді. Бұл әдіс банктер мен инвесторлардың ақшаны тек табыс алу үшін емес, болашақ ұрпақ үшін табиғат пен әлеуметтік теңдікті сақтау мақсатында үлестіруін білдіреді.


## 8. My reading of 30 accepted examples

A stratified sample of 30 (6 per task type, seed 20261219), each read against its excerpts and the legal definition the writer saw.

| | of 30 |
|---|---:|
| Grounded | 29 |
| Correct | 28 |
| Natural Kazakh | 29 |

- **S03** (`d1.air_astana_fs_h1_2026.p00009.247729.t1.distinguish`, «жаһандық депозитарлық қолхат» vs «жай акция»): the right term is chosen, but the reason calls a depositary receipt a «туынды құрал» (derivative). That is a wrong term: a GDR certifies rights to underlying shares and is not a derivative.
- **S14** (`d1.nbk_ar_2025.p00031.d1d6fa.t2.explain_in_context`, term «халықаралық ақша аударымдары»): the question drops «халықаралық» and asks about «ақша аударымдары». The answer then says the transfers are «халықаралық деңгейде емес». The excerpt says that only of the NBK's own systems, not of transfers in general. Not grounded, and it teaches the wrong thing about the term.
- **S21** (`d1.kdif_fs_2023.p00066.068779.t3.passage_question`, «есепті күн»): correct, but the question is clumsy («… уақыты мен … қалдықтар арасында есепті күн ұғымы арқылы қандай байланыс бар?») and close to reading comprehension.

The rest read well. The situation tasks (S03, S06, S12) are the best part of the batch: concrete, and they test the contrast Track A cares about. Second terms are now real confusions: «РЕПО» vs «кері РЕПО», «төлем қабілеттілігі» vs «өтімділік», «банк қызметтері» vs «қаржы қызметтері», «бейрезиденттің тұрақты мекемесі» vs «… филиалы». Answers to excerpt tasks now usually keep who does what (S15, S18, S20, S22).

## 9. Other findings

1. **Excluded organisations named in excerpts.** Four batch-01 examples show an excerpt that names Otbasy Bank or the unified pension fund. All four come from other organisations' reports in the clean pool: Baiterek 2023 p00043 (2 tasks), KHC 2025 p00045 («Отбасы банктің деректеріне сәйкес …»), and KDIF 2021 p00014 («БЖЗҚ»). Two pilot examples are the same kind (Baiterek 2023 p00016, Otbasy Bank; KMG 2024 p00233, «ҚТО» = KazTransOil). The documents themselves are allowed, and the leak check finds no overlap with blocklisted documents. But a passage that reports Otbasy Bank's own figures could be read as Otbasy material. Many Social Code examples name the unified pension fund because the law names it; I count those as Social Code text, not ENPF material.
2. **The answer uses excerpt 2 in excerpt tasks.** Three critic rejects. The user sees only excerpt 1, but the writer sees both.
3. **Latin-script terms.** Three terms were processed: «RASK» (an airline metric), «P&A операциясы» and «ISI№ коды» (an extraction error for ISIN). A Latin abbreviation without a Kazakh name goes against the Kazakh-only rule for terms.
4. **Broken mined terms.** For example «лизингтік мәмілелер лизинг» (two terms run together). It was caught here only because the writer shortened it.

## 10. Proposed before the next batch

1. **Decide on the excluded names (finding 1).** Either drop the 6 examples and add a queue filter that skips any excerpt passage naming Otbasy Bank, Halyk Bank, KazTransOil or ENPF (except Social Code definitions), or keep them as material from other documents. I recommend dropping and filtering: it costs 6 examples.
2. **writer_v3 or a code fix for excerpt 2.** Either tell the writer that explain_in_context and passage_question may use only excerpt 1, or show the user both excerpts (longer prompts, more quoted text). I recommend the prompt rule.
3. **Reject Latin-script terms and run-together terms in `term_queue.py`.** Latin letters in a term, or the same stem twice. A code change, no LLM.
4. **Keep medium effort and the 0.21 threshold**, unless you want low effort for about 15% more terms per dollar.
5. **Top-up.** About $19 finishes the 812 remaining terms (about 2,300 more examples), in four batches of about 200 terms with a $5 cap each. The term list ends at about 1,094 terms and about 3,100 examples, below the planned 3,400; monetary_macro has 12 terms left.

## 11. Decisions after this review (2026-12-19)

Approved: proposals 1–3; the 0.21 threshold stays; no top-up for now, so batch-02 is not run. Done, with no LLM calls:

1. **Excluded names.** `config.yaml` now lists `excluded_names`: Otbasy Bank, Halyk Bank, KazTransOil (including «ҚТО») and ENPF («БЖЗҚ», «ЕНПФ», the fund's full name). The Social Code is exempt, because it names the fund in its own definitions.
   - `leak_check.py` flags an example whose excerpt names one of these. Rerun on both runs, it flags exactly the 6 examples of §9 finding 1, and they are dropped like any flagged example:
     - pilot-01: `d1.baiterek_ar_2023.p00016.389001.t3.explain_in_context`, `d1.kmg_ar_2024.p00233.2318a0.t3.explain_in_context`
     - batch-01: `d1.kdif_ar_2021.p00014.d04868.t3.explain_in_context`, `d1.baiterek_ar_2023.p00043.621845.t2.explain_in_context`, `d1.baiterek_ar_2023.p00043.621845.t3.passage_question`, `d1.khc_ar_2025.p00045.31b0db.t3.explain_in_context`
   - `term_queue.py` never chooses such a passage as a supporting passage, and drops a term whose own passage names one. That drops 45 of the remaining terms.
   - With the earlier leak flag, accepted examples after the leak check are pilot-01 167 of 169 and batch-01 653 of 658.
2. **writer_v3** (`docs/prompts/dataset1/writer_v3.md`, now in `config.yaml`): explain_in_context and passage_question rest only on excerpt 1, the one the user sees.
3. **Term rejects.** A term with Latin letters is rejected (9 terms in the list), and so is a term with the same word twice by stem (3), not counting conjunctions such as «мен». «лизингтік мәмілелер лизинг» is rejected by an explicit pattern, because «лизингтік» and «лизинг» have different stems and a looser prefix rule would also reject real legal terms such as «салықтық мониторингте тұрған салық төлеуші».

`exclude_runs` is now `[pilot-01, batch-01]`. **Terms left for later batches: 759** (812 before these rules): banking 189, accounting_ifrs 178, public_finance_tax 112, corporate_finance_risk 98, capital_markets 92, pensions_social 40, insurance 38, monetary_macro 12. At 2.84 accepted per term and $0.0212 per term, that is about 2,150 more examples for about $16.1, or about $17 with the card fee. The whole dataset would then be about 2,970 examples.
