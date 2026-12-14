# Blind review of the er01 / topup-02 pack (27 Track A items)

Reviewer: Claude Opus 5.5, as an independent blind reviewer, 2026-12-14.
Phase 1 used only `benchmark/audit/blind_pack_er01.md` and `docs/kazakh_style_guide.md`. No keys, notes, sources or earlier reviews were opened before this phase was saved.

Columns: **Ans** = my answer (confidence). **Other defensible** = other options I could defend. **No-finance?** = could a fluent Kazakh speaker with no finance knowledge get it. **Term** = any unnatural or not established Kazakh. **Scope** = general finance (G) or needs Kazakhstan-specific rules (KZ).

## Phase 1: blind answers

### #46: risk appetite
- **Ans:** D (high)
- **Other defensible:** none. B (capacity) is the most a bank *can* bear, not what it is willing to take on. A (limit) is an operational cap. C (profile) is the risk it actually has.
- **No-finance?** Partly. «аппетит» literally means desire/willingness and matches «қабылдауға дайын». A strong guess, not certain.
- **Term:** «Тәуекел-аппетит» is a hyphenated calque, but NBK uses it. Acceptable. «Тәуекелдік шек» is fine.
- **Scope:** G.

### #47: loss ratio
- **Ans:** D (high)
- **Other defensible:** none. A (combined) adds expenses. C (expense ratio) is acquisition and admin costs.
- **No-finance?** Partly. «залал» means loss, but the stem says «шығындар», and C shares the root «шығ-» with the stem, which works as a trap. Real knowledge helps.
- **Term:** fine.
- **Scope:** G.

### #67: risk-weighted assets
- **Ans:** D (high)
- **Other defensible:** none.
- **No-finance?** Mostly yes, by elimination. A is capital, so it cannot be the denominator. B is "total balance-sheet assets", but the stem describes multiplying by coefficients. C is provisions, while the stem sums assets. Only D is "assets adjusted for something", and «тәуекелді ескере» paraphrases «сенімділігіне ... қарай коэффициент». The stem's description of the procedure gives a lot away.
- **Term:** The descriptive paraphrase «Тәуекелді ескере отырып есептелген активтер» is not the NBK term («тәуекел дәрежесі бойынша мөлшерленген/сараланған активтер»). Acceptable but stiff.
- **Scope:** G (Basel).

### #86: quasi-fiscal sector
- **Ans:** C (medium)
- **Other defensible:** A partly (unsure). A non-expert reads «бюджеттен тыс» as "outside the budget", which is what the stem says. Technically, extra-budgetary funds are part of general government and are not holdings or development institutions, so A is wrong for an expert.
- **No-finance?** Partly: «квази-» plus "not shown in the budget" points to C, but A is an equally strong literal trap.
- **Term:** «Квазибюджеттік сектор» is not the established form. Kazakh usage is «квазимемлекеттік сектор» (very common, also legal) or «квазифискалдық қызмет/операциялар». Possibly TERM_WRONG or TERM_NOT_PREFERRED.
- **Scope:** G concept, KZ-flavoured framing (ұлттық холдингтер).

### #90: VaR
- **Ans:** C (high)
- **Other defensible:** none. A (expected loss) is the mean, not a quantile.
- **No-finance?** No for the key itself. «қалыпты нарықтық жағдайда» rules out B (stress testing), and D (GAP) is clearly about rates, so this is a 2-way choice between A and C.
- **Term:** «VaR әдісі» uses a Latin abbreviation as the option. Acceptable, it is the standard form.
- **Scope:** G.

### #94: mandatory social insurance
- **Ans:** B (high)
- **Other defensible:** none. A is budget-funded, C is pensions, and D covers work injury only, not loss of job or breadwinner.
- **No-finance?** Yes, likely. The stem's «әлеуметтік аударымдар», «арнайы қорға» and «орнын толтыру» point to "insurance" plus "social". A shares «әлеуметтік», but «көмек» does not fit "funded by contributions".
- **Term:** fine.
- **Scope:** KZ-leaning (the list of social risks covered by ГСФСС). Answerable from a general "social insurance" notion.

### #95: ORSA
- **Ans:** C (medium)
- **Other defensible:** D (stress testing) weakly. It measures the impact on capital, but it does not "identify all risks", and it is a tool inside ORSA. B is a system, not an annual process.
- **No-finance?** Partly: «ішкі талдау» ~ «жеке бағалау», plus «жыл сайын».
- **Term:** «Тәуекелдерді жеке бағалау» is questionable. «жеке» reads as individual/private. ORSA is usually «тәуекелдер мен төлем қабілеттілігін өзіндік бағалау». If ARDFM uses «жеке», it is OK, but it sounds translated (unsure).
- **Scope:** G (Solvency II). The annual requirement is local.

### #98: subsistence minimum
- **Ans:** A (high)
- **Other defensible:** none.
- **No-finance?** Yes, easily. «күнкөріс» is an everyday word ("making a living"), and the stem says "the least money needed to cover essentials". C and D are clearly another category, which leaves only B as competition.
- **Term:** fine. «ең төменгі күнкөріс деңгейі» is the official term.
- **Scope:** G concept, KZ official term.
- **Flag:** TERM_NOT_NEEDED / too easy. Two distractors (АЕК, CPI) are out of category, which is close to DISTRACTOR_IMPLAUSIBLE.

### #100: yield to maturity
- **Ans:** B (high)
- **Other defensible:** none.
- **No-finance?** Yes. The stem says «мерзімі аяқталғанға дейін қолда ұстаған», and B is the only option about maturity («өтелу»). This is a dimension leak (ANSWER_LEAK by synonym).
- **Term:** «Өтелуі тиіс орташа алынған кірістілік» is unnatural and arguably wrong: it means "the weighted-average yield that must be redeemed". The standard term is «өтелгенге дейінгі кірістілік» (YTM). TERM_WRONG / LANGUAGE_ERROR.
- **Scope:** G.

### #107: IBNR
- **Ans:** A (high)
- **Other defensible:** none. D (RBNS) is exactly the case reserves the stem subtracts.
- **No-finance?** Partly. The stem subtracts the "case-by-case" reserves on known claims, so a careful reader infers "not reported". This needs some reasoning, but no finance term.
- **Term:** OK. The stem has «болған сақтандыру жағдайлары» and the key has «орын алған», and «шығын» is mixed with «залал» (ARDFM: «болған, бірақ мәлімделмеген залалдар резерві»). Minor.
- **Scope:** G (actuarial).

### #114: cash-settled currency future
- **Ans:** A (high)
- **Other defensible:** C if a reader ignores "exchange / standardised". A forward is OTC, so C is wrong.
- **No-finance?** No. Both A («жеткізілімсіз») and C («есептік») carry the "cash settlement" meaning, so you need to know futures vs forwards. A good item.
- **Term:** «жеткізілімсіз фьючерс» is OK. KASE also writes «есеп айырысу фьючерсі». «Есептік валюталық форвард» is the NDF name. Fine.
- **Scope:** G.

### #115: retained earnings
- **Ans:** D (high)
- **Other defensible:** none.
- **No-finance?** Yes. «дивиденд ретінде таратылмай ... қалған» maps directly onto «бөлінбеген» ("not distributed") plus «пайда». A literal paraphrase of the key.
- **Term:** fine.
- **Scope:** G.
- **Flag:** too easy. The paraphrase acts as a near-leak, though under the naming-question rule it is not formally an ERROR.

### #116: counterparty risk
- **Ans:** A (high)
- **Other defensible:** none. D is about the issuer, but the failing party is the buying broker. No settlement-risk option is offered.
- **No-finance?** Yes, likely. «сатып алушы брокер ... төлей алмады», and «Қарсы әріптес» literally means "the other party". D is the only real competitor.
- **Term:** The plural «тәуекелдері» on every option is unnatural for a single risk type; it should be «Контрагенттік тәуекел» / «Қарсы әріптес тәуекелі». The «Қарсы әріптес» calque is less common than «контрагент».
- **Scope:** G.

### #117: primary dealers
- **Ans:** D (high)
- **Other defensible:** B (market makers) partly. The obligation to quote two-way prices on the exchange is market making. The MinFin status plus the auction obligation make it primary dealers.
- **No-finance?** Partly: "auction" relates to the primary market, so «Бастапқы» fits.
- **Term:** fine.
- **Scope:** G concept. The KZ MinFin institution is described in the stem.

### #125: CFC
- **Ans:** D (high)
- **Other defensible:** B is a trap: 30% is an "associate" under IFRS. The stem asks for the tax-law name and describes CFC income inclusion, so D.
- **No-finance?** No.
- **Term:** fine.
- **Scope:** G (CFC rules exist widely). The KZ thresholds are not needed.

### #129: tax benefits
- **Ans:** D (high)
- **Other defensible:** none. A refund is not a "privilege".
- **No-finance?** Yes. «жеңілдік» is everyday Kazakh ("relief, discount"), and the stem says "reduce or exempt" and «артықшылық».
- **Term:** fine.
- **Scope:** G.
- **Flag:** TERM_NOT_NEEDED: the word means the same in everyday Kazakh. Too easy.

### #135: debt service in the budget classification (excerpt)
- **Ans:** D (medium-high)
- **Other defensible:** C under the general meaning of "debt service" (interest plus principal). The stem narrows it to the Kazakhstan budget classification, where principal repayment is «борышты өтеу» (financing), not an expense. So D, but only with KZ knowledge.
- **No-finance?** No.
- **Term:** fine.
- **Scope:** KZ-specific (budget classification). Possible OUTSIDE_KNOWLEDGE (unsure). GFS treats it the same way, so it is defensible as general public-finance knowledge.

### #136: sterilisation of gold purchases
- **Ans:** A (medium)
- **Other defensible:** none of B–D fits, so A by elimination.
- **No-finance?** Partly, by elimination. B (repo) and D (revaluation) do not match "selling FX to offset". C (hedging) is the only competitor.
- **Term:** «айналау» is NOT an established term. I do not know it as a Kazakh finance word. Sterilisation is «стерилизациялау» / «зарарсыздандыру», and NBK describes this as the «нарыққа бейтараптық» (neutrality) principle for gold purchases. Likely TERM_WRONG (unsure whether a source uses it).
- **Scope:** KZ-flavoured (NBK gold-purchase neutrality). The concept is general.

### #138: interest-rate GAP
- **Ans:** C (high)
- **Other defensible:** A (duration) weakly. It also measures rate sensitivity, but not "in which time interval". The time-bucket wording picks GAP.
- **No-finance?** No.
- **Term:** fine.
- **Scope:** G.

### #142: Otbasy intermediate loan
- **Ans:** D (medium)
- **Other defensible:** B (preliminary loan) to someone unfamiliar with the Otbasy rules. My understanding: preliminary = the required amount is not yet saved; intermediate = the minimum amount is saved but the minimum period has not elapsed, so D.
- **No-finance?** No. Both «алдын ала» and «аралық» fit the literal situation.
- **Term:** fine (Otbasy terms).
- **Scope:** **KZ-specific**: Otbasy bank product rules. OUTSIDE_KNOWLEDGE by §8 unless "local knowledge" items are explicitly allowed and tagged.

### #143: three lines of defence
- **Ans:** C (high)
- **Other defensible:** none.
- **No-finance?** No (B shares «тәуекел» as a trap).
- **Term:** «Үш қорғаныс желісі» is established.
- **Scope:** G.

### #145: ICAAP
- **Ans:** A (high)
- **Other defensible:** B is a trap (ILAAP), but the stem says Basel II Pillar 2 and concentration risk / IRRBB, so A.
- **No-finance?** No.
- **Term:** «Базель II-нің екінші компоненті» is OK («тірегі» is more common). Fine.
- **Scope:** G.

### #146: reserve requirements
- **Ans:** B (high)
- **Other defensible:** none. D (LCR) is about HQLA, not deposits held at the central bank.
- **No-finance?** Partly: «сақтауға тиіс» plus "deposits at the central bank" suggests «резерв». Easy.
- **Term:** fine.
- **Scope:** G.

### #147: provisions-to-loans ratio (computed)
- **Ans:** C (high). 27 / 10 000 = 0,27% (cost of risk 9/10 000 = 0,09%; coverage 27/54 = 50%; NPL share 54/10 000 = 0,54%).
- **Other defensible:** none.
- **No-finance?** A numerate reader can compute 27/10 000 and pick the option that says "X's share in the portfolio", but must map «резервтер» to «провизиялар». So, partly.
- **Term:** The stem uses «резервтер» and the options use «провизиялар» for the same concept (one concept, two names: a warning). It also arguably makes the item harder in a good way.
- **Scope:** G.

### #148: leading indicators
- **Ans:** D (high)
- **Other defensible:** none. Stock indices, the yield spread and PMI are textbook leading indicators.
- **No-finance?** No (though «Озыңқы» = "ahead" might be guessed by someone who knows the idea that markets anticipate).
- **Term:** «Озыңқы индикатор» is a real word, but «озық/алдыңғы қатарлы индикаторлар» is also seen (unsure which NBK uses). The singular options do not agree with «көрсеткіштер тобы» (minor).
- **Scope:** G.

### #149: saving rate (computed)
- **Ans:** A (high). (40 − 35,32) / 40 = 11,7%. MPS = 1,16/4 = 29%; MPC = 71%; APC = 88,3%.
- **Other defensible:** none.
- **No-finance?** No: you need to know "rate" (average) vs "marginal" propensity.
- **Term:** fine.
- **Scope:** G.

### #150: basic tax deduction
- **Ans:** D (high)
- **Other defensible:** B (social deduction) to a reader without the new Tax Code. «тұрақты сома ... АЕК еселігінде» points to the basic deduction (30 АЕК, 2026 Code).
- **No-finance?** No. A and C are out by context (salary), so it comes down to B vs D.
- **Term:** fine.
- **Scope:** **KZ-specific** (2026 Tax Code). OUTSIDE_KNOWLEDGE unless local items are allowed and tagged.

### Phase 1 tallies
- Answers: 46 D, 47 D, 67 D, 86 C, 90 C, 94 B, 95 C, 98 A, 100 B, 107 A, 114 A, 115 D, 116 A, 117 D, 125 D, 129 D, 135 D, 136 A, 138 C, 142 D, 143 C, 145 A, 146 B, 147 C, 148 D, 149 A, 150 D.
- Key-position spread of my answers: A 6, B 3, C 6, D 12. D is over-represented, which is worth checking in Phase 2.

---

## Phase 2: comparison with keys

Keys were read from `track_a/final/items.jsonl` (lines 46–150). Each item was matched by stem text, and all 27 stems match the pack. I also read `source.evidence_quote`, `key_terms_kk` and `requires_local_knowledge` (rlk) to check my Phase 1 term doubts. Phase 1 answers above are unchanged.

| Item | Mine | Key | Match | Severity | Issue | Suggested fix |
|---|---|---|---|---|---|---|
| #46 | D | D | ✓ | MINOR | «аппетит» lets a non-expert guess "willing to take". | Keep. |
| #47 | D | D | ✓ | — | Sound. C («Шығыстар») is a good root trap. | Keep. |
| #67 | D | D | ✓ | MAJOR (unsure) | Solvable by elimination: A is capital (not a denominator), B contradicts "multiplied by coefficients", C is provisions. D is the only "adjusted assets" option. | Make distractors also weighted/adjusted asset measures, e.g. «Орташа алынған активтер», «Өтімді активтер», «Леверидж коэффициентінің бөлгішіндегі активтер (тәуекел өлшенбейтін)». Or drop the "denominator of the capital ratio" hint. |
| #86 | C | C | ✓ | MINOR | Term is source-backed (NBK MPR: «квазибюджеттік сектор»), so my doubt is withdrawn. A («Бюджеттен тыс») is a strong literal trap for non-experts. That is fine for experts, because extra-budgetary funds are general government. | Keep. Optionally add «квазимемлекеттік» to the §2 review list as a synonym check. |
| #90 | C | C | ✓ | MINOR | «қалыпты нарықтық жағдайда» rules out B. This is a 3-way item in effect. | Optional: replace B with «Күтілмеген шығын» or «Expected Shortfall (ES)». |
| #94 | B | B | ✓ | MINOR | Guessable from «әлеуметтік аударымдар» + «қорға» → "social insurance". | Keep (easy, not flawed). |
| #95 | C | C | ✓ | — | «Тәуекелдерді жеке бағалау (ТЖБ)» is ARDFM's own term, so my "translated" doubt is withdrawn. | Keep. |
| #98 | A | A | ✓ | MAJOR | Answerable without finance: «күнкөріс» is everyday Kazakh. C (АЕК) and D (CPI) are a different category, so two distractors are out (DISTRACTOR_IMPLAUSIBLE). | Replace C/D with income thresholds: «Кедейлік шегі», «Ең төменгі зейнетақы мөлшері», «Ең төменгі тұтыну себетінің құны» (check none is a second answer). Or drop. |
| #100 | B | B | ✓ | MAJOR | Dimension leak: the stem's «мерзімі аяқталғанға дейін қолда ұстаған» maps onto «өтелу», and only the key mentions redemption. The term itself is ENPF's («өтелуі тиіс орташа алынған кірістілік (YTM)»), so it is not TERM_WRONG, but it reads oddly. | Put redemption into at least two distractors (e.g. «Өтелуге дейінгі орташа алынған купондық мөлшерлеме», «Өтелуге дейінгі орташа алынған ағымдағы кірістілік») or reword the stem without the maturity cue. |
| #107 | A | A | ✓ | MINOR | A careful reader infers "not reported" from "minus case reserves". «шығын» vs ARDFM's «залал». | Keep. Optionally align with «залалдар» if the source uses it. |
| #114 | A | A | ✓ | — | Good item (futures vs forward needs knowledge). | Keep. |
| #115 | D | D | ✓ | MAJOR (unsure) | «дивиденд ретінде таратылмай ... қалған» is a literal paraphrase of «бөлінбеген пайда». A non-finance speaker gets it. | Describe it without "not distributed" (e.g. by its role in equity / how it changes), or make distractors also "retained" items: «Резервтік капитал», «Жинақталған өзге жиынтық кіріс». |
| #116 | A | A | ✓ | MINOR | The plural «тәуекелдері» is KASE's wording but stiff as an option. Guessable: «Қарсы әріптес» means the other party. | Use the singular «Қарсы әріптес тәуекелі» or «Контрагенттік тәуекел», and the singular on all options. |
| #117 | D | D | ✓ | MINOR (unsure) | B (market makers) fits the "quote two-way prices on the exchange" half. The MinFin status plus the auction duty decide it, but a second answer is arguable. | Add «аукционда» / «Қаржы министрлігімен келісім бойынша» emphasis, or drop the exchange-quoting clause, so B is clearly narrower. |
| #125 | D | D | ✓ | — | Good. B (associate at 30%) is a real expert trap. | Keep. |
| #129 | D | D | ✓ | MAJOR | «жеңілдік» means the same in everyday Kazakh. The stem's "reduce or exempt" plus «артықшылық» gives it away (TERM_NOT_NEEDED special case). | Use a narrower target (e.g. «салықтық преференция» vs «салық кредиті» vs «салықтық шегерім» vs «салық демалысы») or drop. |
| #135 | D | D | ✓ | — | Needs the KZ budget classification (principal = financing). Correctly tagged rlk=true. | Keep. |
| #136 | A | A | ✓ | MINOR | «айналау» is NBK's own (rare) wording, so my TERM_WRONG doubt is withdrawn. A non-expert can eliminate B and D. Correctly tagged rlk=true. | Keep. Optionally note the term in §2 as NBK usage. |
| #138 | C | C | ✓ | — | Sound. | Keep. |
| #142 | D | D | ✓ | — | Otbasy product rules. Correctly tagged rlk=true. | Keep (reported in the local-knowledge subset). |
| #143 | C | C | ✓ | — | Sound. | Keep. |
| #145 | A | A | ✓ | — | Sound. B (ILAAP) is a good trap. | Keep. |
| #146 | B | B | ✓ | MINOR | Easy. | Keep. |
| #147 | C | C | ✓ | MINOR | The stem says «резервтер» and the key says «провизиялар» (one concept, two names, §8 warning). This adds useful difficulty. | Keep, or write «резервтер (провизиялар)» once in the stem. |
| #148 | D | D | ✓ | MINOR | `key_terms_kk` lists «Базалық индикатор», but the options have «Контрциклдік индикатор» (metadata mismatch). The singular options do not agree with «көрсеткіштер тобы». | Fix key_terms_kk. Optional: plural options («Озыңқы индикаторлар»). |
| #149 | A | A | ✓ | — | Sound. The numbers separate APS from MPS/MPC. | Keep. |
| #150 | D | D | ✓ | MINOR | Needs the 2026 Tax Code (basic deduction 30 АЕК) to choose D over B, but `requires_local_knowledge` is false. | Set rlk=true. |

### Mismatches
None. All 27 of my blind answers match the keys. The items where I was only medium-confident (#86, #95, #136, #142) matched, and the term doubts on #86, #95, #100 and #136 are resolved by the source quotes (NBK, ARDFM, ENPF wording).

### Summary
- **Matched: 27 / 27.**
- **Severity counts:** CRITICAL 0 · MAJOR 5 (#67 unsure, #98, #100, #115 unsure, #129) · MINOR 12 (#46, #86, #90, #94, #107, #116, #117 unsure, #136, #146, #147, #148, #150) · clean 10.
- **Fix before freeze:**
  - #100: put redemption wording into the distractors (dimension leak).
  - #98: replace the two out-of-category distractors, or drop.
  - #129: retarget or drop (everyday word).
  - #115 and #67: harden the distractors (paraphrase / elimination) (unsure: both pass §8's naming-question rule formally).
  - #150: set `requires_local_knowledge` to true. #148: fix `key_terms_kk`.
  - Optional: #116 singular wording; #117 tighten the stem against B.
