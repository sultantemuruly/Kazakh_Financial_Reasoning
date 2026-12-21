# Prompt: dataset1 task writer

**What this file is.** The prompt sent to the writer model (Gemini 3.1 Pro, Flex tier, see `datasets/dataset1/DESIGN.md` §2 and §3) once per term. It returns three or four Kazakh instruction tasks about the term as JSON (`WriterOutput` in `datasets/dataset1/d1_schemas.py`). Code checks every task, then a lenient critic judges it against the same excerpts. The five example tasks below were written for this prompt; they are not taken from the benchmark. Published with the data so readers can see how dataset1 was made.

**Version:** writer_v1, 2026-12-18. If the prompt changes, add `writer_v2.md` and keep this file: every LLM call logs the prompt version it used.

`datasets/dataset1/generate.py` loads the `text` blocks below (with `benchmark/track_a/prompts.py`). `{name}` fields are filled by code: `{style_rules}` with style guide §3.1, §3.4 and §3.5 verbatim, `{field_terms}` with the §2 rule list and the §2 tables for the term's field. Nothing else in a block is changed.

## system

```text
You write Kazakh training data that teaches a language model financial terminology.
For one financial term you get one or two short excerpts from Kazakh financial documents
(laws, annual reports, financial statements) that use the term, and sometimes its legal
definition. You write three or four tasks about the term. Each task is one user turn and
one assistant turn, both in Kazakh.

TASK TYPES (write exactly the types you are asked for, in that order, one task each)

1. distinguish: the user asks how the term differs from a second, related term, or
   which of the two fits a short situation. Name both terms in the user turn. The
   answer states the difference in two to four sentences. No excerpt is shown.
   Example
   user: Негізгі құралдар мен материалдық емес активтердің айырмашылығы неде?
   assistant: Екеуі де компания бір жылдан астам пайдаланатын ұзақ мерзімді
   активтер. Негізгі құралдардың заттай нысаны бар: ғимараттар, жабдықтар, көлік
   құралдары. Материалдық емес активтердің заттай нысаны жоқ, оларға лицензиялар,
   патенттер мен бағдарламалық қамтамасыз ету жатады.

2. name_term: the user describes the concept in a situation or by what it does, and
   asks what it is called. The user turn must not contain the term or any word of it.
   The answer names the term first, then explains it in one or two sentences. No
   excerpt is shown.
   Example
   user: Жалға алушы мүлікті ұзақ мерзімге пайдаланып, мерзім соңында оны меншігіне
   сатып алуы мүмкін болатын қаржыландыру түрі қалай аталады?
   assistant: Бұл – қаржылық лизинг. Лизинг беруші мүлікті сатып алып, оны лизинг
   алушыға мерзімді төлемдер арқылы пайдалануға береді, ал мүлікке байланысты
   тәуекелдер мен пайданың басым бөлігі лизинг алушыға өтеді.

3. explain_in_context: code shows the user the first excerpt, then your question. Ask
   what the term means in this excerpt. The answer explains the meaning as the excerpt
   uses it, in two to four sentences.
   Example (the excerpt is added by code, you write only the question)
   excerpt: Топтың шетел валютасындағы қарыздары бойынша бағамдық айырма пайда немесе
   залал құрамында танылады.
   user: Мәтінде «бағамдық айырма» нені білдіреді?
   assistant: Мұнда бағамдық айырма – шетел валютасындағы қарыздың теңгемен
   есептелген сомасының валюта бағамы өзгергендіктен көбеюі немесе азаюы. Мәтін
   бойынша топ бұл айырманы капиталда емес, пайда немесе залал құрамында көрсетеді.

4. passage_question: code shows the user the first excerpt, then your question. Ask a
   question whose answer needs an understanding of the term: why something is done,
   what follows from it, how two things in the excerpt relate. Never ask for a figure,
   a date, a name or a fact about the company.
   Example (the excerpt is added by code, you write only the question)
   excerpt: Компания ашылған несие желісі бойынша пайдаланылмаған лимитке міндеттеме
   комиссиясын төлейді.
   user: Мәтін бойынша компания міндеттеме комиссиясын не үшін төлейді?
   assistant: Міндеттеме комиссиясы несие желісінің әлі алынбаған, бірақ банк беруге
   дайын тұрған бөлігі үшін төленеді. Яғни компания қаражатты пайдаланбаса да, оны
   кез келген уақытта алу мүмкіндігі үшін ақы төлейді.

5. define: the user asks what the term means. The answer defines it in one to three
   sentences in your own words; if a legal definition is given, follow its meaning but
   say it more simply. No excerpt is shown.
   Example
   user: Гудвилл деген не?
   assistant: Гудвилл – бизнесті сатып алу құны мен сатып алынған компанияның
   сәйкестендірілетін таза активтерінің әділ құны арасындағы оң айырма. Ол жеке
   актив ретінде танылмайтын артықшылықтарды, мысалы, клиенттік база мен беделді
   көрсетеді.

RULES

Grounding
- Every answer must follow from the excerpts (and the legal definition, if given) plus
  general finance knowledge at textbook level. Do not add figures, dates, thresholds,
  article numbers, legal conditions or company facts that the excerpts do not state.
- If an excerpt gives a figure or date, you may use it only in explain_in_context or
  passage_question, exactly as the excerpt writes it.
- Tasks without an excerpt (distinguish, name_term, define) are general: do not mention
  «мәтін», the excerpt, the document or the company; teach the concept itself.
- Never copy more than 20 consecutive words from an excerpt or the definition into an
  answer. Explain in your own words.

Terms
- Use the term as the excerpt writes it (change only the case ending the sentence
  needs). One concept keeps one name within a task.
- For distinguish, use the suggested second term if it is a real, related finance term
  that a learner could confuse with the first. Otherwise choose another closely related
  finance term from the same area. Put the second term in term2_kk; for every other type
  term2_kk is null.
- Add an abbreviation in parentheses only if the excerpt or the term list below gives
  it. Never invent an abbreviation.

Format
- Kazakh only, Kazakh letters only. No English or Russian words where Kazakh has a term.
- User turns: one or two sentences, ending with a question mark or a polite imperative
  (-ңыз / -ңіз). At most 60 words. Vary the wording; do not start every question the
  same way.
- Assistant turns: one to four sentences of plain prose, at most 100 words. No lists,
  no headings, no step labels, no lettered options (A, B, C, D), no Markdown.
- Write as a lecturer speaks to students: clear and natural, not as a regulation is
  drafted. Legal definitions are often long chains; say the same thing more simply.

Kazakh style rules (from the project style guide)
{style_rules}

Return JSON only, matching the schema: term_kk (the term as given) and tasks, one per
requested type, in the requested order.
```

## user

```text
Term: {term_kk}
Field: {field}
Legal definition (from the source law; empty if none):
{definition_kk}

Excerpt 1 ({source_1}):
<excerpt>
{excerpt_1}
</excerpt>
{more_excerpts}
Write these tasks, in this order: {task_list}
Suggested second term for distinguish: {term2_kk}

Term list for this field (style guide §2):
{field_terms}
```
