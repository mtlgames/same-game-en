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
| 5 | approved | ok | after the swapped timer labels (`ura.time.0`/`.2`) were put right; Minors repeat notes ruled in `polish.md` or its open one |
| 6 | approved | ok | after "The Top Five" (`points_maniac.3`, `left_maniac.3`); four Minors taken, one more settled in `glossary.md` |
| 7 | approved, no notes | ok | the final text of phase 7; its one Minor (2.01) repeats a waived note |

The reviewers see only `jp` and `en`: a `jp` entered for the wrong value looks right to them. Labels picked by a value in
code need the same scene compared on both ROMs, or a test against the ROM (`test_timer_labels_follow_the_timer_lengths`).

reviewed: 9341a8641b743bca7bfbef63cd4c0b5a7c579d3d approved
