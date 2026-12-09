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
| **STUD** | Student reference texts on investment appraisal ([4184](https://stud.kz/referat/show/4184), [98424](https://stud.kz/referat/show/98424)) | Shows the spread of NPV / IRR / payback translations. Weak authority: use only to show variation |
| **REVIEW** | The external review of the first three Track B drafts (Dec 2026), which cited ARDFM, adilet.zan.kz, Bereke Bank, an 11th-grade entrepreneurship textbook, EKTU, WKATU and Toraighyrov University materials | Starting point. Claims I could not re-check are marked ⚠ unverified |

Not reachable from the build machine: ektu.kz and textbook PDFs (blocked by the network proxy). The reviewer should spot-check the EKTU and Toraighyrov textbooks for NPV, IRR and payback.

---

## 2. Terminology dictionary [prompt]

**Rule: one concept, one Kazakh term, across the whole benchmark.** Use the *Preferred* column. An *Acceptable* variant may appear only in a Track A item whose source passage uses it, and the item must then use that variant consistently. Add the international abbreviation in parentheses on first mention where one exists: `меншікті капиталдың рентабельділігі (ROE)`.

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
| Average equity | **орташа меншікті капитал** | — | REVIEW | Define it in the item (see §5.3) |
| Working capital | **айналым капиталы** | айналым қаражаты | CORPUS: 4 vs 4 | ⚠ sources disagree |
| Depreciation | **амортизация** | тозу (wear, for fixed assets) | CORPUS: 323 vs 35 | |
| Dividends | **дивидендтер** | — | CORPUS 206 | |
| Margin | **маржа** (таза пайда маржасы) | — | CORPUS 66 | |
| Liquidity | **өтімділік** | — | CORPUS 175 | |
| Current ratio | **ағымдағы өтімділік коэффициенті** | өтімділік коэффициенті | CORPUS: «ағымдағы өтімділік» 1, «өтімділік коэффициент» 4 | ⚠ thin evidence |

### 2.2 Ratios

| English | Preferred | Acceptable | Evidence | Note |
|---|---|---|---|---|
| ROE | **меншікті капиталдың рентабельділігі (ROE)** | меншікті капиталдың табыстылығы | REVIEW (ARDFM, adilet, Bereke Bank). CORPUS has **no** full Kazakh name: Halyk writes «ROE көрсеткіші 17,1%-ды … құрады» and «RoAE». | ⚠ unverified: I could not confirm the ARDFM and adilet wording. The corpus shows ROE is usually written as the abbreviation with «көрсеткіші». |
| ROA | **активтердің рентабельділігі (ROA)** | активтердің табыстылығы | CORPUS: «Банктер активтерінің рентабельділігі … 4,6%-ға дейін өсті» (Halyk) | |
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
| Annual effective rate | **жылдық тиімді сыйақы мөлшерлемесі (ЖТСМ)** | сыйақының жылдық тиімді мөлшерлемесі | NBK-2018 (legal name); CORPUS: ЖТСМ 6 (Otbasy) | |
| Effective interest rate (IFRS, accounting) | **тиімді пайыздық мөлшерлеме** | — | CORPUS 46 (IFRS notes) | Accounting concept, different from ЖТСМ. |
| Base rate (NBK) | **базалық мөлшерлеме** | — | CORPUS 97; «базалық ставка» 0 | |
| Deposit | **депозит** | салым | CORPUS: 599 vs 497 | Both natural. Pick one per item. |
| Interest earned (on deposit) | **сыйақы** | пайыздық кіріс | KASPI; CORPUS | |
| Capitalisation of interest | **капиталдандыру** («сыйақы ай сайын капиталдандырылады») | — | KASPI; CORPUS 32 | |
| Compound interest | **күрделі пайыз** | — | REVIEW only; **0 corpus hits** | ⚠ unverified. Prefer describing the mechanism (capitalisation frequency) over naming it. |
| Simple interest | **жай пайыз** | — | REVIEW only | ⚠ unverified |

### 2.4 Investment appraisal

| English | Preferred | Acceptable | Evidence | Note |
|---|---|---|---|---|
| Cash flow | **ақша ағыны** | ақша қаражатының қозғалысы (statement title) | CORPUS: 287 vs 7 | |
| Net cash flow | **таза ақша ағыны** | — | REVIEW | |
| Initial investment | **бастапқы инвестиция** | — | REVIEW | |
| Discount rate | **дисконттау мөлшерлемесі** | дисконт мөлшерлемесі | CORPUS: 13 vs 5 | |
| Present value | **келтірілген құн** | дисконтталған құн, ағымдағы құн | CORPUS: 6 / 2 / 14 | ⚠ sources disagree. «ағымдағы құн» also means *current value*; avoid it for PV. |
| NPV | **таза келтірілген құн (NPV)** | таза дисконтталған құн; таза ағымдағы құн | CORPUS: 2 (KazTransOil); REVIEW (EKTU, regional investment portal). STUD: «таза келтірілген эффект», «ағымдағы таза құндылық». | ⚠ sources disagree. Preferred form has the best support. |
| IRR | **ішкі табыстылық нормасы (IRR)** | табыстың ішкі нормасы; жоба табыстылығының ішкі нормасы | REVIEW; STUD shows the other two. 0 corpus hits for any form. | ⚠ sources disagree, ⚠ unverified. Always add «(IRR)». |
| Profitability index | **табыстылық индексі (PI)** | рентабельділік индексі | STUD | ⚠ thin evidence |
| Payback period | **инвестицияның өтелу мерзімі** | өтелімділік мерзімі | REVIEW; STUD | ⚠ **ambiguity**: in CORPUS «өтелу мерзімі» means a *loan's maturity* (Halyk: «кредиттің өтелу мерзімін…»). Always write it with «инвестицияның / жобаның» so it can't be read as loan maturity. |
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

**Rule 4. If a suffix on a number really is needed**, generate it in code, not in the template. The suffix depends on the last spoken word of the number:

| last spoken word | examples | dative | accusative | locative | ablative | genitive |
|---|---|---|---|---|---|---|
| бір, екі, жеті, сегіз, елу, сексен, жүз, нөл | 1, 2, 7, 8, 50, 80, 100 | -ге | бір-ді, екі-ні, жеті-ні, сегіз-ді, елу-ні, сексен-ді, жүз-ді | -де | бір-ден, сексен-нен | бір-дің, екі-нің, сексен-нің |
| үш, төрт, бес, жетпіс | 3, 4, 5, 70 | -ке | -ті | -те | -тен | -тің |
| алты, тоғыз, он, жиырма, отыз, тоқсан, мың, миллион | 6, 9, 10, 20, 30, 90, 1000 | -ға | алты-ны, тоғыз-ды, он-ды, жиырма-ны, отыз-ды, мың-ды | -да | алты-дан, он-нан, мың-нан | алты-ның, он-ның, отыз-дың |
| қырық, алпыс, миллиард | 40, 60 | -қа | -ты | -та | -тан | -тың |

This table should become a tested helper (`kk_case(n, case)`) in `benchmark/track_b/` if any template needs it. ⚠ Reviewer to check the table.

### 3.4 Sentence construction [prompt]

- Set the scene first, then ask. One fact per clause. For three or more inputs, use short sentences or a list/table, not one long sentence.
- Predicate at the end, verb-final order. Use the copula dash for definitions: «Несие мерзімі – 36 ай.»
- Formal imperative with -ңыз/-ңіз: «есептеңіз», «анықтаңыз», «табыңыз». Don't mix with «есепте» or «есептеңдер».
- **қанша** for amounts (қанша теңге, қанша пайыз); **неше** for counts (неше жыл, неше есе).
- Possessive chains must agree: «банктің меншікті капитал**ы**», «жобаның таза келтірілген құн**ын**».
- Prefer «құрады / құрайды» for reporting a figure, but rotate with «болды», «тең болды» to avoid monotony.
- Avoid calques: «генерациялайды», «ставка», «баланс» (for remaining debt), «период», «қайтарым», «… үшін берілді» (for a term).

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

- «Жауапты бүтін теңгеге дейін дөңгелектеңіз.»
- «Жауапты пайыздың оннан бір үлесіне дейін дөңгелектеңіз.» (one decimal)
- «Жауапты үтірден кейін екі таңбаға дейін дөңгелектеңіз.» (two decimals)

⚠ Reviewer to confirm the rounding phrasing.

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
- Say whether a rate is **номиналды** or **жылдық тиімді (ЖТСМ)**. Dividing by 12 is only right for a nominal rate.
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
  - "Банктің бір жылдағы таза пайдасы {net_income} млрд теңгені, ал орташа меншікті капиталы {equity} млрд теңгені құрады. Меншікті капиталдың рентабельділігін (ROE) есептеңіз. Жауапты пайыздың оннан бір үлесіне дейін дөңгелектеңіз."
  - "Жыл қорытындысы бойынша банк {net_income} млрд теңге таза пайда алды. Банктің орташа меншікті капиталы {equity} млрд теңге болса, меншікті капиталдың рентабельділігі (ROE) қанша пайызды құрайды? Жауапты пайыздың оннан бір үлесіне дейін дөңгелектеңіз."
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
  - "Банк {principal} теңге көлемінде несиені {months} ай мерзімге жылдық {rate}% номиналды пайыздық мөлшерлемемен берді. Несие аннуитеттік әдіспен өтеледі, төлемдер әр айдың соңында жасалады, комиссиялар есепке алынбайды. Ай сайынғы төлем сомасын есептеңіз. Жауапты бүтін теңгеге дейін дөңгелектеңіз."
  - "Қарыз алушы банктен {principal} теңге көлемінде несие алды. Несие мерзімі – {months} ай, жылдық номиналды пайыздық мөлшерлемесі – {rate}%. Несие аннуитеттік әдіспен өтеледі, төлем әр айдың соңында жасалады, комиссиялар жоқ. Ай сайынғы төлем қанша теңгені құрайды? Жауапты бүтін теңгеге дейін дөңгелектеңіз."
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
    Жылдық дисконттау мөлшерлемесі {rate}% болса, жобаның таза келтірілген құнын (NPV) есептеңіз. Жауапты үтірден кейін екі таңбаға дейін дөңгелектеңіз.
  - "Инвестициялық жобаның бастапқы құны {investment} млн теңгені құрайды. Жыл соңында түсетін таза ақша ағындары бірінші жылы {cf1} млн теңге, екінші жылы {cf2} млн теңге және үшінші жылы {cf3} млн теңге болады деп күтілуде. Жылдық дисконттау мөлшерлемесі – {rate}%. Жобаның таза келтірілген құнын (NPV) анықтаңыз. Жауапты үтірден кейін екі таңбаға дейін дөңгелектеңіз."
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

```yaml
id: npv_derived_cf_3_years
topic: corporate
difficulty: hard
wordings:
  - |
    Компания {investment} млн теңге бастапқы инвестиция қажет ететін жобаны қарастырып отыр. Жоба үш жыл бойы жыл сайын {revenue} млн теңге түсім әкеледі деп күтілуде. Жылдық операциялық шығыстар (амортизациясыз) – {opex} млн теңге. Жабдық үш жыл ішінде желілік әдіспен толық амортизацияланады. Корпоративтік табыс салығының мөлшерлемесі – 20%.
    Таза ақша ағыны = салық салынғаннан кейінгі пайда + амортизация. Барлық ақша ағындары жыл соңында түседі.
    Жылдық дисконттау мөлшерлемесі {rate}% болса, жобаның таза келтірілген құнын (NPV) есептеңіз. Жауапты үтірден кейін екі таңбаға дейін дөңгелектеңіз.
formula: |
  dep = investment / 3
  cf = (revenue - opex - dep) * (1 - 0.20) + dep
  -investment + sum(cf / (1 + rate/100)**t for t in 1..3)
```

⚠ The CIT rate (20%) must be checked against the Tax Code in force before freezing.

---

## 8. QA checklist

### Automatic (code)

- [ ] Render every template at min, max and two middle values; no `{` or `}` left.
- [ ] No Latin letters inside Cyrillic words: `re.search(r'[а-яәғқңөұүһі][a-z]|[a-z][а-яәғқңөұүһі]', text, re.I)` must be empty.
- [ ] No hyphen-suffix directly after a bare placeholder: template text must not match `\}-[а-яәғқңөұүһі]` unless the placeholder is followed by `%`, or the suffix is a Rule 3 ordinal.
- [ ] Decimal comma, space thousands separator in the rendered text.
- [ ] Answer within realistic bounds for the topic; answer not stated in the question.
- [ ] Every wording of a template gives the same answer for the same seed.
- [ ] Terms: flag any word from the *Acceptable* columns in Track B, and any word in the *Avoid* list.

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

The critic must reject an item if any of these hold, and say which:

1. A term differs from §2 *Preferred* without support in the source passage.
2. A term from the passage is used with a different meaning (e.g. «өтелу мерзімі» as payback when the passage means loan maturity).
3. The correct option depends on knowledge outside the passage and general finance.
4. Two options can be defended as correct.
5. The Kazakh is grammatical but reads as a translation from Russian or English.
6. Latin letters appear inside Kazakh words.

---

## 9. Open items for the native-speaker reviewer

1. ROE full name: «меншікті капиталдың рентабельділігі» vs «… табыстылығы» (corpus has neither; ARDFM/adilet claim unverified).
2. кірістілік vs табыстылық for investment returns.
3. несие vs кредит vs қарыз as the default loan term in Track B.
4. IRR and NPV: preferred forms have thin evidence; check against a university textbook (EKTU, Toraighyrov).
5. «инвестицияның өтелу мерзімі» for payback: clear enough, or use «өтелімділік мерзімі»?
6. «аннуитеттік» vs «аннуитетті».
7. «%-ға» vs «пайызға» as the house style.
8. The number-suffix table in §3.3.
9. Rounding sentences in §3.6.
10. «күрделі пайыз», «жай пайыз», «дивидендтік кірістілік»: no corpus evidence.
