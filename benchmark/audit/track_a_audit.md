# Track A audit (pre-freeze), 150 items

- **Auditor:** Claude (Opus 5.5), acting as an independent auditor. I did not write or curate these items.
- **Date:** 2026-12-14.
- **Input:** `benchmark/track_a/final/items.jsonl` at commit ce5f683.
- **Rules applied:** style guide §2 and the §8 Track A critic block, plus the checklist in the audit brief.
- **Method:** I read all 150 items by hand. I also ran some read-only code checks: key length rank, shared roots between stem and key, loan-word mixing, Latin letters, and items labelled interpret_in_context that have no excerpt.
- **What did not happen:** no paid calls, no edits to items, nothing committed.

> **Status after audit-01 (2026-12-14):** the fixes are in `final/` (see the audit-01 section of `track_a/final/CURATION.md`).
> - 10 MAJOR items fixed, 6 dropped (#17, #25, #33, #92, #94, #102); final/ now has 144 items.
> - Seven term pairs made consistent.
> - Letters re-shuffled with seed 20261214, giving 36 per letter.
> - `#n` below is the line number at ce5f683; the "fixed" column gives the new number.
> - MINOR items, Kazakhstan-specific items and coverage labels were left for the native reviewer.

`#n` is the item's line number in items.jsonl at ce5f683. Items marked **(unsure)** are judgement calls for the native reviewer.

## 1. Counts

| Severity | Items |
|---|---|
| CRITICAL | **0** |
| MAJOR | **16** |
| MINOR | **66** (about 30 of them are only "easy / transparent") |
| Clean | **68** |

- **CRITICAL: none.** I found no item whose key is wrong. #107 is the closest: an expert could defend «Инвестициялық шектеу» there. I list it as MAJOR, possibly CRITICAL.
- **Arithmetic:** the one calculation item (#80, equity method) is correct: 100 + 0.5·20 − 0.5·10 = 105.
- **Clean items:** 1, 8, 11, 12, 13, 18, 19, 20, 21, 23, 24, 26, 28, 30, 34, 36, 37, 39, 40, 41, 42, 43, 44, 45, 46, 48, 51, 53, 55, 56, 59, 60, 64, 67, 68, 71, 72, 73, 74, 75, 81, 85, 88, 93, 96, 97, 110, 112, 114, 115, 116, 118, 119, 120, 123, 125, 128, 129, 132, 133, 134, 136, 137, 138, 139, 140, 145, 147.

## 2. Findings

| # | item_id | field | severity | category | problem | suggested fix | fixed (audit-01) |
|---|---|---|---|---|---|---|---|
| 3 | `kase_ar_2025.kk.p00044.c1` | capital_markets | MAJOR | give-away | Stem «өтеу мерзімі бір жылдан асатын» is the everyday meaning of the key «Ұзақмерзімді»; A («Қысқамерзімді») is its everyday opposite, and «Fitch сияқты халықаралық агенттіктер» rules out B (scoring is done by lenders). A layperson gets D. | Ask about the rating outlook, or about the difference between the issuer rating and the issue rating, with «… кредиттік рейтинг» options that all share one horizon. Or drop the item. | **fixed** (now #3) |
| 6 | `ardfm_insurance_market_reform_2026.kk.p00032.c1` | insurance | MAJOR | test-wise cue | The key is the only balanced, «both» option («нормативтерді орындауымен қатар … қатерлерін де»); A, B and C all carry absolute words («толықтай», «тыйым салып», «ғана»). Test-wise elimination solves it. | Make the distractors moderate too: for example compliance-based supervision with fixed formulas, or supervision triggered only by complaints. Remove the absolute words. | **fixed** (now #6) |
| 17 | `ardfm_insurance_market_reform_2026.kk.p00033.c1` | banking | MAJOR | term (unsure) | The key «Реттеу ортасы» means "regulatory environment" in ordinary Kazakh. It is not a recognisable name for a regulatory sandbox, so an expert who knows the concept may not find it among the options and will answer by elimination. CURATION also flags this. | The native reviewer should confirm the established term (the passage has «реттеудің ерекше режимі»; «реттеушілік құмсалғыш» also occurs). Use it, or drop the item. | **dropped** |
| 25 | `halyk_ar_2023.kk.p00099.c2` | banking | MAJOR | trivial distractors | «Клиенттер белгіленген мерзімде қайтаруға тиіс бұл қаражат» is everyday loans, and «Несие портфелі» is the only option about loans. «Баланс валютасы» and «Ақшалай қаражат» are easy to rule out. | Ask something that needs accounting knowledge, for example where the loan-loss allowance is shown (netted against the loan portfolio), with real asset and contra-asset lines as options. | **dropped** |
| 33 | `kase_ar_2025.kk.p00085.c2` | monetary_macro | MAJOR | give-away | «Бағалардың … жалпы пайыздық өсімі» is what «инфляция» means in everyday Kazakh. B (base rate) and D (real GDP growth) are not price measures, so only C (CPI) is a real contender. Already noted as easy in CURATION. | Drop it (inflation already has 4 other items: #87, #90, #134, #139), or test headline vs core vs CPI-level distinctions. | **dropped** |
| 50 | `ardfm_insurance_market_reform_2026.kk.p00003.c1` | insurance | MAJOR | trivial distractors (unsure) | «Табыстылық» and «Өтімділік» do not describe payouts divided by premiums, and «Залалдылық» (залал = loss) matches «сақтандыру төлемдері» by its word parts. Only D (expense ratio) competes. | Replace A and C with combined ratio («құрама коэффициент») and the reserve adequacy ratio, or the claims frequency rate. | **fixed** (now #47) |
| 58 | `enpf_ar_2025.kk.p00044.c1` | capital_markets | MAJOR | give-away | «Купоны базалық көрсеткіштің мәніне қарай қайта есептелетін» is the everyday meaning of «Өзгермелі» (changing), and B «Белгіленген» (fixed) is its opposite. No finance knowledge is needed. | Keep the two coupon formulas in the stem but drop the explanatory clause, and add an inflation-indexed (linker) option so that «инфляция + 2,5%» needs thought. | **fixed** (now #55) |
| 92 | `nbk_mpr_2026_08.kk.p00007.c1` | public_finance_tax | MAJOR | give-away + local | «Тек бекітілген объектілерді қаржыландыруға» is the everyday meaning of «нысаналы» (targeted), and «қайтарымсыз» rules out D. The real confusion, B «кепілдендірілген трансферт», is a Kazakhstan National Fund rule (guaranteed vs targeted transfer), so it is OUTSIDE_KNOWLEDGE. It also mirrors #96. CURATION flagged it as easy. | Drop it, or remove «Ұлттық қорынан» and the purpose clause. It would still be close to #96. | **dropped** |
| 94 | `otbasy_ar_2025.kk.p00023.c1` | banking | MAJOR | term not needed | «Бастапқы жарна» (down payment) has the same meaning in everyday Kazakh, which §8 lists as an ERROR, and the options repeat «Ипотека рәсімдеу кезінде». Anyone who has heard of a mortgage answers B. | Drop it, or test a less transparent term from the same passage. | **dropped** |
| 102 | `enpf_ar_2025.kk.p00011.c8` | monetary_macro | MAJOR | not a finance term | The stem is the school-maths definition of a median, and the key «Медиандық жалақы» repeats the word. No finance knowledge is involved. | Drop it, or ask why NBK or ENPF report the median wage rather than the mean (it resists skew), with distractors that are other wage measures. | **dropped** |
| 103 | `enpf_ar_2025.kk.p00013.c4` | pensions_social | MAJOR | stem rules out distractors + local | «Мемлекеттік бюджет қаражаты есебінен» rules out A (funded) and C (voluntary) by everyday meaning. B vs D then depends on Kazakhstan design: the Kazakh basic pension also depends on years of participation since 2018, and «solidarity» means PAYG from contributions in general finance, not budget-funded. | Ask about the PAYG vs funded distinction (financed by current workers' contributions), with distractors that are both funded and unfunded. | **fixed** (now #97) |
| 105 | `enpf_ar_2025.kk.p00039.c1` | pensions_social | MAJOR | stem rules out / off-dimension | «Нарықты басып озуға тырыспай» rules out C (active) by the stem's own words. B (trust management) and D (external management) are on a different dimension (who manages, not how), so the key is the only option of the right kind. | Make all options management styles: index/passive, active, smart beta (factor), enhanced indexing. Drop «басып озуға тырыспай». | **fixed** (now #99) |
| 107 | `enpf_ar_2025.kk.p00048.c2` | pensions_social | MAJOR | possible 2nd answer (unsure; could be CRITICAL) | «Басқарушы артығын сатып, үлесті қайтадан 20%-ға түсіреді» also describes curing a breach of a 20% investment limit, so D «Инвестициялық шектеу» can be defended. «Бекітілген» does not say whether 20% is a target or a ceiling. | Show rebalancing in both directions: the weight also falls to 17% and the manager buys back up to 20%. Or replace D. | **fixed** (now #101) |
| 111 | `halyk_ar_2023.kk.p00069.c3` | banking | MAJOR | answerable by reading | The stem names the numerator (salaries, IT, rent) and the denominator («операциялық қызметтен түскен жалпы кіріс»). The key is a literal description that matches both. C (interest costs) and D (net profit) are ruled out because salaries are obviously neither. The option is a description, not a term. | Use the term («шығындар/кірістер коэффициенті», CIR) and term options (cost of risk, NIM, ROA), or give two banks' figures and ask which ratio shows efficiency. | **fixed** (now #105) |
| 113 | `halyk_ar_2023.kk.p00308.c8` | insurance | MAJOR | key paraphrases stem | «Есепті кезеңде болған, алайда … шағымдар … түспеген» is a word-for-word paraphrase of «Орын алған, бірақ мәлімделмеген», so a layperson matches the stem to the key. A is the mirror wording and needs only careful reading. CURATION flagged it as easy. | Describe IBNR by how it is estimated (actuarial triangles, claims development, late reporting in liability lines) without the «occurred / not reported» wording. | **fixed** (now #107) |
| 149 | `otbasy_ar_2025.kk.p00250.c8` | corporate_finance_risk | MAJOR | count gives it away | The stem lists three roles (business units, risk/compliance, internal audit) and the key starts with «Үш». The critic flagged this and the pipeline kept it. «Төрт көз» keeps a number among the options but is still countable. | Describe only the second line's role and ask which line it is, with «Бірінші/Екінші/Үшінші қорғаныс желісі» plus «Тәуекел-тәбет шеңбері» as options. | **fixed** (now #143) |
| 2 | `halyk_ar_2023.kk.p00322.c1` | accounting_ifrs | MINOR | easy | Stem «болашақ кезеңдерде» is the everyday sense of «кейінге қалдырылған», and «қаржылық жағдай туралы есепте» rules out C and D (P&L items) for anyone who knows the statement names. | Optional: use options that are all balance-sheet items. | not changed (now #2) |
| 4 | `kaztransoil_ar_2023.kk.p00580.c1` | corporate_finance_risk | MINOR | weak distractors | «Қаржы ұйымы … төлеуге міндеттенеді» rules out C (cash deposit) and D (pledge of property), since neither is a financial institution's promise. Only B (documentary letter of credit) competes. | Optional: use standby letter of credit vs bank guarantee vs surety bond («кепілгерлік»). | not changed (now #4) |
| 5 | `otbasy_ar_2025.kk.p00016.c1` | banking | MINOR | easy | Islamic finance: B (mortgage) and D (housing savings) do not involve an interest ban, so only A competes. | Optional: use murabaha, ijara and sukuk as options for a single Islamic instrument. | not changed (now #5) |
| 7 | `enpf_ar_2025.kk.p00090.c1` | pensions_social | MINOR | wording | Options mix «табыс» (key) and «кіріс» (A) for "income". «Сыйақы» also means interest (§2), although «активтерді басқарғаны үшін» disambiguates it. The field is pensions, but it tests fee accounting. | Use one word for income across the options. | term: «табыс» → «кіріс» in the options (now #7) |
| 9 | `kaztransoil_ar_2023.kk.p00463.c2` | accounting_ifrs | MINOR | transparent | Stem «қолданудан» ≈ key «Пайдалану». The key is also the only «құндылық» option; the others are «құн». | Optional: «Пайдаланудан алынатын құн». | not changed (now #9) |
| 10 | `nbk_mpr_2025_11.kk.p00025.c2` | capital_markets | MINOR | transparent | «Дефолтқа ұшырау ықтималдығы … жоқ» ≈ «Тәуекелсіз». The key is the only option that is a curve. | Optional: make B and D curves too (spread curve, forward curve). | not changed (now #10) |
| 14 | `ardfm_insurance_market_reform_2026.kk.p00015.c2` | insurance | MINOR | local / weak distractors | Europrotocol is kept as general knowledge, and the app procedure is Kazakhstan-specific. C (deductible) and D (subrogation) are not settlement procedures. Check that «Тікелей реттеу» (direct settlement) is not read as a second key. | Native reviewer. | not changed (now #14) |
| 15 | `ardfm_insurance_market_reform_2026.kk.p00017.c2` | insurance | MINOR | context cue | The excerpt's «заманауи әдістері» points to the only modern, market-consistent option. A, B and C are all crude methods. | Optional. | not changed (now #15) |
| 16 | `ardfm_insurance_market_reform_2026.kk.p00027.c2` | public_finance_tax | MINOR | transparent + term | «Үкімет органдары мен коммерциялық компаниялардың» is the key's word parts. Coinsurance is «Бірлескен сақтандыру» here but «Ортақ сақтандыру» in #150. | Use one term for coinsurance across items. | term: «Бірлескен» → «Ортақ сақтандыру» (now #16) |
| 22 | `enpf_ar_2025.kk.p00091.c1` | accounting_ifrs | MINOR | easy / mirror | «Активтерінің құнынан … міндеттемелерін шегергеннен» is the textbook definition, and C «Жалпы активтер» is ruled out by the stem. It mirrors #13 (each item uses the other's key as a distractor). | Optional. | not changed (now #21) |
| 27 | `halyk_ar_2023.kk.p00235.c1` | accounting_ifrs | MINOR | precision (unsure) | The stem gives the IFRS 9 definition of a credit loss (cash shortfall discounted at the original EIR). ECL is its probability-weighted expectation. Only «түсуі ықтимал» carries the "expected" part. | Add «ықтималдықпен өлшенген» to the stem. | not changed (now #25) |
| 29 | `halyk_ar_2023.kk.p00247.c2` | corporate_finance_risk | MINOR | easy / overlap | Dividends is a basic term, and the excerpt adds nothing. D is the definition of treasury shares, which is the key of #28. | Optional: replace D. | not changed (now #27) |
| 31 | `kase_ar_2025.kk.p00031.c1` | capital_markets | MINOR | transparent | «Тек … шектеулі тобына» ≈ «Жеке». D (IPO) is weak because of «жария» (the CURATION warning still holds). | Optional. | not changed (now #29) |
| 32 | `kase_ar_2025.kk.p00031.c2` | capital_markets | MINOR | term | The key «Капиталдандыру» has no «нарықтық». §2 lists the word only for interest capitalisation. | Use «Нарықтық капиталдандыру». | not changed (now #30) |
| 35 | `kaztransoil_ar_2023.kk.p00459.c1` | accounting_ifrs | MINOR | easy | The stem («бірден шығысқа жазылмай, жыл сайын біртіндеп») defines depreciation, and «100 млн теңге» is unused. | Optional. | not changed (now #32) |
| 38 | `kaztransoil_ar_2023.kk.p00508.c1` | accounting_ifrs | MINOR | easy + subtype | The stem names «дисконт мөлшерлемесі», and only the key is about discounting. It is labelled interpret_in_context but has no excerpt. | Optional. | not changed (now #35) |
| 47 | `nbk_mpr_2026_08.kk.p00037.c1` | monetary_macro | MINOR | excerpt / scope | The excerpt says «жеке тұлғалардың депозиттеріндегі долларландыру», which points to the deposit-based options. The key says all bank-system deposits, while the excerpt says individuals. The excerpt carries a footnote artefact («22,3%-ға6»). | Key: «… депозиттердің жалпы көлеміндегі …» is fine. Consider dropping «Банк жүйесіндегі». | not changed (now #44) |
| 49 | `otbasy_ar_2025.kk.p00262.c1` | corporate_finance_risk | MINOR | cross-item term | The key «Тәуекел-аппетит» is a loan word. #125 and #149 use «Тәуекел-тәбет» for the same concept. | Pick one form across final/. | term: key → «Тәуекел-тәбет» (now #46) |
| 52 | `ardfm_insurance_market_reform_2026.kk.p00008.c1` | insurance | MINOR | transparent / term | «Екі мақсатты біріктіретін» (protection + savings) matches «Жинақтаушы» + «сақтандыру». Each distractor lacks one of the two goals. «Жарна» is used for the premium, while other items use «сыйлықақы». | Optional. | term: «жарна» → «сыйлықақы» in the stem (now #49) |
| 54 | `ardfm_insurance_market_reform_2026.kk.p00027.c1` | insurance | MINOR | wording | The key uses «объектілер» and «нысандар» for the same thing in one phrase. D is the international meaning of «insurance penetration» (CURATION flag). | Use «объектілер» only. | not changed (now #51) |
| 57 | `enpf_ar_2025.kk.p00034.c1` | pensions_social | MINOR | easy | Real vs nominal return. «Инфляция деңгейіне түзетілген» points straight to the key. The real vs nominal distinction is also tested in #44 and appears among the options of #102. | Optional. | not changed (now #54) |
| 61 | `enpf_ar_2025.kk.p00156.c2` | pensions_social | MINOR | grammar | «Эталон портфель» should be the adjective form «Эталондық портфель», as in «эталондық үлес» elsewhere. | Use «Эталондық портфель». | term: key → «Эталондық портфель» (now #58) |
| 62 | `halyk_ar_2023.kk.p00078.c1` | banking | MINOR | cue + subtype | The key is the only option with two criteria joined by «немесе» (90 days OR doubtful). The item is labelled interpret_in_context but has no excerpt. | Optional: give the distractors two criteria too. | not changed (now #59) |
| 63 | `halyk_ar_2023.kk.p00232.c2` | banking | MINOR | length | The stem is about 40 words. | Optional: trim. | not changed (now #60) |
| 65 | `halyk_ar_2023.kk.p00306.c1` | accounting_ifrs | MINOR | easy | «Иеліктен шығару мәмілесі арқылы … өтеледі» is the IFRS 5 test almost verbatim, the stem explicitly rules out C and D, and A (held to maturity) is a financial-asset category, so it does not fit a building. | Optional. | not changed (now #62) |
| 66 | `halyk_ar_2023.kk.p00320.c1` | capital_markets | MINOR | easy | Coupon rate, flagged in CURATION. | Optional. | not changed (now #63) |
| 69 | `halyk_ar_2023.kk.p00365.c1` | banking | MINOR | precision | The stem («жай акциялар мен бөлінбеген пайда») describes CET1, which is part of Tier 1. With no CET1 option, the key holds. «Нормативтік капиталдың бөлігі» rules out D. | Optional: «… негізгі бөлігі». | not changed (now #66) |
| 70 | `halyk_ar_2023.kk.p00365.c2` | banking | MINOR | term (unsure) | «Тәуекелді ескере отырып есептелген активтер» is descriptive. The regulator's Kazakh name may be «тәуекел дәрежесі бойынша мөлшерленген активтер». | Native reviewer. | not changed (now #67) |
| 76 | `kase_ar_2025.kk.p00100.c1` | capital_markets | MINOR | easy | Primary market, flagged in CURATION. | Optional. | not changed (now #73) |
| 77 | `kase_ar_2025.kk.p00125.c1` | capital_markets | MINOR | local usage (unsure) | Using «бастапқы маржа мөлшерлемесі» for a collateral haircut follows KASE clearing usage. In general finance, initial margin and haircut are different things. | Native reviewer or a KASE glossary check. | not changed (now #74) |
| 78 | `kaztransoil_ar_2023.kk.p00060.c1` | corporate_finance_risk | MINOR | form cue | The key «EBITDA» is the only Latin acronym, and the stem spells out the acronym's parts (interest, taxes, depreciation). | Optional: add EBIT among the options, or use the Kazakh descriptive name. | not changed (now #75) |
| 79 | `kaztransoil_ar_2023.kk.p00268.c1` | corporate_finance_risk | MINOR | weak distractor | «Меморандум» is not binding and is weak. Futures are exchange-traded, so they do not fit a project-specific contract. | Optional: «Форвардтық келісімшарт» or «Take-or-pay» variants. | not changed (now #76) |
| 80 | `kaztransoil_ar_2023.kk.p00453.c1` | accounting_ifrs | MINOR | subtype / track fit | This is a calculation item (equity method) inside Track A. The key, 105, was checked by hand: 100 + 0.5·20 − 0.5·10. Every option explains its own rule in brackets, which turns the item into a check of that rule. It is labelled interpret_in_context but has no excerpt. | Keep, or move the calculation to Track B, where code computes the answer. | not changed (now #77) |
| 82 | `kaztransoil_ar_2023.kk.p00464.c3` | accounting_ifrs | MINOR | term | «Таратылу құны» here, while style guide §7.4 uses «тарату құны». | Pick one and record it in §2. | term: key → «Тарату құны» (now #79) |
| 83 | `kaztransoil_ar_2023.kk.p00479.c2` | pensions_social | MINOR | transparent / field | «Есепті кезеңдегі» ↔ «Ағымдағы» vs «Бұрынғы» (CURATION flag). This is IAS 19 accounting but is tagged pensions_social. | Optional. | not changed (now #80) |
| 84 | `kaztransoil_ar_2023.kk.p00491.c1` | public_finance_tax | MINOR | category | B (VAT offset) and C (refundable VAT) are amounts or mechanisms, not «тәртіп» (regimes), so only D is a true alternative regime. | Optional: «ҚҚС салынбайтын айналым» or «Кері өндіріп алу» variants. | not changed (now #81) |
| 86 | `kaztransoil_ar_2023.kk.p00570.c1` | public_finance_tax | MINOR | length / local | The key is the longest option (105 vs 95 characters). The excerpt describes the Kazakhstan feature of applying the rules whether or not the parties are related. | Optional. | not changed (now #83) |
| 87 | `nbk_mpr_2025_11.kk.p00004.c1` | monetary_macro | MINOR | easy | «Жалпы баға деңгейінің … төмендеуі» makes C (inflation) obviously wrong. Only D (disinflation) is a real test. | Optional. | not changed (now #84) |
| 89 | `nbk_mpr_2025_11.kk.p00007.c3` | public_finance_tax | MINOR | term / arguable (unsure) | «Квазибюджеттік сектор» follows the passage, but the common Kazakhstan term is «квазимемлекеттік сектор». Non-market development institutions can sit in the general government sector (A). | Native reviewer. | not changed (now #86) |
| 90 | `nbk_mpr_2025_11.kk.p00008.c1` | monetary_macro | MINOR | near-synonym (flagged) | B «Инфляциялық болжам» is close to the key. The stem's «экономикалық агенттердің … пікірі» separates them. | Optional. | not changed (now #87) |
| 91 | `nbk_mpr_2025_11.kk.p00018.c1` | monetary_macro | MINOR | broader distractor (unsure) | A «Жалпы инвестициялар» (gross investment) contains the key and adds inventories. The stem lists only fixed-capital items, so the key holds, but a careless expert could pick A. | Optional: replace A with «Таза инвестициялар». | not changed (now #88) |
| 95 | `otbasy_ar_2025.kk.p00041.c2` | corporate_finance_risk | MINOR | cross-item spelling | Option B «GAP-талдау» is Latin. #114 and #144 were changed to «ГЭП-талдау». | Use «ГЭП-талдау». | term: → «ГЭП-талдау» (now #90) |
| 98 | `otbasy_ar_2025.kk.p00212.c2` | banking | MINOR | not Kazakh term | All four options are English acronyms (LTV, LGD, PTI, DTI), so the item tests English abbreviations, not Kazakh terminology. | Optional: Kazakh names with the acronym in brackets on every option. | not changed (now #93) |
| 99 | `ardfm_insurance_market_reform_2026.kk.p00002.c4` | pensions_social | MINOR | length | The stem is about 40 words. B (accident insurance) is a narrower scheme. | Optional: trim. | not changed (now #94) |
| 100 | `ardfm_insurance_market_reform_2026.kk.p00032.c9` | insurance | MINOR | term (flagged) | ORSA as «Тәуекелдерді жеке бағалау» reads as "individual or private assessment". Stress testing (A) is part of ORSA. | Native reviewer. | not changed (now #95) |
| 101 | `enpf_ar_2025.kk.p00008.c1` | public_finance_tax | MINOR | easy | Personal income tax withheld from wages is everyday knowledge, and A (CIT) and C (VAT) are easy to rule out. | Optional. | not changed (now #96) |
| 104 | `enpf_ar_2025.kk.p00016.c4` | pensions_social | MINOR | easy / local | «Күнкөріс» is close to its everyday meaning, and «ең аз табысты» ≈ «ең төменгі». A (МРП/АЕК) is a Kazakhstan unit. | Optional. | not changed (now #98) |
| 106 | `enpf_ar_2025.kk.p00043.c1` | capital_markets | MINOR | term (flagged) | «Өтелуі тиіс орташа алынған кірістілік» for YTM is awkward. «Өтелгенге дейінгі кірістілік» is more natural. | Native reviewer. | not changed (now #100) |
| 108 | `enpf_ar_2025.kk.p00054.c2` | pensions_social | MINOR | easy | «Бүкіл кезең бойғы» ↔ «Жинақталған». | Optional. | not changed (now #102) |
| 109 | `enpf_ar_2025.kk.p00080.c9` | pensions_social | MINOR | weak distractor / local | B (dividend payment) is not kept by an asset manager. A fee charged as a share of investment income is the ENPF model. | Optional. | not changed (now #103) |
| 117 | `kase_ar_2025.kk.p00032.c8` | capital_markets | MINOR | easy / format | The term contains «2», and every option repeats the same 9-word prefix. | Optional: trim the shared prefix into the stem. | not changed (now #111) |
| 121 | `kase_ar_2025.kk.p00106.c1` | accounting_ifrs | MINOR | transparent | «Таратылмай» ↔ «Бөлінбеген». | Optional. | not changed (now #115) |
| 122 | `kase_ar_2025.kk.p00128.c8` | corporate_finance_risk | MINOR | wording | The options use plural «тәуекелдері» for a risk type, which is unidiomatic for a term. «Қарсы әріптес» vs the common «контрагент». | Use the singular. The native reviewer should check the term. | not changed (now #116) |
| 124 | `kaztransoil_ar_2023.kk.p00349.c1` | public_finance_tax | MINOR | local (unsure) | The tax-control regime names («Көлденең мониторинг», «Ірі салық төлеушілердің мониторингі») come from the Kazakhstan Tax Code. Real-time access is also what Russia calls «налоговый мониторинг», so C could be argued. | Native reviewer. | not changed (now #118) |
| 126 | `kaztransoil_ar_2023.kk.p00454.c1` | accounting_ifrs | MINOR | term | «Атқарымдық валюта» follows the passage. «Функционалдық валюта» is widespread too. | Native reviewer. | not changed (now #120) |
| 127 | `kaztransoil_ar_2023.kk.p00476.c1` | accounting_ifrs | MINOR | easy | The stem computes NRV (50 000 − 7 000) and «таза» hints at it. | Optional. | not changed (now #121) |
| 130 | `kaztransoil_ar_2023.kk.p00511.c8` | pensions_social | MINOR | easy | «Өлім-жітім деңгейі» points to actuarial, and B (declining balance, a depreciation method) is weak. IAS 19 accounting, tagged pensions_social. | Optional. | not changed (now #124) |
| 131 | `kaztransoil_ar_2023.kk.p00561.c4` | public_finance_tax | MINOR | local (flagged) | The 30% stake makes A (associate) the IFRS reading. «Салық заңнамасында» decides it. | Native reviewer. | not changed (now #125) |
| 135 | `nbk_mpr_2025_11.kk.p00006.c4` | public_finance_tax | MINOR | genus key | The key is the genus, and A (deductions) is a kind of tax relief. «Толықтай босату» should rule A out. | Optional. | not changed (now #129) |
| 141 | `nbk_mpr_2026_08.kk.p00031.c5` | public_finance_tax | MINOR | reading (flagged) | The key follows Kazakhstan budget usage (interest + fees only). In international usage debt service includes principal (B). | Native reviewer to confirm. | not changed (now #135) |
| 142 | `nbk_mpr_2026_08.kk.p00035.c2` | monetary_macro | MINOR | length | The key is the longest option (48 vs 43 characters), but under the code threshold. | Optional. | not changed (now #136) |
| 143 | `otbasy_ar_2025.kk.p00020.c1` | public_finance_tax | MINOR | local | The housing-savings state premium is an Otbasy programme (the German Wohnungsbauprämie is similar). The stem's «бюджеттен» leaves only B and D. Labelled interpret_in_context but has no excerpt. | Native reviewer. | not changed (now #137) |
| 144 | `otbasy_ar_2025.kk.p00133.c1` | banking | MINOR | arguable | B (duration analysis) also measures interest-rate exposure. «Қандай уақыт аралығында» favours gap analysis. It overlaps #26, #95 and #114. | Optional. | not changed (now #138) |
| 146 | `otbasy_ar_2025.kk.p00257.c1` | accounting_ifrs | MINOR | regional | Synthetic vs analytical accounting is a post-Soviet accounting-school concept, not IFRS. | Optional. | not changed (now #140) |
| 148 | `otbasy_ar_2025.kk.p00046.c1` | banking | MINOR | transparent (flagged) | «Уақытша» ↔ «Аралық». | Optional. | not changed (now #142) |
| 150 | `ardfm_insurance_market_reform_2026.kk.p00028.c4` | insurance | MINOR | term | Coinsurance is «Ортақ сақтандыру» here and «Бірлескен сақтандыру» in #16. The item was built by hand and never seen by a critic. | Use one term. | term: no change: «Ортақ сақтандыру» is the chosen form; #16 changed to match (now #144) |

## 3. Patterns that repeat

1. **Transparent naming questions (the main cause of the MAJOR items).** Many Kazakh financial terms are calques whose word parts say what the term means: «ұзақмерзімді», «нысаналы», «өзгермелі», «бөлінбеген», «орын алған, бірақ мәлімделмеген», «аралық», «ағымдағы». A near_synonyms stem that defines the concept then paraphrases the key, and a layperson matches the stem's words to it.
   - MAJOR because of this: #3, #33, #58, #92, #94, #113.
   - MINOR because of this: #9, #10, #16, #31, #83, #104, #108, #121, #148.
   - §8 only catches a shared **root**. These items pass it because the stem uses a synonym.
   - Fix: describe the concept by its function or consequence, not by its definition, or make every option use the same word parts.
2. **The stem rules out distractors, or the key is the only option on the right dimension.** This happens after the batch-02 fixes too: #6, #25, #103, #105, #111, #149. Typical forms:
   - The stem says what the concept is not («басып озуға тырыспай», «бюджет қаражаты есебінен»).
   - Distractors sit on another axis (who manages vs how).
   - The stem counts the parts for you (three roles → «Үш»).
3. **Test-wise cues.**
   - **Balanced or "both" keys.** In #6, #62 and #123 the key is the only option that is moderate or combines two parts. In #6 all three distractors use absolute words.
   - **Key length is skewed, the opposite way from before.**
     - Where the key ranks by length (1 = longest): 25 / 34 / 56 / 35. If length gave nothing away, each rank would hold about 37.5.
     - The key is the third-longest option 37% of the time (56/150) and the longest only 17% of the time (25/150).
     - χ² ≈ 13.8, df 3, p ≈ 0.003.
     - So the "key is clearly the longest" rule seems to have pushed keys toward middling length. A "never pick the longest; pick the 3rd-longest" heuristic gets 37%, against 25% by chance.
     - Letter re-shuffling does not fix this. It is worth rebalancing a few items, or at least reporting it.
   - **Form cues.** In #78 the key is the only Latin acronym. In #98 all four options are acronyms, so the item tests English abbreviations, not Kazakh terms.
4. **Inconsistent terms across items.** Each item is consistent inside itself. Loan-word mixing is clean: every «несие / кредит / қарыз» co-occurrence is a fixed term («қарыз алушы», «кредиторлық», «бюджеттік кредит» vs «мемлекеттік қарыз»). The mismatches are between items:
   - risk appetite: «Тәуекел-аппетит» (#49) vs «Тәуекел-тәбет» (#125, #149)
   - gap analysis: «GAP-талдау» (#95) vs «ГЭП-талдау» (#114, #144)
   - coinsurance: «Бірлескен сақтандыру» (#16) vs «Ортақ сақтандыру» (#150)
   - insurance premium: «жарна» (#19 D, #52) vs «сыйлықақы»
   - income in options: «табыс» vs «кіріс» (#7)
   - residual value: «таратылу құны» (#82) vs «тарату құны» (style guide §7.4)

   Fix: settle each pair in §2 and apply it everywhere.
5. **Kazakhstan-specific knowledge that is still inside items.**
   - #14: Europrotocol through a mobile app.
   - #92: National Fund guaranteed vs targeted transfers.
   - #103: the Kazakhstan solidarity and basic pension design.
   - #104: МРП as a distractor.
   - #109: the ENPF fee model.
   - #124: Tax Code monitoring regimes.
   - #131: CFC.
   - #141: budget usage of «борышқа қызмет көрсету».
   - #143: the Otbasy state premium.
   - #146: synthetic and analytical accounting.

   Most were flagged in CURATION already. Together they are about 7% of the track.
6. **Subtype labels.** 11 of the 29 interpret_in_context items have no excerpt: #6, 11, 21, 38, 53, 62, 80, 128, 134, 137, 143. These are really pick_instrument or near_synonyms items with the term named in the stem. Per-subtype results will mix formats unless they are relabelled. #80 is a calculation item and fits Track B better.
7. **Concept clusters and mirror pairs.** None is a true duplicate, but some areas are dense:
   - Inflation: 5 items (#33, #87, #90, #134, #139).
   - Bank interest-rate risk: #26, #95, #114, #144.
   - ENPF fees and income: #7, #21, #109.
   - Mirror pairs, where each item uses the other's key as a distractor: #13/#22, #28/#29, #46/#140, #74/#75, #92/#96. Also #71/#116/#123 (CCP, market maker, primary dealer).

   Fine for a benchmark, but a model that has seen one item of a pair is primed for the other.
8. **Easy items.** About 30 items are answerable with first-year finance or general knowledge (marked "easy" in the table). That is acceptable under §8 ("an easy item is not a flawed item"), but it compresses the accuracy range between models. Expect a high base-model ceiling on Track A.

## 4. Coverage

### By field and subtype

| Field | near_synonyms | pick_instrument | interpret_in_context | Total | Share | MAJOR in field |
|---|---|---|---|---|---|---|
| accounting_ifrs | 11 | 6 | 4 | 21 | 14.0% | 0 |
| capital_markets | 15 | 3 | 2 | 20 | 13.3% | 2 (#3, #58) |
| banking | 10 | 6 | 3 | 19 | 12.7% | 4 (#17, #25, #94, #111) |
| corporate_finance_risk | 9 | 8 | 2 | 19 | 12.7% | 1 (#149) |
| insurance | 6 | 5 | 7 | 18 | 12.0% | 3 (#6, #50, #113) |
| monetary_macro | 8 | 5 | 5 | 18 | 12.0% | 2 (#33, #102) |
| public_finance_tax | 8 | 5 | 5 | 18 | 12.0% | 1 (#92) |
| pensions_social | 11 | 5 | 1 | 17 | 11.3% | 3 (#103, #105, #107) |
| **All** | **78** | **43** | **29** (18 with an excerpt) | **150** | | **16** |

- Every field is within the 10–25% target.
- **Pensions is thinner than it looks.**
  - Of its 17 items, 3 are IAS 19 accounting: #83 and #130 (both pensions-tagged) and #39 (tagged accounting).
  - 1 is fee accounting (#7).
  - About 7 test investment concepts set in a pension fund: #20, #21, #57, #61, #105, #107, #108.
  - Only about 7 test the pension or social system itself: #55, #56, #60, #99, #103, #104, #109.
  - If #7, #83 and #130 were moved to accounting, pensions would have 14 items (9.3%), below the 10% target.
  - Three of the 7 pension-system items are MAJOR or local: #103, #104, #109.
- **Capital markets** has only 2 excerpt items, and **pensions** has 1.

### By source

| Source | Items | Share |
|---|---|---|
| kaztransoil_ar_2023 | 27 | 18.0% |
| halyk_ar_2023 | 24 | 16.0% |
| kase_ar_2025 | 19 | 12.7% |
| ardfm_insurance_market_reform_2026 | 19 | 12.7% |
| enpf_ar_2025 | 19 | 12.7% |
| otbasy_ar_2025 | 15 | 10.0% |
| nbk_mpr_2025_11 | 14 | 9.3% |
| nbk_mpr_2026_08 | 10 | 6.7% |
| kase_results_q2_2026 | 2 | 1.3% |
| ardfm_insurance_guarantee_explainer_2022 | 1 | 0.7% |

- No source is above the 20% cap.
- There are no Tax Code items. That is intended: DESIGN §10.1 keeps the Tax Code for training.
- Letters are A 42 / B 39 / C 36 / D 33. Pilot letters were never re-shuffled. The skew is mild but worth one seeded re-shuffle before freeze.

## 5. Priority list for the native reviewer

**P1: decide fix or drop (MAJOR):** #107 (possible second answer), #17 (key term), #113, #149, #111, #3, #58, #92, #94, #102, #103, #105, #6, #25, #33, #50.

**P2: is this the established Kazakh term?**
- #17 «реттеу ортасы» (sandbox)
- #100 «тәуекелдерді жеке бағалау» (ORSA)
- #106 «өтелуі тиіс … кірістілік» (YTM)
- #70 RWA name
- #89 «квазибюджеттік» vs «квазимемлекеттік»
- #122 «қарсы әріптес» and the plural
- #126 «атқарымдық валюта»
- #61 «эталон портфель»
- #82 «таратылу құны»
- #77 initial margin used for a haircut
- #45 «өту әсері»
- #148 «аралық қарыз»
- #147 «тоғыспалы»
- #150 and #16, coinsurance
- #49, #125 and #149, «тәуекел-аппетит / тәбет»

**P3: Kazakhstan-specific readings:** #141 (debt service, with or without principal), #14, #124, #131, #143, #146, #109.

**P4: possible second answer (unsure):** #91 (gross investment), #90 (inflation forecast), #135 (tax deductions), #144 (duration), #27 (credit loss vs ECL), #54 D (penetration as premiums to GDP).

**P5: never seen by a critic:** #150 (built by hand).

## 6. After audit-01 (fix pass, 2026-12-14)

Full details are in the audit-01 section of `track_a/final/CURATION.md`.

- **MAJOR, 10 fixed.** #3, #6, #50, #58, #103, #105, #107, #111, #113, #149. No key's meaning changed.
  - #107 no longer has a second answer. The stem now rebalances both ways, and «Инвестициялық шектеу» became «Шекті үлес».
- **MAJOR, 6 dropped.** #17, #25, #33, #92, #94, #102. To top up: banking 3, monetary_macro 2, public_finance_tax 1.
- **Terms, one form each across final/.**
  - «тәуекел-тәбет», «ГЭП-талдау», «ортақ сақтандыру»;
  - «сыйлықақы» for the insurance premium («жарна» stays for pension contributions);
  - «кіріс» for income (§2);
  - «тарату құны» (§7.4), «эталондық портфель».
- **Key length rank (1 = longest; a key tied with a distractor gets the better rank).**
  - Touched items: 4 / 8 / 5 / 1 before, 6 / 3 / 4 / 5 after.
  - All of final/: 28 / 45 / 50 / 27 before, 28 / 39 / 47 / 30 after (p from 0.012 to 0.09).
  - With §3's tie rule (ties counted against the key): 20 / 41 / 48 / 35. Untouched items were not rewritten, so the lean toward middle-length keys is smaller but still there.
- **Letters.** One seeded re-shuffle (seed 20261214) gives A/B/C/D 36 each. Letter references in item notes and in CURATION's per-item tables were remapped.
- **Code check.** The abbreviation false alarms («ETF», «ККЗ» spelled out) are fixed in `tools/checks.py`, with a test. The checks now give 0 errors on all 144.
