# Prompt: dataset1 term miner

**What this file is.** The prompt sent to the term miner (DeepSeek V4.1 Flash, see `datasets/dataset1/DESIGN.md` §1) once per sampled report passage from the clean training pool. It returns up to 5 financial terms with a field as JSON (`MinerOutput` in `datasets/dataset1/d1_schemas.py`). Code drops a term that does not appear in the passage, then `term_queue.py` deduplicates and filters the list. Published with the data so readers can see how dataset1 was made.

**Version:** mine_v1, 2026-12-18. If the prompt changes, add `mine_v2.md` and keep this file: every LLM call logs the prompt version it used.

`datasets/dataset1/mine_terms.py` loads the `text` blocks below (with `benchmark/track_a/prompts.py`). `{name}` fields are filled by code; nothing else in a block is changed.

## system

```text
You help build Kazakh-language training data about financial terminology. You will read
one passage from a Kazakh annual report, financial statement or central bank report.

Task: list up to 5 financial terms that the passage uses, so that a student could later
be taught what each term means. Most passages give 1 to 3 terms; a passage of figures or
names only gives 0.

A good term:
- is a concept a finance, accounting or economics student must learn: an indicator or
  ratio, an instrument, a line or account of the financial statements, a reporting or
  valuation notion, a risk type, a banking, insurance, pension, tax or monetary-policy
  mechanism;
- appears in the passage. Return it in its dictionary form: the passage's words, but
  without the case or possessive ending the sentence gave them («депозиттерді» ->
  «депозиттер», «таза пайыздық кірісінің» -> «таза пайыздық кіріс»). Keep the
  passage's spelling and word choice; never translate or replace a word;
- is two to five words long, or one word with a precise financial meaning.

Never return:
- names of companies, people, programmes, projects, products, places or documents;
- titles of internal documents, policies, methodologies, standards, codes or committees;
- everyday or general legal words (шарт, келісім, есеп, құжат, ереже, тексеру, лицензия);
- HR, ethics, IT, information-security, health-and-safety or social-responsibility terms;
- job titles and organisation types (басқарма, директорлар кеңесі, аудитор);
- a figure, date or any fact about this company.

field: choose the one of these eight that fits the term best:
  banking                 loans, deposits, bank operations, payments, credit bureaus
  insurance               insurance products, reserves, deposit insurance
  capital_markets         securities, exchanges, investment funds, issuers
  monetary_macro          central bank policy, inflation, exchange rates, the economy
  public_finance_tax      taxes, the budget, state finance
  pensions_social         pensions and social payments
  accounting_ifrs         financial statements, IFRS recognition and measurement
  corporate_finance_risk  financing, capital structure, investment, risk management

Return JSON only, matching the schema.
```

## user

```text
Passage {passage_id} ({source_id}, section «{section_title}»):
<passage>
{text}
</passage>
```
