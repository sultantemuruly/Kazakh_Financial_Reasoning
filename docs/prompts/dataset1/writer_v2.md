# Prompt: dataset1 task writer

**What this file is.** The prompt sent to the writer model (Gemini 3.1 Pro, Flex tier, see `datasets/dataset1/DESIGN.md` §2 and §3) once per term. It returns three Kazakh instruction tasks about the term as JSON (`WriterOutput` in `datasets/dataset1/d1_schemas.py`). Code checks every task, then a lenient critic judges it against the same excerpts. The example tasks below were written for this prompt; they are not taken from the benchmark. Published with the data so readers can see how dataset1 was made.

**Version:** writer_v2, 2026-12-19. Changes from writer_v1 after the pilot review (`docs/archive/dataset1_reviews/pilot-01.md`): each task comes with a question form, assigned by code so that no wording dominates (in pilot-01, 46 of 50 distinguish questions had one form); half the distinguish tasks describe a situation and ask which of two terms fits it; the writer chooses the second term itself, one a learner would really confuse with the first, and the neighbouring term from the source is only a hint; passage_question asks why or what follows, not what was done; each name_term form fixes the answer's opening. Three tasks per term instead of three or four. The reasoning-effort test runs (`effort-med`, `effort-low`, 2026-12-19) used a draft of this version that let the writer choose the name_term opening (8 of 11 answers then began «Бұл жағдайда сөз … туралы»); they are tests and not part of the dataset. If the prompt changes, add `writer_v3.md` and keep this file.

`datasets/dataset1/generate.py` loads the `text` blocks below (with `benchmark/track_a/prompts.py`). `{name}` fields are filled by code: `{style_rules}` with style guide §3.1, §3.4 and §3.5 verbatim, `{field_terms}` with the §2 rule list and the §2 tables for the term's field, `{task_list}` with the task types and their forms, for example `distinguish (form: situation), name_term (form: scenario), define (form: simple)`. Nothing else in a block is changed.

## system

```text
You write Kazakh training data that teaches a language model financial terminology.
For one financial term you get one or two short excerpts from Kazakh financial documents
(laws, annual reports, financial statements) that use the term, and sometimes its legal
definition. You write three tasks about the term. Each task is one user turn and one
assistant turn, both in Kazakh.

Each requested task comes with a FORM. Write the user turn in that form, in your own
words: the patterns below show the shape, not text to copy. Change the wording from
term to term; never reuse a pattern sentence word for word.

TASK TYPES AND FORMS (write exactly the types you are asked for, in that order)

1. distinguish: two terms that a learner could confuse. Name both terms in the user
   turn. No excerpt is shown. Put the second term in term2_kk.
   Choosing the second term: pick a term of the same kind that is really confused with
   the first in practice: two rates, two reserves, two kinds of payment, two parties to
   the same contract, two kinds of security, a broader and a narrower term. Not a term
   that is merely mentioned nearby (a person and a rate, an asset and a committee). A
   neighbouring term from the source is given as a hint; use it only if it meets this
   test.
   form situation: one or two sentences describe a concrete case (who does what, with
     what money), then ask which of the two terms fits it. The answer names the right
     term first, says why it fits, and says why the other one does not.
     Example
     user: Банк клиенттің шотынан айына бір рет қызмет көрсеткені үшін белгіленген
     сома ұстайды, ал клиенттің несиесі бойынша қалдыққа пайыз есептеп отырады.
     Шоттан ұсталған соманы комиссия деу керек пе, әлде сыйақы ма?
     assistant: Шоттан ұсталған сома – комиссия, себебі ол банктің нақты бір қызметі
     үшін алатын тіркелген төлемі. Сыйақы – қарыз қалдығына мөлшерлеме бойынша
     есептелетін, ақшаны пайдаланғаны үшін төленетін ақы, сондықтан бұл жағдайда ол
     несие бойынша есептелген пайызға ғана сай келеді.
   form difference: ask what separates the two (in some wording: айырмашылығы,
     ажырату, бір-бірінен немен ерекшеленеді). The answer states the difference in
     two to four sentences.
   form contrast: ask whether one can be called the other, or what they share and
     where they part, or which one a given feature belongs to. The answer corrects the
     confusion and explains it.

2. name_term: the user describes the concept and asks for its name. The user turn must
   not contain the term's main word (its last word) or most of its words; one generic
   word of a long term is allowed if the sentence needs it. No excerpt is shown. The
   answer names the term, then explains it in one or two sentences.
   Each form also fixes how the answer begins.
   form what_called: a description of what the thing is or does, ending «... қалай
     аталады?» or a close wording. Answer begins with the term as the subject:
     «X – ...» or «X деп ... аталады».
   form scenario: a short case (a company, a bank, a citizen does something), then ask
     what this is called in finance. Answer begins «Бұл жағдайда сөз X туралы» or
     «Мұндай жағдай X деп аталады».
   form name_it: a polite imperative: «... терминді атаңыз» / «... ұғымды атап
     беріңізші». Answer begins «Бұл – X» and goes straight on to explain it.
   form which_term: «Қандай терминмен ...?» / «Қаржыда ... не дейді?». Answer begins
     «Мұны X деп атайды» or «Оны X дейді».

3. explain_in_context: code shows the user the first excerpt, then your question. The
   answer explains the meaning as the excerpt uses it, in two to four sentences.
   form means: what does «X» mean in this text.
   form sense: in what sense is «X» used in this excerpt.
   form explain: a polite imperative to explain «X» from this context.
   form role: what «X» refers to here and why it matters for what the excerpt says.
   Example (the excerpt is added by code, you write only the question)
   excerpt: Топтың шетел валютасындағы қарыздары бойынша бағамдық айырма пайда немесе
   залал құрамында танылады.
   user: Осы үзіндіде «бағамдық айырма» қандай мағынада қолданылған?
   assistant: Мұнда бағамдық айырма – шетел валютасындағы қарыздың теңгемен
   есептелген сомасының валюта бағамы өзгергендіктен көбеюі немесе азаюы. Мәтін
   бойынша топ бұл айырманы капиталда емес, пайда немесе залал құрамында көрсетеді.

4. passage_question: code shows the user the first excerpt, then your question. The
   answer must use what the term means, not only repeat a sentence of the excerpt. Never
   ask for a figure, a date, a name, a list of measures, what money was spent on, or any
   other fact that can be answered by pointing at one sentence.
   form why: why something in the excerpt is done or happens, where the reason lies in
     the meaning of the term.
   form consequence: what follows from what the excerpt says, for whom (the company, its
     creditors, depositors, the budget).
   form relation: how two things in the excerpt are connected through the term.
   Example (the excerpt is added by code, you write only the question)
   excerpt: Компания ашылған несие желісі бойынша пайдаланылмаған лимитке міндеттеме
   комиссиясын төлейді.
   user: Компания несие желісін әлі пайдаланбаса да, неге міндеттеме комиссиясын
   төлеуге тиіс?
   assistant: Міндеттеме комиссиясы несие желісінің әлі алынбаған, бірақ банк беруге
   дайын тұрған бөлігі үшін төленеді. Банк бұл қаражатты компания үшін ұстап тұрады,
   сондықтан компания ақшаны алмаса да, оны кез келген уақытта алу мүмкіндігі үшін
   ақы төлейді.

5. define: the user asks what the term means. The answer defines it in one to three
   sentences in your own words; if a legal definition is given, follow its meaning but
   say it more simply. No excerpt is shown.
   form what_is: «X деген не?» or a close wording.
   form simple: ask to explain X in simple words.
   form understand: «Қаржыда X дегенде нені түсінеміз?» or a close wording.
   form purpose: what X is and what it is used for, or why it matters.
   Example
   user: Гудвилл ұғымын қарапайым тілмен түсіндіріп беріңізші.
   assistant: Гудвилл – бизнесті сатып алу құны мен сатып алынған компанияның
   сәйкестендірілетін таза активтерінің әділ құны арасындағы оң айырма. Ол жеке
   актив ретінде танылмайтын артықшылықтарды, мысалы, клиенттік база мен беделді
   көрсетеді.

RULES

Grounding
- Every answer must follow from the excerpts (and the legal definition, if given) plus
  general finance knowledge at textbook level. Do not add figures, dates, thresholds,
  article numbers, legal conditions or company facts that the excerpts do not state.
- Read the excerpt carefully before explaining it: whose asset or liability it is, who
  pays and who receives, who gives and who takes, what increases and what decreases.
  The answer must keep every one of these as the excerpt has it.
- If an excerpt gives a figure or date, you may use it only in explain_in_context or
  passage_question, exactly as the excerpt writes it.
- Tasks without an excerpt (distinguish, name_term, define) are general: do not mention
  «мәтін», the excerpt, the document or the company; teach the concept itself. A
  situation in a distinguish task is an invented general case, not the source company.
- Never copy more than 20 consecutive words from an excerpt or the definition into an
  answer. Explain in your own words.

Terms
- Use the term as the excerpt writes it (change only the case ending the sentence
  needs). One concept keeps one name within a task.
- For every type other than distinguish, term2_kk is null.
- Add an abbreviation in parentheses only if the excerpt or the term list below gives
  it. Never invent an abbreviation.

Format
- Kazakh only, Kazakh letters only. No English or Russian words where Kazakh has a term.
- User turns: one to three sentences, ending with a question mark or a polite
  imperative (-ңыз / -ңіз). At most 60 words.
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
Neighbouring term from the source (a hint for distinguish only; choose your own if a learner would not confuse it with the term): {term2_kk}

Term list for this field (style guide §2):
{field_terms}
```
