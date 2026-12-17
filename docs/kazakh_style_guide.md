# Kazakh style guide for benchmark items

This guide is the shared reference for writing benchmark items in Kazakh:

- **Track B**: hand-written templates with `{placeholders}`, numbers sampled in code, answers computed in Python.
- **Track A**: generator, critic and reviser prompts in the LangGraph pipeline. Paste or link the sections marked **[prompt]** into those prompts.

**Status: draft, pending native-speaker review.** Every term and grammar rule here is a project convention backed by the evidence cited. A native Kazakh speaker with finance background will review the guide before the benchmark is frozen. Items marked **⚠ sources disagree** or **⚠ unverified** are the first things the reviewer should check.

Target register: Kazakh as a Kazakh-speaking finance lecturer would write it in a university test or a financial-literacy workbook. Clear, concise, formal but not bureaucratic, mathematically exact.

---

## 1. Evidence used

| Code | Source | What it is good for |
|---|---|---|
| **CORPUS** | The 19 Kazakh files extracted in `benchmark/extract/out/*/kk.md` (Halyk, KazTransOil, KMG, KEGOC, KDIF, Otbasy, ENPF, KASE annual reports; NBK monetary policy reports; Tax Code 2026; ARDFM insurance texts). Counts below are case-insensitive substring hits across all files, run on 2026-12-09. | How Kazakh professional and official texts actually write a term |
| **NBK-2018** | NBK Board Resolution No. 197 of 27.08.2018, «Қарыз шарты бойынша жылдық тиімді сыйақы мөлшерлемесін есептеу қағидалары» ([zakon.uchet.kz mirror](https://zakon.uchet.kz/kaz/docs/V1800017464)) | Legal names: жылдық тиімді сыйақы мөлшерлемесі, негізгі борыш, қарыз сомасы, төлемдер кестесі |
| **KASPI** | Kaspi Guide, deposit interest page, kk ([link](https://guide.kaspi.kz/client/kz/deposit/reward/q578)) | Consumer wording: номинал мөлшерлеме, тиімді мөлшерлеме, капиталдандыру, 30/360 day count |
| **ALATAU** | Alatau City Bank article «Аннуитетті және сараланған төлемдердің айырмашылығы» ([link](https://alataucitybank.kz/business/osim/kk/articles/annuitetti-zhane-saralangan-tolemderdin-ayyrmashylygy)) | Loan repayment wording: аннуитетті төлем, сараланған төлем, негізгі қарыз |
| **ADILET-59** | Order of the acting Minister of National Economy No. 59 of 28.06.2025 on planning and evaluating state investment projects, kk ([adilet.zan.kz/kaz/docs/G25NT000059](https://adilet.zan.kz/kaz/docs/G25NT000059)) | Official names for ROE, ROA, current ratio, NPV, IRR, payback, discount rate. Uses several variants itself (see §2.4). |
| **OMBUDSMAN** | Banking Ombudsman, «Күрделі пайыз дегеніміз не?…», kk ([bank-ombudsman.kz](https://bank-ombudsman.kz/kk/chto-takoe-slozhnyj-proczent-i-kak-on-pomogaet-nakaplivat-bystree/)) | Consumer wording: күрделі пайыз, жай пайыз, капиталдандыру, номиналды мөлшерлеме, СЖТМ |
| **STUD** | Student reference texts on investment appraisal ([4184](https://stud.kz/referat/show/4184), [98424](https://stud.kz/referat/show/98424)) | Shows the spread of NPV / IRR / payback translations. Weak authority: use only to show variation |
| **POOL** | The clean training pool (`datasets/quality/passages.jsonl`, 8,914 passages from the 42 documents in `datasets/sources/sources.yaml`). Counts are case-insensitive substring hits, run on 2026-12-18. | Wording checks for dataset2 terms that the benchmark corpus does not cover |
| **RES-86** | Resolution No. 86 of 2025 on insurance regulation, which I rely on for «еңбек сіңірілген сақтандыру сыйлықақылары». ⚠ Not verified: adilet.zan.kz search and web searches did not return the text on 2026-12-18. | Earned premiums (§2.5) |
| **REVIEW** | The external review of the first three Track B drafts (Dec 2026), which cited ARDFM, adilet.zan.kz, Bereke Bank, an 11th-grade entrepreneurship textbook, EKTU, WKATU and Toraighyrov University materials (no exact URLs were given) | Starting point. Claims I could not re-check are marked ⚠ unverified |

Not reachable from the build machine: ektu.kz and textbook PDFs (blocked by the network proxy). The reviewer should spot-check the EKTU and Toraighyrov textbooks for NPV, IRR and payback.

**How to read the evidence.** Corpus counts show how often a form appears in a few bank and company reports. They support a choice; they do not prove one form is the only correct Kazakh. A frequent form can be bureaucratic or a calque from Russian, and a rare form can be the most natural one for a student. Where frequency and naturalness pull apart, prefer the concise, natural form and note the evidence.

---

## 2. Terminology dictionary [prompt]

**Rule: the *Preferred* term is the default; reviewed alternatives are allowed.**

- Use the *Preferred* column unless there is a reason not to.
- **Track B** may also use a term from the *Acceptable* column, or a conceptual paraphrase («таза пайданың меншікті капиталға қатынасы» for ROE), when it adds linguistic variety. Some wordings should describe the quantity instead of naming it, so models can't solve items by spotting a formula keyword. Keep the paraphrase exact: it must define the same quantity.
- **Track A** follows the term used in the source passage.
- **Within one item, one concept keeps one term.** Never switch between two names for the same thing in the same question.
- Only terms marked *Avoid* or not listed and not reviewed are errors (§8). An *Acceptable* term is never a reason to reject an item.
- Add the international abbreviation in parentheses on first mention where one exists: `меншікті капиталдың рентабельділігі (ROE)`.

### 2.1 Income statement and balance sheet

| English | Preferred | Acceptable variants | Evidence | Note |
|---|---|---|---|---|
| Revenue | **түсім** (сатудан түскен түсім) | — | CORPUS: түсім 197 (IFRS statements of KEGOC, KazTransOil, Halyk) | **кіріс** (2 756) and **табыс** (1 088) mean *income* in general and in the Tax Code. Do not use them for revenue. |
| Income (general, tax) | **кіріс** | табыс | CORPUS; Tax Code uses кіріс | ⚠ sources disagree on кіріс vs табыс for income. Pick кіріс; reviewer to confirm. |
| Net income / net profit | **таза пайда** | таза табыс | CORPUS: таза пайда 98, таза табыс 27, таза кіріс 84 (59 of those in the Tax Code, in the tax sense) | |
| Gross profit | **жалпы пайда** | жалпы табыс | CORPUS: 1 vs 1 | ⚠ thin evidence |
| Operating profit | **операциялық пайда** | операциялық табыс | CORPUS: 3 vs 2 | |
| Profit before tax | **салық салынғанға дейінгі пайда** | салық салғанға дейінгі пайда | CORPUS: 1 vs 2 | ⚠ thin evidence |
| Expenses | **шығыстар** | шығындар (costs) | REVIEW | шығын = cost / loss; шығыс = expense. Keep them apart. |
| Cost of goods sold | **өткізілген өнімнің (тауарлардың) өзіндік құны** | сатылған өнімнің өзіндік құны | CORPUS: өзіндік құн 59; «өткізілген тауарлардың» 13 (Tax Code) | |
| Assets | **активтер** | — | CORPUS 1 886 | |
| Liabilities | **міндеттемелер** | — | CORPUS 1 648 | |
| Equity | **меншікті капитал** | капитал (only when unambiguous) | CORPUS 70 | |
| Average equity | **орташа меншікті капитал** | меншікті капиталдың орташа жылдық сомасы (legal) | ADILET-59: ROE denominator is «EC - меншікті капиталдың орташа жылдық сомасы» | Define it in the item (see §5.3) |
| Working capital | **айналым капиталы** | айналым қаражаты | CORPUS: 4 vs 4 | ⚠ sources disagree |
| Depreciation | **амортизация** | тозу (wear, for fixed assets) | CORPUS: 323 vs 35 | |
| Straight-line method | **амортизацияны бірқалыпты есептеу әдісі** («бірқалыпты есептеу әдісімен» in running text) | желілік әдіс | Project decision, 2026-12-18. POOL: «желілік әдіс» 24 hits in 10 documents (KEGOC, KMG, Samruk-Kazyna, bank FS), «бірқалыпты есептеу әдісі» 2 (Eurasian Bank AR 2022, «тозуды бірқалыпты есептеу әдісі бойынша»), «бірқалыпты» 17 overall. | The longer form says what the method does, which suits worked solutions. «желілік әдіс» is more frequent in IFRS notes and is never an error. dataset2 uses the preferred form only. |
| Declining-balance method | **азайтылатын қалдық әдісі** | азаятын қалдық әдісі | Project decision, 2026-12-10. CORPUS: 0 hits for any form | Canonical in financial and accounting text. Still describe the method in words once («әр жылы жыл басындағы баланстық құнның X%-ы»). |
| Dividends | **дивидендтер** | — | CORPUS 206 | |
| Margin | **маржа** (таза пайда маржасы) | — | CORPUS 66 | |
| Liquidity | **өтімділік** | — | CORPUS 175 | |
| Current ratio | **ағымдағы өтімділік коэффициенті** | өтімділік коэффициенті | ADILET-59: «Ағымдағы өтімділік коэффициенті (current ratio, CR)»; CORPUS 1 / 4 | |

### 2.2 Ratios

| English | Preferred | Acceptable | Evidence | Note |
|---|---|---|---|---|
| ROE | **меншікті капиталдың рентабельділігі (ROE)** | меншікті капиталдың рентабельділік коэффициенті (legal); меншікті капиталдың табыстылығы; ROE көрсеткіші | ADILET-59: «Меншікті капиталдың рентабельділік коэффициенті (return on equity, ROE) … таза пайдасы …», with average equity as denominator. CORPUS: Halyk writes «ROE көрсеткіші 17,1%-ды … құрады». REVIEW: Bereke Bank uses «табыстылығы». | The legal name adds «коэффициенті»; the shorter preferred form is more natural in a question. |
| ROA | **активтердің рентабельділігі (ROA)** | активтердің рентабельділік коэффициенті (legal); активтердің табыстылығы | ADILET-59: «Активтердің рентабельділік коэффициенті (return on assets, ROA)»; CORPUS: «Банктер активтерінің рентабельділігі … 4,6%-ға дейін өсті» (Halyk) | |
| Profitability (general) | **рентабельділік** | табыстылық | CORPUS | |
| Return / yield of an investment | **кірістілік** | табыстылық | CORPUS: «зейнетақы жинақтарының кірістілігі» (ENPF) | ⚠ sources disagree. REVIEW proposed «табыстылығы». Use **кірістілік** for returns on investments and deposits, **рентабельділік** for ROE/ROA-type ratios. |
| Dividend yield | **дивидендтік кірістілік** | — | REVIEW only; 0 corpus hits | ⚠ unverified |

### 2.3 Loans, deposits, rates

| English | Preferred | Acceptable | Evidence | Note |
|---|---|---|---|---|
| Loan | **несие** | кредит, қарыз | CORPUS: несие 156, **кредит 1 386, қарыз 807** | ⚠ sources disagree. Bank reports and law prefer **кредит / банктік қарыз**; consumer and textbook texts prefer **несие**. Keep **несие** for consumer-style Track B items (natural, widely understood). In Track A follow the source passage. Never mix two in one item. |
| Borrower | **қарыз алушы** | — | NBK-2018; REVIEW | Note it stays «қарыз алушы» even when the loan is called «несие». |
| Loan amount | **несие сомасы** | қарыз сомасы (legal) | NBK-2018 «қарыз сомасы» | |
| Principal | **негізгі борыш** | несиенің негізгі сомасы, негізгі қарыз | NBK-2018 «негізгі борыш»; ALATAU «негізгі қарыз» | |
| Outstanding principal | **негізгі борыштың қалдығы** | негізгі қарыз сомасының қалдығы | ALATAU; REVIEW | |
| Loan term | **несие мерзімі** | — | REVIEW; ALATAU «несиенің мерзімі» | Write «{n} ай мерзімге», not «{n} ай үшін». |
| Repayment schedule | **төлемдер кестесі** | өтеу кестесі | NBK-2018 | |
| Annuity payment | **аннуитеттік төлем** | аннуитетті төлем | CORPUS: both 6; ALATAU uses аннуитетті | ⚠ sources disagree on the suffix (-тік vs -ті). Pick **аннуитеттік**. |
| Differentiated payment | **сараланған төлем** | — | ALATAU | |
| Repay (a loan) | **өтеу** («несие аннуитеттік әдіспен өтеледі») | — | REVIEW | A loan is *issued* (беріледі) and *repaid* (өтеледі). Annuity describes repayment. |
| Interest rate | **пайыздық мөлшерлеме** | сыйақы мөлшерлемесі (legal, deposits/loans) | CORPUS: 136 vs 27. «пайыздық ставка» 1, avoid (calque). | |
| Nominal rate | **номиналды пайыздық мөлшерлеме** | номинал мөлшерлеме | CORPUS: номиналды 79, номиналдық 6; KASPI «номинал мөлшерлеме» | |
| Annual effective rate (regulatory) | **жылдық тиімді сыйақы мөлшерлемесі (ЖТСМ)** | сыйақының жылдық тиімді мөлшерлемесі (СЖТМ) | NBK-2018 (legal name); OMBUDSMAN uses «СЖТМ»; CORPUS: ЖТСМ 6 (Otbasy) | ⚠ sources disagree on the word order and abbreviation. **Not the same as the textbook effective annual rate**: see §5.1. |
| Effective annual rate (textbook) | **жылдық тиімді пайыздық мөлшерлеме** | тиімді мөлшерлеме | KASPI «тиімді мөлшерлеме»; OMBUDSMAN | Only the effect of compounding: (1 + r/m)^m − 1. No fees. |
| Effective interest rate (IFRS, accounting) | **тиімді пайыздық мөлшерлеме** | — | CORPUS 46 (IFRS notes) | Accounting concept, different from ЖТСМ. |
| Base rate (NBK) | **базалық мөлшерлеме** | — | CORPUS 97; «базалық ставка» 0 | |
| Deposit | **депозит** | салым | CORPUS: 599 vs 497 | Both natural. Pick one per item. |
| Interest earned (on deposit) | **сыйақы** | пайыздық кіріс | KASPI; CORPUS | |
| Capitalisation of interest | **капиталдандыру** («сыйақы ай сайын капиталдандырылады») | — | KASPI; CORPUS 32 | |
| Compound interest | **күрделі пайыз** | — | OMBUDSMAN: «Күрделі пайыз жай пайыздарға қарағанда тек бастапқы салым сомасына ғана емес…»; 0 CORPUS hits | Always state the capitalisation frequency too (§5.1). |
| Simple interest | **жай пайыз** | қарапайым пайыз | OMBUDSMAN: «Жай пайызбен жыл сайын 10 000 теңге аласыз», and «қарапайым пайыздан» in its FAQ | |

### 2.4 Investment appraisal

| English | Preferred | Acceptable | Evidence | Note |
|---|---|---|---|---|
| Cash flow | **ақша ағыны** | ақша қаражатының қозғалысы (statement title) | CORPUS: 287 vs 7 | |
| Net cash flow | **таза ақша ағыны** | — | REVIEW | |
| Initial investment | **бастапқы инвестиция** | — | REVIEW | |
| Discount rate | **дисконттау мөлшерлемесі** | дисконт мөлшерлемесі; дисконт нормасы | ADILET-59 «жылдық дисконттау мөлшерлемесі»; CORPUS: 13 vs 5 | |
| Present value | **келтірілген құн** | дисконтталған құн, ағымдағы құн | CORPUS: 6 / 2 / 14 | ⚠ sources disagree. «ағымдағы құн» also means *current value*; avoid it for PV. |
| NPV | **таза келтірілген құн (NPV)** | таза дисконтталған кіріс; таза ағымдағы құн | ADILET-59 uses all three: «таза дисконтталған кіріс» 22 times, «таза келтірілген құн» 3 («жобаның таза келтірілген құны (бұдан әрі – базалық NPV)»), «таза ағымдағы құн» 2. CORPUS: 2 (KazTransOil). REVIEW (EKTU). STUD: «таза келтірілген эффект». | ⚠ sources disagree. The regulation's most frequent form is «таза дисконтталған кіріс»; kept «таза келтірілген құн» as preferred because it is shorter, also in that regulation, and names a value, not an income. Reviewer to decide. |
| IRR | **ішкі кірістілік нормасы (IRR)** | кірістіліктің ішкі нормасы; ішкі пайдалылық нормасы; ішкі табыстылық нормасы | ADILET-59: «ішкі кірістілік нормасы» 8, «кірістіліктің ішкі нормасы» 4, «ішкі пайдалылық нормасы» 3. REVIEW proposed «ішкі табыстылық нормасы» (0 hits in ADILET-59). | Preferred changed to the regulation's most common form. Always add «(IRR)». |
| Profitability index | **табыстылық индексі (PI)** | рентабельділік индексі | STUD | ⚠ thin evidence |
| Payback period | **инвестицияның өтелу мерзімі** | жобаның өзін-өзі ақтау мерзімі; дисконтталған өтелу мерзімі (discounted payback) | ADILET-59: «дисконтталған өтелу мерзімі», «өзін-өзі ақтаудың дисконтталған және қарапайым мерзімдері»; REVIEW; STUD «өтелімділік мерзімі» | ⚠ **ambiguity**: in CORPUS «өтелу мерзімі» means a *loan's maturity* (Halyk: «кредиттің өтелу мерзімін…»). Always write it with «инвестицияның / жобаның». Say whether payback is simple or discounted. |
| Break-even point | **залалсыздық нүктесі** | — | REVIEW; EKTU titles in search results | |

### 2.5 Macro and other

| English | Preferred | Acceptable | Evidence | Note |
|---|---|---|---|---|
| Inflation rate | **инфляция деңгейі** | жылдық инфляция | CORPUS: 14; «жылдық инфляция» 27 (NBK) | |
| Exchange rate | **валюта бағамы** | айырбастау бағамы | CORPUS: 18 vs 10 | |
| Percentage point | **пайыздық тармақ** | п.т. (abbreviation, NBK reports) | CORPUS: 7 written out (Halyk, ENPF), 18 as «п.т.»; «пайыздық пункт» 0 | Write it out in full in items. |
| Purchasing power | **сатып алу қабілеті** | — | REVIEW | |
| VAT | **қосылған құн салығы (ҚҚС)** | — | CORPUS 784 / 166 | |
| Corporate income tax | **корпоративтік табыс салығы (КТС)** | — | CORPUS 272 / 25 | |
| Earned premiums (insurance) | **еңбек сіңірілген сақтандыру сыйлықақылары** | — | Project decision, 2026-12-18, citing RES-86 (⚠ not verified from the build machine). POOL: 0 hits for this form; Eurasia Insurance FS write «түскен сақтандыру сыйлықақылары» (4) and «тапқан сыйлықақылар» (2), the Law on Insurance Activity «алынған сақтандыру сыйлықақылары» (13, written premiums in context). | **Avoid** «табылған сақтандыру сыйлықақылары». Do not use «түскен / алынған» for earned premiums: they can read as premiums received or written. |

---

## 3. Grammar rules for templates

### 3.1 Script: Kazakh letters only [prompt]

- Write **і** as Cyrillic U+0456, never Latin `i` (U+0069). Real Kazakh web texts contain this error («iшкi», «индексi»), and it breaks tokenisation and exact-match grading.
- Same for Latin look-alikes in Cyrillic words: `a e o p c x y` (Latin) vs `а е о р с х у` (Cyrillic).
- Use the Kazakh letters ә ғ қ ң ө ұ ү һ і, not Russian substitutes (е for ә, к for қ, etc.).
- Automatic check: every Cyrillic word must contain no Latin letters. A regex is in §8.

### 3.2 Numbers: formatting

- Thousands separator: a space, `5 000 000` (CORPUS: «625 967 теңге», «4 670,4 млн»). Use a non-breaking space U+00A0 in rendered output, or a normal space; pick one and apply it everywhere.
- Decimal separator: a **comma**, `17,1%`, `2,5 млрд`. Python prints `17.1`, so the renderer must convert.
- Currency after the number: `5 000 000 теңге`, `120 млрд теңге`, `40 млн теңге`.
- No plural after numerals: «3 жыл», «36 ай», never «3 жылдар».

### 3.3 Suffixes after placeholders [prompt]

Kazakh case suffixes follow vowel harmony and the last sound of the *spoken* word. For a number written in digits, that is the **last word you would say**: 15 is «он **бес**» → 15**-ке**; 40 is «**қырық**» → 40**-қа**; 2,5 is «екі бүтін оннан **бес**» → 2,5**-ке**. A template that works for one sampled value breaks for another.

**Rule 1. Never attach a case suffix directly to a bare `{number}`.** Attach it to a unit word that follows the number instead. The unit word does not change, so the suffix is fixed:

| Risky | Safe |
|---|---|
| `{amount}-ға өсті` | `{amount} теңгеге өсті` |
| `{n}-ге бөлінді` | `{n} бөлікке бөлінді` |
| `{x} млрд-қа` | `{x} млрд теңгеге` |
| `{years}-ші жылы` | `{years}-жылы` (see Rule 3) |
| `{amount} теңге ақша` | `{amount} теңге` |

**Rule 2. After `%` the suffix is fixed, because it follows the word «пайыз».** «15%-ға» is read «он бес пайызға». So `{rate}%-ға`, `{rate}%-ды`, `{rate}%-дан`, `{rate}%-ы`, `{rate}%-бен` are placeholder-safe.
Evidence: CORPUS has %-ға 591, %-ды 168, %-дан 105, %-ы 113, %-ын 67, %-бен 21 (e.g. «2%-дан 18%-ға дейін», «ROE көрсеткіші 17,1%-ды»). A few texts read the number instead (%-ке 4, %-ті 3).
This **corrects the external review**, which called `{rate}%-ға` risky. The written-out form `{rate} пайызға` is also safe and fine to use. Pick one form per template.
⚠ Reviewer to confirm that «%-ға» is the preferred written convention.

**Rule 3. Ordinals: hyphen only.** In Kazakh orthography a hyphen after digits marks the ordinal: «1-жыл», «3-тоқсан», «2-тарау» (CORPUS: «1-тоқсан», «4-тоқсан»). The forms «1-ші», «6-шы» also occur, but the suffix depends on the number. Templates use `{n}-жылы`, `{n}-айда`.

**Rule 4. Avoid suffixes on numbers.** Rules 1 to 3 cover every template we expect. If one template really needs a suffix on a number, restrict that variable to values whose spoken form ends in the same word, or add a small lookup for that template only. Don't build a general-purpose inflection helper.

For checking such a case, the forms are decided by the last spoken word of the number. Note that «у» behaves like a consonant here, so «елу» takes -ді / -дің, not -ні / -нің.

| last spoken word | e.g. | dative | accusative | locative | ablative | genitive |
|---|---|---|---|---|---|---|
| нөл | 0 | нөлге | нөлді | нөлде | нөлден | нөлдің |
| бір | 1, 21, 101 | бірге | бірді | бірде | бірден | бірдің |
| екі | 2, 12 | екіге | екіні | екіде | екіден | екінің |
| үш | 3, 13 | үшке | үшті | үште | үштен | үштің |
| төрт | 4 | төртке | төртті | төртте | төрттен | төрттің |
| бес | 5, 15, 2,5 | беске | бесті | бесте | бестен | бестің |
| алты | 6 | алтыға | алтыны | алтыда | алтыдан | алтының |
| жеті | 7 | жетіге | жетіні | жетіде | жетіден | жетінің |
| сегіз | 8 | сегізге | сегізді | сегізде | сегізден | сегіздің |
| тоғыз | 9 | тоғызға | тоғызды | тоғызда | тоғыздан | тоғыздың |
| он | 10 | онға | онды | онда | оннан | онның |
| жиырма | 20 | жиырмаға | жиырманы | жиырмада | жиырмадан | жиырманың |
| отыз | 30 | отызға | отызды | отызда | отыздан | отыздың |
| қырық | 40 | қырыққа | қырықты | қырықта | қырықтан | қырықтың |
| елу | 50 | елуге | **елуді** | елуде | елуден | **елудің** |
| алпыс | 60 | алпысқа | алпысты | алпыста | алпыстан | алпыстың |
| жетпіс | 70 | жетпіске | жетпісті | жетпісте | жетпістен | жетпістің |
| сексен | 80 | сексенге | сексенді | сексенде | сексеннен | сексеннің |
| тоқсан | 90 | тоқсанға | тоқсанды | тоқсанда | тоқсаннан | тоқсанның |
| жүз | 100 | жүзге | жүзді | жүзде | жүзден | жүздің |
| мың | 1 000 | мыңға | мыңды | мыңда | мыңнан | мыңның |
| миллион | 1 000 000 | миллионға | миллионды | миллионда | миллионнан | миллионның |
| миллиард | 10⁹ | миллиардқа | миллиардты | миллиардта | миллиардтан | миллиардтың |

Written with digits these are «50-ге», «50-ді», «40-қа», «2,5-ке» and so on. ⚠ Reviewer to check the table, in particular the миллиард row.

### 3.4 Sentence construction [prompt]

- Set the scene first, then ask. One fact per clause. For three or more inputs, use short sentences or a list/table, not one long sentence.
- Predicate at the end, verb-final order. Use the copula dash for definitions: «Несие мерзімі – 36 ай.»
- Formal imperative with -ңыз/-ңіз: «есептеңіз», «анықтаңыз», «табыңыз». Don't mix with «есепте» or «есептеңдер».
- **қанша** for amounts (қанша теңге, қанша пайыз); **неше** for counts (неше жыл, неше есе).
- Possessive chains must agree: «банктің меншікті капитал**ы**», «жобаның таза келтірілген құн**ын**».
- Prefer «құрады / құрайды» for reporting a figure, but rotate with «болды», «тең болды» to avoid monotony.
- Avoid calques: «генерациялайды», «ставка», «баланс» (for remaining debt), «период», «қайтарым», «… үшін берілді» (for a term).
- **Concise and natural beats formal and bureaucratic.** Write as a lecturer speaks to students, not as a regulation is drafted. Drop chains like «… жүзеге асыру барысында …», «… болып табылады», «… көлемінде …» when a plain verb or noun does the job. Legal names (e.g. «рентабельділік коэффициенті») are correct but usually longer than a question needs.

### 3.5 Natural vs unnatural wording (from the review, checked)

| Avoid | Prefer |
|---|---|
| Компанияның сатылымдары 50 млн теңге болды. | Компанияның сатудан түскен түсімі 50 млн теңгені құрады. |
| Несие 12 ай үшін берілді. | Несие 12 ай мерзімге берілді. |
| Проценттік ставка 15%. | Пайыздық мөлшерлеме – 15%. |
| Несие аннуитеттік әдіспен берілді. | Несие аннуитеттік әдіспен өтеледі. |
| Берілген ақпаратты қолданып ROE табыңыз. | Берілген мәліметтер негізінде ROE көрсеткішін есептеңіз. |
| Жоба 3 жылда қанша ақша генерациялайды? | Жобадан 3 жыл ішінде қанша қаражат түседі? |
| Ақшаның болашақ құндылығын есептеңіз. | Ақшаның болашақтағы құнын есептеңіз. |
| Қарыз балансы қанша? | Негізгі борыштың өтелмеген қалдығы қанша? |
| Бастапқы инвестицияны қайтару периодын табыңыз. | Инвестицияның өтелу мерзімін анықтаңыз. |
| Инвестор 20% қайтарым алды. | Инвестицияның кірістілігі 20%-ды құрады. *(changed from the review's «табыстылығы», see §2.2)* |
| Компания 10 млн теңге кіріс жасады. | Компания 10 млн теңге таза пайда алды. *(name the exact quantity; the review's «табыс тапты» is ambiguous between revenue, income and profit)* |

### 3.6 Question endings [prompt]

Rotate these. The ending must match the unit of the answer.

- … есептеңіз. / … анықтаңыз. / … табыңыз.
- … қанша теңгені құрайды? (amount)
- … қанша пайызды құрайды? (rate, ratio)
- … қанша пайыздық тармаққа өзгереді? (change in a rate)
- … неше жылдан кейін өтеледі? (payback, count of years)
- … неше есе өседі? (multiple)
- … қаншаға артады? / … қаншаға төмендейді? (state the unit in the rounding sentence)

Rounding sentence, appended when the answer is not an integer by construction:

- «Жауапты бүтін санға дейін дөңгелектеңіз.» (`round: 0`)
- «Жауапты ондық үлеске дейін дөңгелектеңіз.» (`round: 1`)
- «Жауапты жүздік үлеске дейін дөңгелектеңіз.» (`round: 2`)
- «Жауапты мыңдық үлеске дейін дөңгелектеңіз.» (`round: 3`)

These are the standard school-mathematics phrasings. Use exactly these four sentences so the rounding instruction is identical across items.

**State the answer unit** whenever it isn't already fixed by the question («қанша теңгені құрайды?», «қанша пайызды құрайды?»). Fold it into the rounding sentence: «Жауапты млн теңгемен беріп, жүздік үлеске дейін дөңгелектеңіз.», «Жауапты теңгемен беріп, бүтін санға дейін дөңгелектеңіз.» An imperative like «… есептеңіз» on its own leaves the unit open.

---

## 4. Track B template rules

1. Every wording of a template describes **the same** problem: same inputs, same formula, same unit.
2. The rounding stated in the question equals `round` in the template. `tolerance` is for parsing only and is at most half the last stated digit.
3. Sample variables with **constraints between them**, not independent ranges. Example: ROE templates sample ROE in 5–35% and derive net income, so 500 / 100 = 500% can't appear.
4. Use realistic Kazakhstan values: rates near the current NBK base rate, VAT and CIT rates from the Tax Code in force (check the 2026 code before use), amounts in tenge.
5. Render each template at min, max and two middle values before accepting it (§8).
6. Separate templates for 3-, 4- and 5-year cash flows instead of variable-length placeholders.
7. Results that can be negative (NPV, change in profit) are allowed, but the question must not presuppose the sign («қаншаға артады?» when it may fall).

---

## 5. Mathematical precision [prompt]

Each item must have exactly one correct answer. State everything the formula assumes.

### 5.1 Rates
- Say **жылдық** for every annual rate.
- Say whether a rate is **номиналды** or **тиімді**. Dividing by 12 is only right for a nominal rate.
- Keep two "effective" rates apart:
  - **Textbook effective annual rate** («жылдық тиімді пайыздық мөлшерлеме»): only the effect of compounding, (1 + r/m)^m − 1. This is what calculation items use.
  - **Regulatory ЖТСМ** («жылдық тиімді сыйақы мөлшерлемесі»): the rate set by NBK rules (NBK-2018) that equates the loan amount with *all* the borrower's payments, so it can include commissions, fees and other loan-related payments, and it is calculated on actual days. It is generally not equal to the textbook rate.
  - So: don't call a computed (1 + r/m)^m − 1 «ЖТСМ». Use «ЖТСМ» only in items about disclosed rates, or where the item lists every payment that goes into it. A Track A item can test the difference.
- For deposits, state the capitalisation frequency: «сыйақы ай сайын капиталдандырылады». If the day count matters, state it (Kaspi uses 30/360: «(сома × мөлшерлеме × 30 күн) / 360 күн»).

### 5.2 Timing
- Cash flows: «жыл соңында» (end of year) unless stated otherwise.
- Loan payments: monthly, at the end of each month, no fees or insurance: «Ай сайынғы төлем ай соңында жасалады; комиссиялар есепке алынбайды.»
- Investment at «бастапқы кезеңде» (time 0).

### 5.3 Ratios over a period
- Annual ROE and ROA use **average** equity or assets. Either give the average directly («орташа меншікті капиталы»), or give opening and closing values and say «жыл басы мен соңындағы мәндердің орташа арифметикалық мәні».
- Never give a single balance-sheet figure and call it the denominator for an annual ratio without saying which one.

### 5.4 Percent vs percentage point
- A change from 12% to 15% is **3 пайыздық тармақ**, or **25%** relative growth. Say which one the question asks for.
- «Мөлшерлеме 2 пайыздық тармаққа өсті» and «мөлшерлеме 2%-ға өсті» are different statements. Use the first unless relative change is meant.

### 5.5 Rounding
- Round only the final answer. Intermediate steps use full precision.
- Money: whole tenge, or 2 decimals for млн / млрд. Rates: 1 or 2 decimals.
- **Answer generator convention** (one rule for the whole benchmark):
  - Compute in floats (or `Decimal` for money-heavy steps), then round once with **round-half-up**: `Decimal(str(x)).quantize(Decimal(10) ** -round, rounding=ROUND_HALF_UP)`. Python's built-in `round()` rounds half to even (`round(2.5) == 2`) and must not be used for answers.
  - `round` in the template = the digits in the rounding sentence (§3.6).
  - `tolerance` = half a unit of the last stated digit: 0.5 for `round: 0`, 0.05 for `round: 1`, 0.005 for `round: 2`. Grading accepts `|parsed − answer| ≤ tolerance + 1e-9`. This accepts a correctly rounded answer and an unrounded one close to the truth, and rejects an answer off by one unit after rounding. Don't widen it per template.
  - The stored answer is in the `unit` the question asks for, at the scale the question uses: percentages as percent numbers (15, not 0.15), money in млн or млрд if the question uses them.
  - The parser **normalises units, it does not strip them.** It reads the number (decimal comma, space separators), then converts by the scale word the model wrote: «мың» ×10³, «млн» ×10⁶, «млрд» ×10⁹, «трлн» ×10¹². Expected and parsed values are compared in base units (теңге), with the tolerance scaled the same way. So for an expected 50 млн теңге: «50 млн теңге» and «50 000 000 теңге» are correct; «50 млрд теңге» and «50 теңге» are wrong. A bare number with no scale word is read in the unit the question asked for. A `%` answer must stay a percent; a «пайыздық тармақ» answer is compared as a number of points.

### 5.6 Taxes
- Name the tax and give its rate in the item, even if it is the statutory rate. The model is tested on reasoning, not on recalling the rate.

---

## 6. Difficulty comes from finance, not language [prompt]

| Level | What it requires | Example |
|---|---|---|
| Easy | One formula, direct substitution | ROE from net income and average equity |
| Medium | A conversion or a multi-term formula | Annual nominal rate → monthly, then annuity payment. NPV of three given cash flows. |
| Hard | **Two or more dependent steps**: an intermediate financial quantity must be computed first | Net income from revenue, expenses, interest and CIT, then ROE on average equity from opening and closing equity. Cash flows from revenue minus costs minus tax, then NPV. |

Longer text or more numbers in the same single formula does **not** make an item harder.

Note on the review's NPV example: with three given cash flows it is a single formula, so it is **medium** under this rule, not hard. A hard version is in §7.4.

---

## 7. Reference examples

Revised from the external review. YAML matches the planned `benchmark/track_b/templates_kk.yaml`; field names may change when that file is built. All answers below were recomputed in Python.

### 7.1 ROE (banking, easy)

Changes from the review: rounding sentence added; variables constrained; «оның рентабельділігі» replaced, since «оның» points to the bank and «банктің рентабельділігі» is not ROE.

```yaml
id: roe
topic: banking
difficulty: easy
wordings:
  - "Банктің бір жылдағы таза пайдасы {net_income} млрд теңгені, ал орташа меншікті капиталы {equity} млрд теңгені құрады. Меншікті капиталдың рентабельділігін (ROE) есептеңіз. Жауапты ондық үлеске дейін дөңгелектеңіз."
  - "Жыл қорытындысы бойынша банк {net_income} млрд теңге таза пайда алды. Банктің орташа меншікті капиталы {equity} млрд теңге болса, меншікті капиталдың рентабельділігі (ROE) қанша пайызды құрайды? Жауапты ондық үлеске дейін дөңгелектеңіз."
  - "Банктің бір жылдағы таза пайдасы {net_income} млрд теңге, орташа меншікті капиталы {equity} млрд теңге болды. Таза пайданың орташа меншікті капиталға қатынасы қанша пайызды құрайды? Жауапты ондық үлеске дейін дөңгелектеңіз."   # paraphrase, no "ROE" keyword (§2)
variables:
  equity: [100, 3000]          # млрд теңге
  roe_target: [5, 35]          # %, sampled, not shown
derived:
  net_income: round(equity * roe_target / 100)
formula: net_income / equity * 100
unit: "%"
round: 1
tolerance: 0.05
```

Rendered: «Банктің бір жылдағы таза пайдасы 120 млрд теңгені, ал орташа меншікті капиталы 800 млрд теңгені құрады. Меншікті капиталдың рентабельділігін (ROE) есептеңіз. …» → **15,0%**

### 7.2 Annuity payment (loans, medium)

Changes from the review: payment timing and no-fees stated; rounding sentence added.

```yaml
id: annuity_payment
topic: loans
difficulty: medium
wordings:
  - "Банк {months} ай мерзімге жылдық {rate}% номиналды пайыздық мөлшерлемемен {principal} теңге несие берді. Несие аннуитеттік әдіспен өтеледі, төлемдер әр айдың соңында жасалады, комиссиялар есепке алынбайды. Ай сайынғы төлем сомасын есептеңіз. Жауапты теңгемен беріп, бүтін санға дейін дөңгелектеңіз."
  - "Қарыз алушы банктен {principal} теңге несие алды. Несие мерзімі – {months} ай, жылдық номиналды пайыздық мөлшерлемесі – {rate}%. Несие аннуитеттік әдіспен өтеледі, төлем әр айдың соңында жасалады, комиссиялар жоқ. Ай сайынғы төлем қанша теңгені құрайды? Жауапты бүтін санға дейін дөңгелектеңіз."
variables:
  principal: [500000, 20000000]   # step 100000
  rate: [12, 25]
  months: [12, 120]               # multiples of 6
formula: principal * (rate / 1200) / (1 - (1 + rate / 1200) ** (-months))
unit: теңге
round: 0
tolerance: 0.5
```

Rendered with 5 000 000 / 15% / 36 ай → **173 327 теңге** (173 326,64).

### 7.3 NPV, three years (corporate, medium)

Changes from the review: re-graded to medium (§6); sign-neutral question; rounding sentence added.

```yaml
id: npv_3_years
topic: corporate
difficulty: medium
wordings:
  - |
    Компания инвестициялық жобаны іске асыруды жоспарлап отыр. Бастапқы инвестиция көлемі – {investment} млн теңге.
    Жыл соңында күтілетін таза ақша ағындары:
    1-жыл – {cf1} млн теңге
    2-жыл – {cf2} млн теңге
    3-жыл – {cf3} млн теңге
    Жылдық дисконттау мөлшерлемесі {rate}% болса, жобаның таза келтірілген құнын (NPV) есептеңіз. Жауапты млн теңгемен беріп, жүздік үлеске дейін дөңгелектеңіз.
  - "Инвестициялық жобаның бастапқы құны {investment} млн теңгені құрайды. Жыл соңында түсетін таза ақша ағындары бірінші жылы {cf1} млн теңге, екінші жылы {cf2} млн теңге және үшінші жылы {cf3} млн теңге болады деп күтілуде. Жылдық дисконттау мөлшерлемесі – {rate}%. Жобаның таза келтірілген құнын (NPV) анықтаңыз. Жауапты млн теңгемен беріп, жүздік үлеске дейін дөңгелектеңіз."
variables:
  investment: [50, 500]
  cf1: [10, 200]
  cf2: [10, 200]
  cf3: [10, 200]
  rate: [8, 20]
constraints:
  - "cf1 + cf2 + cf3 between 0.8 * investment and 1.8 * investment"   # keeps NPV near zero, either sign
formula: -investment + cf1 / (1 + rate/100) + cf2 / (1 + rate/100)**2 + cf3 / (1 + rate/100)**3
unit: млн теңге
round: 2
tolerance: 0.005
```

Rendered with 100; 40, 50, 60; 12% → **18,28 млн теңге**.

### 7.4 NPV with derived cash flows (corporate, hard)

A hard version under §6: the cash flows have to be computed first.

Assumptions, all stated in the item so there is one answer:

- The whole initial investment is equipment bought at the start of year 1 (time 0). It is the only investment: no further capital expenditure and no investment in working capital.
- The equipment is depreciated straight-line over 3 years to **zero residual value**, and is not sold at the end.
- Revenue and operating expenses are the same each year and are received or paid at the end of the year.
- Tax: CIT at 20% on (revenue − operating expenses − depreciation). The constraint keeps this profit positive every year, so no tax losses arise.
- Operating cash flow = profit after tax + depreciation. Only these operating cash flows fall at year end; the initial investment is at time 0.

```yaml
id: npv_derived_cf_3_years
topic: corporate
difficulty: hard
wordings:
  - |
    Компания жаңа жабдық сатып алу жобасын қарастырып отыр. Жабдық бірінші жылдың басында {investment} млн теңгеге сатып алынады, жобада басқа инвестиция (қосымша күрделі шығын немесе айналым капиталына салым) жоқ.
    Жоба үш жыл бойы жыл сайын {revenue} млн теңге түсім әкеледі, жылдық операциялық шығыстар (амортизациясыз) – {opex} млн теңге. Түсім мен шығыстар әр жылдың соңында түседі және төленеді.
    Жабдық үш жыл ішінде желілік әдіспен толық амортизацияланады, тарату құны нөлге тең. Корпоративтік табыс салығы салық салынғанға дейінгі пайдаға 20% мөлшерлемемен есептеледі. Жыл сайынғы таза ақша ағыны салық салынғаннан кейінгі пайда мен амортизацияның қосындысына тең.
    Жылдық дисконттау мөлшерлемесі {rate}% болса, жобаның таза келтірілген құнын (NPV) есептеңіз. Жауапты млн теңгемен беріп, жүздік үлеске дейін дөңгелектеңіз.
variables:
  investment: [60, 600]
  revenue: [50, 500]
  opex: [20, 400]
  rate: [8, 20]
constraints:
  - "revenue - opex - investment / 3 > 0"      # taxable profit positive each year
formula: |
  dep = investment / 3
  cf = (revenue - opex - dep) * (1 - 0.20) + dep
  -investment + sum(cf / (1 + rate/100)**t for t in 1..3)
unit: млн теңге
round: 2
tolerance: 0.005
```

Rendered with 90; 120; 50; 12% → depreciation 30, yearly cash flow 62, **NPV = 58,91 млн теңге**.

⚠ «тарату құны» (residual / salvage value; CORPUS: KEGOC FS 2024, KDIF FS 2023, replacing «жою құны», 0 hits) and «күрделі шығын» (capital expenditure) are new terms here; reviewer to check.

⚠ The CIT rate (20%) must be checked against the Tax Code in force before freezing.

**Frozen benchmark wording.** §7.4 and the Track B templates keep «желілік әдіспен» and any other wording they were frozen with. The 2026-12-18 decisions in §2 (straight-line method, earned premiums) apply to new text such as dataset2 and change no benchmark item.

---

## 8. QA checklist

Checks come in two kinds:

- **Error (hard)**: the item is wrong or ambiguous. It is rejected or must be fixed before it can be accepted.
- **Warning (soft)**: a style concern. It goes to the human reviewer with the item and never rejects it by itself.

### Automatic (code)

Errors:

- [ ] Render every template at min, max and two middle values; no `{` or `}` left.
- [ ] No Latin letters inside Cyrillic words: `re.search(r'[а-яәғқңөұүһі][a-z]|[a-z][а-яәғқңөұүһі]', text, re.I)` must be empty.
- [ ] No hyphen-suffix directly after a bare placeholder: template text must not match `\}-[а-яәғқңөұүһі]` unless the placeholder is followed by `%`, or the suffix is a Rule 3 ordinal.
- [ ] Decimal comma, space thousands separator in the rendered text.
- [ ] Answer within realistic bounds for the topic; answer not stated in the question; constraints hold.
- [ ] Every wording of a template gives the same answer for the same seed.
- [ ] Rounding sentence present and matching `round`; `tolerance` = half a unit of the last digit (§5.5).
- [ ] The answer unit is stated or fixed by the question (§3.6).
- [ ] A term from the *Avoid* list (§3.4, §3.5), or «ЖТСМ» used for a computed compounding rate (§5.1).

Warnings:

- [ ] A term from an *Acceptable* column or a paraphrase (allowed; logged so the reviewer can check it defines the same quantity).
- [ ] A financial term not in §2 at all (may be fine; reviewer decides, then add it to §2).
- [ ] The same concept named two ways within one item.
- [ ] Very long sentences (over ~35 words) or bureaucratic chains (§3.4).

### Human (native reviewer)

- [ ] Reads as if written in Kazakh, not translated. No calques.
- [ ] Terms match §2; same concept, same term throughout the item.
- [ ] Possessive and case endings agree after substitution.
- [ ] Rates: annual? nominal or effective? compounding / capitalisation stated?
- [ ] Timing stated (end of year / end of month / time 0).
- [ ] Percent vs percentage point is unambiguous.
- [ ] Rounding sentence present and matches the template.
- [ ] Difficulty label matches §6.
- [ ] Solve it yourself; compare with the stored answer.

### Track A critic prompt block [prompt]

These rules decide whether a Track A item is accepted, revised or rejected. Critic models, coding agents and human reviewers all apply them, so items are judged the same way. Be neither lenient nor harsh: report an ERROR only when you can say exactly what is wrong and would bet on it. If you are unsure, it is a WARNING. An easy item is not a flawed item.

**Verdict.** `pass` (accept): no ERROR. Warnings go to the human reviewer with the item. `revise`: at least one ERROR that a rewrite can fix. `concept_unusable` (reject): the passage cannot support a finance concept question, for example it only reports figures or lists document titles. Use it rarely.

**Allowed knowledge.** The passage plus general finance: what a finance textbook or a bank's customer page would say (what an underwriter, a provision or core inflation is). This is allowed both for the key and for ruling out distractors.

**ERROR codes.** Each applies only in the case described.

| Code | ERROR when | Not an ERROR |
|---|---|---|
| GOLD_NOT_SUPPORTED | The key is wrong, or right only under a reading the passage contradicts. | The key gives the standard meaning and the passage uses the term that way, even if the passage also has a narrower technical definition. |
| MULTIPLE_CORRECT / NO_CORRECT | An expert could defend a second option, or no option is right. | A related distractor that is clearly narrower or a different concept. If in doubt, WARNING. |
| AMBIGUOUS_QUESTION | Two reasonable readings of the question lead to different keys. | The rest of the question picks one reading. |
| TERM_MISUSED | A passage term is used with a different meaning (e.g. «өтелу мерзімі» as payback when the passage means loan maturity). | |
| TERM_WRONG | A term is factually wrong for the concept, or an option carries a made-up abbreviation (pilot-05: «(ННШ)», «(ТТҚ)», «(ДКТ)» attached to distractors to make them look official). Invented abbreviations teach false terms and can mark options as fake. | A different synonym: that is TERM_NOT_PREFERRED (WARNING). An established abbreviation from §2 or the passage («ЖІӨ», «ҚҚС»). |
| OUTSIDE_KNOWLEDGE | The key needs knowledge beyond the passage and general finance: local programme rules, figures from a specific law, internal company procedures. | General finance knowledge, as defined above. |
| TRIVIA | The item asks for a company fact: a figure, date, name, or which internal document or methodology covers something. | A basic or easy definition question about a real finance term, even one the passage only names in a document title. |
| TERM_NOT_NEEDED | A reader who knows no finance can rule out all three distractors from everyday word meanings, or the item is still answerable with the key term replaced by «[ТЕРМИН]» (special cases below). Always an ERROR for: a question on how **one** quantity changes (артады / төмендейді / өзгермейді), since common sense answers it (term_implication must state the effect on two related quantities); a concept that is not finance (HR policy, workplace ethics, IT security); a word whose meaning is the same in everyday Kazakh («лицензия», «шарт»). | A transparent compound term («проинфляциялық шок», «төлем қабілеттілігі») is fine when the distractors are meanings its word parts could also carry. Corporate governance terms («мүдделер қақтығысы») are finance. |
| ANSWER_LEAK | The key can be found without knowing the term: only the key repeats a root from the question or excerpt; the key is clearly the longest or most detailed option (code sends an item back when the key is over 20% and at least 4 characters longer than every distractor); or the key is singled out, being the only option on the stem's topic or dimension, even through a synonym (pilot-04: the stem asks about «тәуекелге бағдарланған қадағалау» and only the key mentions risks, as «қатерлер»). All four options must be variations on the same dimension. | A synonym or paraphrase with no shared root, when the distractors are on the same dimension («өзара қатысы бар» vs «байланысқан» among four kinds of client group). Generic roots («қаржы», auxiliary «кел-», «бол-»). The naming-question overlap (special cases below). |
| DISTRACTOR_IMPLAUSIBLE | Two or more of the three distractors can be ruled out without finance knowledge (absurd, contradict the question, another category), so elimination solves the item. Report one issue per weak distractor, with its letter as location. | One weak distractor: WARNING with the same code. Code downgrades it if a critic marks a single distractor ERROR. |
| LANGUAGE_ERROR | Ungrammatical Kazakh, wrong case or possessive endings, Latin letters inside Kazakh words. | Grammatical but stiff: SOUNDS_TRANSLATED. |

BLIND_MISMATCH is set by code, never by a critic.

**Special cases.**

- *Naming question* ("what is this called?", options are terms). The stem describes the concept and the key names it: that is the format. If all four options are real terms of the same kind, the item is term-dependent and not a leak. It is ANSWER_LEAK only if the stem contains a root of the key («делдалдық қызмет» → «делдал»), and TERM_NOT_NEEDED only if a distractor is not a real term of that kind.
- *Excerpt shown with the question* (interpret_in_context). Showing the term in use is the point of the subtype, so run the «[ТЕРМИН]» test on the question and options, not the excerpt. It is an ERROR (ANSWER_LEAK) only if a sentence of the excerpt states what the key says, so the item becomes reading comprehension.
- *Passage that lists document titles.* An item asking which document or methodology covers something is TRIVIA (revise: ask about the concept). A general finance term named in a title can be tested as a general concept. concept_unusable only if no title or sentence names a general finance concept.
- *Errors in the source passage* (typos, PDF extraction artefacts such as «пулдардыі», broken grammar) are not item errors. Never report them as an ERROR; at most a WARNING (OTHER, location "context") when the test taker sees them in the excerpt. The writer must never edit the evidence quote or the excerpt to fix them: both stay verbatim from the passage (code checks this). Judge only the text the writer wrote.
- *Severity is fixed for WARNING codes.* TERM_NOT_PREFERRED, SOUNDS_TRANSLATED, TOO_LONG and OTHER are always WARNING; code downgrades them if a critic marks them ERROR. If a problem is an ERROR, use the ERROR code that fits it.
- *The stem rules out the distractors.* Read each distractor against the stem's own words. If a word in the stem contradicts it, it needs no finance knowledge to rule out. When this holds for two or more distractors, it is an ERROR (DISTRACTOR_IMPLAUSIBLE), even if each distractor is a real term. Batch-01 examples: «бюджеттік кредит», where the stem says the money is repaid and every distractor is non-repayable; «өзге жиынтық кіріс», where the stem excludes profit and every distractor says «пайда». When the key is the only option that matches an everyday word in the stem, it is ANSWER_LEAK. Example: «жасыл облигациялар», where «жасыл» means environmental and the key is the only environmental option.
- *Distractor count is checked by code.* DISTRACTOR_IMPLAUSIBLE ERRORs whose locations name only one option letter are downgraded to WARNING (pilot-05: Haiku raised one weak distractor as an ERROR 26 times).

**WARNING codes.** Reported for the human reviewer; they never reject an item.

- TERM_NOT_PREFERRED: a term differs from §2 *Preferred*. A listed *Acceptable* term, the source passage's term or an exact paraphrase is fine and is not reported.
- SOUNDS_TRANSLATED: grammatical but translated, bureaucratic or stiff. Suggest a more natural wording.
- TOO_LONG: noticeably longer than it needs to be.
- OTHER: anything else worth a look, such as an item that is very easy.

---

## 9. Open items for the native-speaker reviewer

1. ROE: settled by ADILET-59 («меншікті капиталдың рентабельділік коэффициенті»). Only the short form for questions is left to confirm.
2. кірістілік vs табыстылық for investment returns.
3. несие vs кредит vs қарыз as the default loan term in Track B.
4. NPV: «таза келтірілген құн» (preferred here) vs «таза дисконтталған кіріс» (most frequent in ADILET-59). IRR now follows ADILET-59 («ішкі кірістілік нормасы»).
5. «инвестицияның өтелу мерзімі» vs «жобаның өзін-өзі ақтау мерзімі» for payback.
6. «аннуитеттік» vs «аннуитетті».
7. «%-ға» vs «пайызға» as the house style.
8. The number-suffix table in §3.3 (corrected: елуді, елудің).
9. ЖТСМ vs СЖТМ as the abbreviation.
10. «дивидендтік кірістілік»: still no source. («күрделі пайыз» and «жай пайыз» are now confirmed by the Banking Ombudsman.)
