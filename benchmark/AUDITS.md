# Audits and external reviews

Before the benchmark was frozen on 2026-12-14, every Track B item and all but two Track A items were
checked by at least one reviewer other than the pipeline or agent that wrote them. The two exceptions
are listed below. The full reports are archived in
[docs/archive/audits/](../docs/archive/audits/). Item-level changes are logged in
[track_a/final/CURATION.md](track_a/final/CURATION.md) and [track_b/SELECTION.md](track_b/SELECTION.md).
Item numbers in the reports refer to the version each report reviewed, not the frozen numbering.

| Report | Reviewer | Input | Findings | What changed |
|---|---|---|---|---|
| [track_a_audit.md](../docs/archive/audits/track_a_audit.md) | Claude Opus 5.5, independent of the curator | Track A, 150 items at `ce5f683` | 0 critical, 16 major (mostly transparent calque terms whose word parts give the key away), 66 minor | audit-01: 10 items fixed, 6 dropped, term pairs made consistent, answer letters re-shuffled (seed 20261214) |
| [gpt_review.md](../docs/archive/audits/gpt_review.md) | GPT-6 | Track A, 144 items | Terminology (кіріс / табыс / пайда, debt service, solidarity pension), possible second answers, Kazakhstan-specific meaning | external-review-01: vetted fixes to 21 items, `requires_local_knowledge` flag added |
| [blind_pack_er01.md](../docs/archive/audits/blind_pack_er01.md) | — | The 27 items changed in external-review-01 and topup-02, stems and options only | Pack used for the blind review below | — |
| [blind_review_er01.md](../docs/archive/audits/blind_review_er01.md) | Claude Opus 5.5, blind (keys hidden) | The 27-item blind pack | Every key matched; some items still answerable without finance knowledge | final-fix-01: 150 → 145 items, then frozen at `f31ac5c` |
| [gpt_blind_review_er01.md](../docs/archive/audits/gpt_blind_review_er01.md) | GPT-6, blind (keys hidden) | The 27-item blind pack | Every inferred key matched (#95: none fully correct, C closest); 1 critical, 16 major (answer leakage, arithmetic shortcuts, Kazakhstan-specific items), 5 minor, 5 clean | final-fix-01, together with the Opus blind review |
| [track_b_audit.md](../docs/archive/audits/track_b_audit.md) | Claude Opus 5.5, independent | Track B, 322 candidates | 0 critical, 8 major (one real-data leak, unrealistic numbers or tax status in 3 templates, one ambiguous wording) | Selection dropped the 8 major items and one sibling, then kept 250 by cap and difficulty |

Track B answers are also recomputed from the stem text alone by [track_b/verify.py](track_b/verify.py),
which shares no code with `solvers.py`: 322/322 candidates and 250/250 selected items match.

**Not independently reviewed at freeze.** Two Track A items were written by hand in final-fix-01,
after the last blind review, and no critic or reviewer has seen them:

- #144 `A.otbasy_ar_2025.kk.p00042.c1` (annual effective interest rate, ЖТСМ)
- #145 `A.kase_results_q2_2026.kk.p00007.c1` (duration)

They are first on the native reviewer's priority list in `CURATION.md`. That review is the only
change the frozen items allow.

**Human review (2026-12-14).** After the freeze, two human reviewers read every item in both
tracks by hand, including #144 and #145 and the priority list at the top of `CURATION.md`. They
found the items good and changed none, so the frozen files are final.
