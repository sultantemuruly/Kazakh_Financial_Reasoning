# Review: pilot-01

The pilot batch of dataset1: 50 terms, run on 2026-12-19 with `writer_v1`, `critic_v1` and `mine_v1`, models as in `config.yaml` (writer `google/gemini-3.1-pro-preview` on the Flex tier, critic `anthropic/claude-haiku-5.5`, miner `deepseek/deepseek-v4.1-flash`). The run folders (`runs/mine-01/`, `runs/pilot-01/`) stay on the build machine (gitignored); every figure below comes from their `queue_stats.json`, `summary.md`, `leak.md` and `llm_calls.jsonl`. `batch-01` has not been started.

Reviewer: Claude (coding agent), 2026-12-19.

## 1. Term list

| Step | Legal definitions | Mined | Total |
|---|---:|---:|---:|
| Extracted (`terms.py`) / mined (`mine_terms.py`, 400 report passages from 34 sources) | 557 | 1,504 | 2,061 |
| After reject patterns, length and the Social Code finance filter (170 dropped: 113 by pattern, 51 Social Code terms with no finance root, 6 too short) | | | 1,891 |
| After dedup by Track A `term_stem` | 423 | 743 | 1,166 |
| After shared-root dedup (all content roots match both ways) | 417 | 691 | 1,108 |
| After the per-document cap (230 = 20% of 1,150; no document reached it) | 417 | 691 | **1,108** |

Legal definitions by pattern: 507 numbered items in «негізгі ұғымдар» articles and 50 «X деп … түсініледі» sentences. Sentences of the form «… X деп түсініледі» with nothing between «деп» and «түсініледі» give a term only when it is in «», because the term's left edge cannot be found reliably.

Term list per field after dedup and caps:

| field | legal | mined | total | share |
|---|---:|---:|---:|---:|
| banking | 104 | 144 | 248 | 22% |
| insurance | 19 | 58 | 77 | 7% |
| capital_markets | 91 | 38 | 129 | 12% |
| monetary_macro | 4 | 46 | 50 | 5% |
| public_finance_tax | 122 | 34 | 156 | 14% |
| pensions_social | 71 | 7 | 78 | 7% |
| accounting_ifrs | 6 | 213 | 219 | 20% |
| corporate_finance_risk | 0 | 151 | 151 | 14% |
| **total** | 417 | 691 | 1,108 | |

Three fields are under the 8% floor on the whole list: monetary_macro (50), insurance (77) and pensions_social (78). At ~1,150 terms each needs ~92. The pool has few sources for them (the NBK law and two NBK reports; one insurance law, the deposit-insurance law and Eurasia Insurance; the Social Code, since ENPF is excluded), so this is a source gap, not a mining gap. DESIGN.md says such a field is reported, not padded.

Pilot terms per field (round-robin over fields, seed 20261218, no source over 10 of 50):

| field | legal | mined | total |
|---|---:|---:|---:|
| banking | 3 | 4 | 7 |
| insurance | 3 | 4 | 7 |
| capital_markets | 4 | 2 | 6 |
| monetary_macro | 0 | 6 | 6 |
| public_finance_tax | 5 | 1 | 6 |
| pensions_social | 6 | 0 | 6 |
| accounting_ifrs | 0 | 6 | 6 |
| corporate_finance_risk | 0 | 6 | 6 |

Before the paid run I tightened the term list once (code and config only, no LLM): a «(бұдан әрі – …)» fragment is cut from terms, and oil, gas, energy, emissions and agency names are rejected (`мұнай`, `газ`, `энергия`, `электр`, `көміртег`, `станция`, `шығарынды`, `өндіру көлемі`, `орган`). The first queue drew terms such as «мұнай алу коэффициенті», «көміртегі ізі» and «монополияға қарсы орган».

## 2. Tasks

| | count |
|---|---:|
| Tasks written (50 terms; 3 or 4 types per term) | 175 |
| Rejected by code checks | 6 |
| — name_term: the question contains the term | 4 |
| — term not in the task (passage_question that never names the term) | 2 |
| Rejected by the critic | **0** |
| Near-duplicates | 0 |
| **Accepted** | **169** (3.4 per term) |

| task_type | accepted | share | target |
|---|---:|---:|---:|
| distinguish | 50 | 30% | 30% |
| name_term | 32 | 19% | 20% |
| explain_in_context | 45 | 27% | 25% |
| passage_question | 25 | 15% | 15% |
| define | 17 | 10% | 10% |

| field | accepted | share |
|---|---:|---:|
| banking | 27 | 16% |
| insurance | 20 | 12% |
| capital_markets | 23 | 14% |
| monetary_macro | 18 | 11% |
| public_finance_tax | 23 | 14% |
| pensions_social | 17 | 10% |
| accounting_ifrs | 23 | 14% |
| corporate_finance_risk | 18 | 11% |

Mean length of an accepted example: 98.6 words (user + assistant, excerpt included); about 270 tokens. Six accepted examples carry the warning «avoided term "қайтарым"»: all six are «қайтарымсыз» (non-repayable), a false positive of dataset2's substring check.

## 3. Spend

| | $ |
|---|---:|
| Mining (`mine-01`, 400 calls) | 0.0800 |
| Writer (50 calls) | 0.9669 |
| Critic (50 calls) | 0.0355 |
| **Total** | **1.0824** (the key's usage moved by $1.0825) |
| Per term (writer + critic) | 0.0200 |
| Per accepted example | 0.0059 |

The writer is 97% of the cost, and 75% of its output tokens are reasoning (99,875 of 133,883). The dry-run estimate was $0.032 per term; measured is $0.020.

**Projection for 1,150 terms:** 1,150 × $0.020 = $23.0, plus mining more passages for the thin fields (~$0.10) and the 5.5% card fee: about **$24.4**. With three tasks per term instead of 3.5 (proposal 4 below), about $21. The key has $5.75 left, enough for about 280 terms, so batches after the first need a top-up.

## 4. Leak check

- 169 examples checked, **0 flagged**.
- Word 8-grams shared with a Track A item (question, context, options) or a Track B item or template: 0. Share of 13-grams in blocklisted documents: 0 (max 0.000).
- Char 6-gram Jaccard, question + answer against each Track A question + options: median 0.070, 95th percentile 0.124, max 0.199. Excerpt against Track A contexts (70 examples): median 0.036, max 0.084.
- Term overlap (reported only): 2 of 50 pilot terms match a Track A `key_terms_kk` entry («айналым капиталы»; «еурооблигациялар» ~ «облигация», a loose root match), and 3 of 145 Track A items have a matching term.

**Calibration.** I wrote Kazakh rewordings of 10 Track A items, one or two per field (`calibration/track_a_rewordings.jsonl`): the question in new sentences and the key as a one- or two-sentence answer, which is how a reworded copy would look in dataset1.

| | min | median | max |
|---|---:|---:|---:|
| Rewordings vs their own item | 0.223 | 0.295 | 0.458 |
| Pilot examples vs their closest item | — | 0.070 | 0.199 |

The default threshold, 0.30, would miss 6 of the 10 rewordings. The ranges do not overlap; the midpoint of the gap is **0.21**, which I propose. The gap is narrow (0.199 to 0.223). The pilot's highest score, 0.199, is a distinguish task on «шартта көзделген қызметтер маржасы», the same IFRS 17 concept as a Track A item (`A.halyk_ar_2023.kk.p00269.c8`), in different words: the kind of example the design allows. So 0.21 should be checked again on batch-01, which will have more terms that are also Track A terms. The threshold in `config.yaml` stays 0.30 until you approve a change.

## 5. Examples

Excerpts are shown cut to their first 25 words: the full excerpts (up to 150 words) come from sources that allow only short quotes, and this file is committed.

### Accepted: three per task type

### distinguish

**A1.** `d1.social_code.p00003.82cfcb.t1.distinguish` — term «әлеуметтік аударымдар бойынша берешек», second term «әлеуметтік аударымдар», pensions_social, legal_definition

> **user:** Әлеуметтік аударымдар мен әлеуметтік аударымдар бойынша берешектің айырмашылығы неде?
>
> **assistant:** Әлеуметтік аударымдар – бұл жұмыс берушінің қызметкер үшін Мемлекеттік әлеуметтік сақтандыру қорына төлеуге тиіс міндетті ақшалай төлемі. Ал әлеуметтік аударымдар бойынша берешекке осы төлемдердің уақтылы төленбеген сомасы, сондай-ақ кешіктірілгені үшін есептелген өсімпұл жатады. Яғни, берешек – бұл уақытында өтелмеген қарыз.

**A2.** `d1.eurasia_insurance_fs_2024.p00065.ca4818.t1.distinguish` — term «дисконттау мөлшерлемесі», second term «тәуекелсіз пайыздық мөлшерлеме», accounting_ifrs, mined

> **user:** Дисконттау мөлшерлемесі мен тәуекелсіз пайыздық мөлшерлеменің айырмашылығы неде?
>
> **assistant:** Тәуекелсіз пайыздық мөлшерлеме – ешқандай несиелік тәуекелі жоқ, ең сенімді активтерден күтілетін кірістілік. Ал дисконттау мөлшерлемесі – болашақтағы ақша ағындарын қазіргі құнға келтіру үшін қолданылатын пайыздық көрсеткіш. Ол көбінесе тәуекелсіз мөлшерлемені негізге алады, бірақ оған нақты активтің немесе жобаның тәуекелділігін көрсететін қосымша үстемелер қосылады.

**A3.** `d1.kdif_ar_2021.p00011.1cdc2e.t1.distinguish` — term «жарна мөлшерлемесі», second term «күнтізбелік жарна», insurance, mined

> **user:** Жарна мөлшерлемесі мен күнтізбелік жарнаның айырмашылығы неде?
>
> **assistant:** Жарна мөлшерлемесі – қорға төленетін соманы есептеу үшін қолданылатын пайыздық немесе үлестік көрсеткіш. Ол көбінесе банктің тәуекел деңгейіне қарай бекітіледі. Ал күнтізбелік жарна – осы мөлшерлемеге сәйкес есептеліп, белгілі бір уақыт аралығында қорға тұрақты түрде аударылатын нақты ақшалай төлем.

### name_term

**A4.** `d1.law_insurance_activity.p00009.7b3cb1.t2.name_term` — term «сатып алу сомасы», insurance, legal_definition

> **user:** Клиент өмірді жинақтаушы сақтандыру шартын уақытынан бұрын тоқтатқан жағдайда, компания оған қайтарып беруге міндетті қаражат көлемі қалай аталады?
>
> **assistant:** Бұл – сатып алу сомасы. Ол клиенттің полистен бас тартып, келісімді үзген кезде алуға құқылы қаражатын білдіреді.

**A5.** `d1.kegoc_fs_2024.p00108.d4d0cf.t2.name_term` — term «күрделі инвестициялар», corporate_finance_risk, mined

> **user:** Компанияның өндірістік қуатын арттыру мақсатында жаңа жабдықтар сатып алуға немесе ғимараттарды жаңғыртуға жұмсайтын ұзақ мерзімді қаражаты қалай аталады?
>
> **assistant:** Бұл – күрделі инвестициялар. Олар компанияның бір жылдан астам уақыт пайдаланылатын активтерін құруға, кеңейтуге және жұмыс жағдайында сақтауға бағытталады.

**A6.** `d1.kdif_ar_2025.p00041.53bc90.t2.name_term` — term «макропруденциалдық құрал», monetary_macro, mined

> **user:** Қаржы жүйесіндегі жалпы тәуекелдерді шектеуге, дағдарыстардың алдын алуға және тұтас банк секторының тұрақтылығын сақтауға бағытталған реттеу шарасы қалай аталады?
>
> **assistant:** Бұл – макропруденциалдық құрал. Ол жекелеген банктерді емес, тұтас қаржы нарығын қорғау үшін қолданылады және несиелеудің шамадан тыс өсуі немесе қаржылық көпіршіктер сияқты жүйелік қатерлерді азайтуға көмектеседі.

### explain_in_context

**A7.** `d1.kazakhtelecom_ar_2022.p00305.24a8df.t3.explain_in_context` — term «тоқтатылған қызмет», accounting_ifrs, mined

> **user:** Мәтін үзіндісі: «Сатуға шығында активтің кетуіне тікелей қатысты қосымша шығындар болып табылады және пайдаға салық бойынша шығыстан және қаржыландыру бойынша шығындардан тұрады. Сатуға арналған объектіні жіктеу критериі …» *(excerpt from `kazakhtelecom_ar_2022.kk.p00305`, 145 words, shortened here)*
>
> Мәтінде «тоқтатылған қызмет» нені білдіреді?
>
> **assistant:** Мұнда тоқтатылған қызмет – ұйымның жұмысын тоқтатқан немесе сатуға арналған бөлігінің қаржылық көрсеткіші. Мәтінге сәйкес, бұл бөлімнің кірісі мен шығысы компанияның негізгі жалғасатын жұмысына араластырылмайды. Оның салық төленгеннен кейінгі таза пайдасы немесе залалы есепте жеке жолмен ұсынылады.

**A8.** `d1.eurasia_insurance_fs_2024.p00049.0dbd72.t3.explain_in_context` — term «кері РЕПО», capital_markets, mined

> **user:** Мәтін үзіндісі: «2024 жылғы 31 желтоқсандағы және 2023 жылғы 31 желтоқсандағы жағдай бойынша барлық ақша қаражаты мен оның баламалары кредиттік тәуекел деңгейінің 1-сатысына жатқызылды. 2024 жылғы 31 …» *(excerpt from `eurasia_insurance_fs_2024.kk.p00049`, 128 words, shortened here)*
>
> Мәтінде «кері РЕПО» нені білдіреді?
>
> **assistant:** Мұнда кері РЕПО – Топтың қор биржасында бос қаражатын басқа қатысушыларға уақытша беру операциясы. Бұл мәміле бойынша орналастырылған ақшаның кепілі ретінде Қазақстан мен АҚШ қаржы министрліктерінің және басқа да ұйымдардың облигациялары қолданылған.

**A9.** `d1.baiterek_ar_2023.p00276.96f41d.t3.explain_in_context` — term «еурооблигациялар», capital_markets, mined

> **user:** Мәтін үзіндісі: «(мың қазақстандық теңгемен) 2023 ж. 2022 ж. Операциялық қызметтен ақша ағындары 26 244,969,287 мың теңге сомасына (2022 жыл: 132,166,104 мың теңге) лизинг заттары мен қаржылық …» *(excerpt from `baiterek_ar_2023.kk.p00276`, 84 words, shortened here)*
>
> Мәтінде «еурооблигациялар» нені білдіреді?
>
> **assistant:** Мұнда еурооблигациялар – холдингтің халықаралық нарықтан қарыз алу үшін шығарған бағалы қағаздары. Мәтін бойынша компания 500 миллион АҚШ доллары көлемінде осындай қағаздарды орналастырып, одан түскен қаражатты пайдаланған.

### passage_question

**A10.** `d1.nbk_fsr_2025.p00153.1c770c.t4.passage_question` — term «ағымдағы міндеттемелер», accounting_ifrs, mined

> **user:** Мәтін үзіндісі: «(6.3- график). 6.3-график Банктер ең төменгі резервтік талаптарды айтарлықтай қормен орындауды жалғастырды Дереккөзі: ЕДБ деректері Ескертпе: резервтік активтер – банктердің ҚРҰБ-тағы корреспонденттік шоттарындағы ұлттық валютадағы …» *(excerpt from `nbk_fsr_2025.kk.p00153`, 121 words, shortened here)*
>
> Мәтін бойынша банктердің өтімділігінің қолайлы қоры не үшін қажет?
>
> **assistant:** Өтімділіктің қолайлы қоры банктерге қысқа мерзімді кезеңде өздерінің ағымдағы міндеттемелерін кедергісіз өтеуге мүмкіндік береді. Бұл қор жоғары өтімді активтерден құралады және депозиттерді қайтару сияқты ең осал міндеттемелерді уақытылы жабуды қамтамасыз етеді.

**A11.** `d1.kdif_fs_2023.p00034.623b15.t3.passage_question` — term «валюталар айырбастаудың нарықтық бағамы», monetary_macro, mined

> **user:** Мәтін үзіндісі: «Бастапқы танығанда шетел валютасындағы операция, операция жасалған күнгі жағдай бойынша валюталар айырбастаудың нарықтық бағамын анықтау және қолдану тәртібін реттейтін Қазақстан Республикасы нормативтік-құқықтық актісіне сәйкес анықталған, …» *(excerpt from `kdif_fs_2023.kk.p00034`, 123 words, shortened here)*
>
> Мәтін бойынша есепті кезеңнің соңында шетел валютасындағы монетарлық баптарға валюталар айырбастаудың нарықтық бағамын қолданудың салдары қандай?
>
> **assistant:** Бағамды қолдану арқылы монетарлық баптардың теңгемен есептелген құны жаңартылады. Нарықтағы бағамның өзгеруіне байланысты туындаған ауытқулар бағам айырмасы ретінде компанияның пайдасы немесе шығыны құрамында көрсетіледі.

**A12.** `d1.law_securities_market.p00003.302f7b.t3.passage_question` — term «инсайдер», capital_markets, legal_definition

> **user:** Мәтін үзіндісі: «31) инвестициялық жоба – инвестициялаудан белгілі бір нәтижелерге қол жеткізуге бағытталған және инвестицияларды көздейтін, сондай-ақ белгілі бір уақыт мерзімі ішінде іске асырылатын және аяқталған сипаты …» *(excerpt from `law_securities_market.kk.p00003`, 128 words, shortened here)*
>
> Мәтінге сүйенсек, тұлғаның инсайдер қатарына жатуы үшін қандай басты шарт орындалуы қажет?
>
> **assistant:** Мәтін бойынша тұлғаның инсайдерлік ақпаратқа қол жеткізе алу мүмкіндігі болуы шарт. Басқа ұғымдардан айырмашылығы, бұл жерде адамның қызмет түрі емес, нақты сол жабық мәліметтерді білу немесе алу мүмкіндігі негізге алынады.

### define

**A13.** `d1.law_securities_market.p00003.302f7b.t4.define` — term «инсайдер», capital_markets, legal_definition

> **user:** Инсайдер дегеніміз кім?
>
> **assistant:** Инсайдер – компанияның ішкі, көпшілікке жарияланбаған құпия ақпаратына қызметіне немесе лауазымына байланысты қол жеткізе алатын тұлға. Нарық ережелеріне сәйкес, бұл адамдарға ондай деректерді жеке мүддесі үшін бағалы қағаздар саудасында пайдалануға қатаң тыйым салынады.

**A14.** `d1.vtb_kz_fs_2024.p00084.3c552e.t4.define` — term «акцияға базалық пайда», accounting_ifrs, mined

> **user:** Акцияға базалық пайда деген не?
>
> **assistant:** Акцияға базалық пайда – компанияның таза пайдасының бір жай акцияға шаққандағы үлесін көрсететін көрсеткіш. Ол артықшылықты акциялар бойынша дивидендтерді шегергеннен кейінгі пайданы айналыстағы жай акциялардың орташа өлшенген санына бөлу арқылы анықталады. Бұл инвесторлар үшін компанияның кірістілігін бағалайтын негізгі өлшем.

**A15.** `d1.kdif_ar_2021.p00011.1cdc2e.t3.define` — term «жарна мөлшерлемесі», insurance, mined

> **user:** Жарна мөлшерлемесі дегеніміз не және ол қалай қолданылады?
>
> **assistant:** Жарна мөлшерлемесі – сақтандыру қорына төленетін жарнаның көлемін анықтауға арналған пайыздық көрсеткіш. Ол ұйымның қаржылық жағдайы мен тәуекел тобына қарай есептеледі. Тәуекелі жоғары банктер қорға көбірек қаражат аударуы үшін оларға жоғары мөлшерлеме белгіленеді.

### Rejected (5 of the 6 code rejections)

The critic rejected none, so all five are code rejections. R1, R4 and R5 are false positives of the name_term check (item 6 in section 6); R2 and R3 are right: the task never names the term.


**R1.** `d1.law_banks_2026.p00002.d7bc42.t2.name_term` — term «банк холдингі» — rejected by code: name_term: the question contains the term

> **user:** Уәкілетті органның рұқсатымен банк акцияларының жиырма бес пайызынан астамын сатып алып, оның шешімдеріне ықпал ететін заңды тұлғаны қалай атайды?
>
> **assistant:** Мұндай заңды тұлға банк холдингі деп аталады. Ол өзінің иелігіндегі үлкен үлесі арқылы банкті басқаруға және оның стратегиялық бағыттарын айқындауға тікелей немесе жанама түрде қатысу құқығына ие болады.

**R2.** `d1.kazakhtelecom_ar_2022.p00431.2cf459.t3.passage_question` — term «жиынтық кіріс туралы шоғырландырылған есеп» — rejected by code: term not in the task

> **user:** Мәтін бойынша компания артықшылықты акциялар бойынша есептелген белгіленген дивидендтерді неге міндеттеме ретінде қарастырып, шығыс ретінде таниды?
>
> **assistant:** Өйткені артықшылықты акциялар құрамдастырылған қаржы құралдарына жатады және олар бойынша дивиденд мөлшері жарғыда нақты бекітілген. Сондықтан компания оларды төлеуді өзінің міндеттемесі деп санайды және оған байланысты төлемдерді есепте пайыздар бойынша шығыс ретінде көрсетеді.

**R3.** `d1.baiterek_ar_2023.p00276.96f41d.t4.passage_question` — term «еурооблигациялар» — rejected by code: term not in the task

> **user:** Мәтін бойынша холдинг жаңа бағалы қағаздарды шығарудан түскен қаражатты қандай мақсатқа жұмсады?
>
> **assistant:** Холдинг бұл қаражатты өзінің бұрынғы қарыздық міндеттемелерін жабуға пайдаланды. Нақтырақ айтқанда, тартылған ақша 2012 жылы шығарылған ескі қарыз қағаздарын ішінара және мерзімінен бұрын сатып алуға бағытталды.

**R4.** `d1.acb_fs_2025.p00155.629168.t2.name_term` — term «мемлекеттік бюджет» — rejected by code: name_term: the question contains the term

> **user:** Мемлекеттің өз функцияларын орындау үшін салықтардан және басқа да міндетті төлемдерден жинайтын, сондай-ақ зейнетақы, білім беру сияқты мақсаттарға жұмсайтын негізгі қаржы жоспары қалай аталады?
>
> **assistant:** Бұл – мемлекеттік бюджет. Ол елдің белгілі бір уақыт кезеңіне арналған негізгі қаржылық құжаты болып табылады және мемлекеттің барлық кірістері мен шығыстарын біріктіреді.

**R5.** `d1.eurasia_insurance_fs_2025.p00054.eb9874.t2.name_term` — term «шартта көзделген қызметтер маржасы» — rejected by code: name_term: the question contains the term

> **user:** Сақтандырушы компания шартты бастапқы тану кезінде есептейтін, бірақ бірден кіріс ретінде көрсетпей, болашақта қызмет көрсетілген сайын біртіндеп пайдаға айналдыратын іске асырылмаған табыс қалай аталады?
>
> **assistant:** Бұл – шартта көзделген қызметтер маржасы. Ол сақтандыру компаниясының болашақ кезеңдерде сақтандыру қызметтерін ұсынғаны үшін алатын күтілетін таза пайдасын білдіреді және қызмет көрсетілген уақытқа қарай пайда немесе залал құрамында танылады.


### The misread example (accepted by the critic)

**P1.** `d1.air_astana_fs_h1_2026.p00046.f95b74.t3.explain_in_context` — term «кепілдік салым», banking (miner's field), mined

> **user:** Мәтін үзіндісі: «Несиелік тәуекел - бұл контрагенттердің келісімшарттық міндеттемелерін орындамауы және Топтың осыған байланысты шығынға ұшырау тәуекелі. Топтың саясаты - тек несиеге …» *(excerpt from `air_astana_fs_h1_2026.kk.p00046`, 150 words, shortened here)*
>
> Мәтінде «кепілдік салымдар» нені білдіреді?
>
> **assistant:** Бұл мәтінде кепілдік салымдар контрагенттердің өз міндеттемелерін орындамай қалу тәуекелін төмендету үшін алынған ақшалай кепілді білдіреді. Егер серіктес шартты бұзса, компания осы салым есебінен ықтимал шығындарын өтей алады.


## 6. My reading of 30 accepted examples

A stratified sample (6 per task type, seed 20261219), each read against its excerpts and the legal definition the writer saw.

| | of 30 |
|---|---:|
| Grounded: nothing the excerpts and textbook finance do not support | 28 |
| Correct | 28 |
| Natural Kazakh (no calque or garbled phrase in the writer's own text) | 28 |

The 2 not grounded or not correct:

- **Misreading** (`d1.air_astana_fs_h1_2026.p00046.f95b74.t3.explain_in_context`, «кепілдік салымдар»). The excerpt lists «ақша қаражаттары, кепілдік салымдар мен дебиторлық берешек» as the Group's own financial assets that carry credit risk. The answer says the deposits are collateral the Group *receives* from counterparties, mixing them up with «жеткілікті кепіл алу» earlier in the excerpt. The critic accepted it.
- **Unsupported detail** (`d1.tax_code_2026.p00422.18d277.t2.name_term`, «тікелей иелену»). The answer adds that the owner «нақты құрылтайшы ретінде танылады», which neither the definition nor finance usage supports.

The 2 language problems: in `d1.nbk_fsr_2025.p00168.8b40b1.t4.passage_question` the answer repeats a garbled clause of the source («кепілсіз тұтыну кредиттерін күнтізбелік 90 күннен астам мерзімге кешіктіріп беруге тыйым салды»); in `d1.air_astana_fs_h1_2026.p00011.aa297b.t3.define` «функционалдық ақша бірлігі» stands for «функционалдық валюта».

Problems that do not make an example wrong, but weaken the data:

1. **Little variety in wording.** 46 of 50 distinguish questions are «X мен Y-тың айырмашылығы неде?», 37 of 45 explain_in_context questions «Мәтінде «X» нені білдіреді?», 29 of 32 name_term questions end «қалай аталады?», and 27 of 32 name_term answers start «Бұл – …». The writer copies the one example per type in `writer_v1`. A model trained on 3,400 such examples learns a few templates. No distinguish task asks which of two terms fits a situation, though the prompt allows it, and that is the near-synonym skill Track A tests most.
2. **Weak contrasts in distinguish.** The suggested second term comes from the same or a neighbouring passage of the same source, which often gives a related but not confusable term: «міндетті зейнетақы жарналарының салымшысы» vs «… мөлшерлемесі» (a person vs a rate), «жарна мөлшерлемесі» vs «күнтізбелік жарна». Pairs the writer chose itself were better («дисконттау мөлшерлемесі» vs «тәуекелсіз пайыздық мөлшерлеме», «акцияға базалық пайда» vs «акцияға бөлінген пайда»).
3. **passage_question drifts to reading comprehension.** About a third of them can be answered by finding a sentence (which measures were taken, what the money was spent on), without understanding the term.
4. **Generic or off-field mined terms.** «ішкі нарық», «мемлекеттік бюджет», «шетел валютасы», «экспорт», and from the Social Code «жұмыссыз». The miner also assigns some fields by the document rather than the term: «кепілдік салым» (Air Astana statements) as banking, «ішкі нарық» (KMG report) as monetary_macro.
5. **The critic rejected nothing** (0 of 169), and it missed the misreading above. As in Track A's pilot, where DeepSeek passed 30 of 32, a cheap critic told to be lenient passes almost everything. By my reading about 2 in 30 (7%) accepted examples have an error of fact.
6. **The name_term check is too strict for multi-word terms.** All 4 of its rejections are false positives: the question repeated only one generic word of the term («банк» in «банк холдингі», «мемлекет» in «мемлекеттік бюджет», «қызмет» in «шартта көзделген қызметтер маржасы», «зейнетақы» in «міндетті зейнетақы жарналарының салымшысы»).
7. **A legal-definition extraction bug, fixed after the pilot.** In «5) X (бұдан әрі – Y) – definition» the item was split at the dash inside the brackets, so the definition began with «Y) – ». One pilot term was affected («әлеуметтік аударымдарды төлеуші»; its tasks are still correct). `terms.py` now cuts that remainder, with a test; the pilot's queue was built before the fix.

## 7. Changes I propose before batch-01

Prompts (each a new version file; the v1 files stay):

1. **writer_v2: variety.** For each task type give three or four question forms and two or three answer openings, and ask the writer to use a different one for each task. Better, `term_queue.py` assigns a seeded form id per task, the prompt lists the forms, and code checks that the user turn follows the assigned form. For distinguish, at least half the tasks describe a short situation and ask which of the two terms fits it, then explain why.
2. **writer_v2: second term.** The writer chooses the second term itself, from terms a learner could confuse with the first (same kind of thing: two rates, two reserves, two kinds of security). The queue's neighbouring term becomes a hint only. Optionally the miner returns one or two confusable terms per term (as Track A's `mine_v2` did).
3. **writer_v2: passage_question.** The answer must use what the term means, not only a sentence of the excerpt; ask «why» or «what follows», never «which measures» or «what for».
4. **Three tasks per term** (`tasks_per_term: [3, 3]`). 3.4 accepted per term × 1,150 terms gives ~3,900 examples, more than the ~3,400 agreed. Three gives ~3,400 at ~$21 instead of ~$24.
5. **mine_v2:** reject generic economy words (ішкі нарық, экспорт, мемлекеттік бюджет) unless the passage explains a financial mechanism, and define the eight fields by the term's meaning, not the document. Re-mining costs about $0.08 per 400 passages.
6. **critic_v2:** for explain_in_context and passage_question, check every claim about the excerpt against its sentences («who receives / who places», «asset / liability»), and reject a misreading as WRONG_ANSWER. Then measure on batch-01 how many it rejects; if it stays near zero, a stronger critic for those two types only costs little (the critic is 3% of spend).

Code and config:

7. name_term check: reject only when the question contains the term's head word or at least half of its content words, not any one word.
8. Avoided-term warning: match «қайтарым» as a whole word so «қайтарымсыз» is not flagged.
9. Leak threshold: 0.21 (section 4), once you approve it.
10. Writer reasoning effort: try `low` on 10 terms. Reasoning is 75% of the writer's output tokens; if quality holds, cost per term drops by roughly half.
11. Thin fields: monetary_macro, insurance and pensions_social cannot reach 8% from the current pool. Either add sources (NBK press releases and inflation reviews, ARDFM insurance explainers, more insurers' statements) or accept and report the shortfall.

