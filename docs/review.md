# Text reviews

Reviewer: the review agent of D8, through `tools/review.py`, on all 238 entries (messages, graphics text, ranking names,
staff roll). `tools/translate_check.py` wants a line `reviewed: <hash> approved` for the current text; it prints the hash
when the text has changed since. Add the line only after a new review without Critical or Important issues.

| Round (2026-12-23) | Text review | Story pass | Done with it |
|---|---|---|---|
| 1 | 4 Important: "Clear Goal" misleads (1.00), two flat demo lines (2.01, 2.03), すぺしゃるだよー mistranslated | the same 3 | all fixed, and most Minors |
| 2 | 1 Important: 2.01 stiff | ok | fixed, and the Minors that helped; the rest are rulings in `glossary.md` |
| 3 | approved | ok | Minors fixed or waived (`polish.md`) |
| 4 | approved | ok | last Minors ruled in `polish.md`, one open |

reviewed: 2be71fa751a9430e94cfd9811a8b9c1d8720548e approved
