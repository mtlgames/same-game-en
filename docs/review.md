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
| 8 | approved | ok | phase 8: 0.23 reordered ("Welcome to / Tsume Game!"), its last line touched the button mark; the Minor (2.01) is the waived one |

The reviewers see only `jp` and `en`: a `jp` entered for the wrong value looks right to them. Labels picked by a value in
code need the same scene compared on both ROMs, or a test against the ROM (`test_timer_labels_follow_the_timer_lengths`).

## Screens (phase 8)

`tools/qa.py tour` shoots every screen of the build, `--name jp` the same screens of the original, `manifest` writes the
review chunks. The same review agent then sees each sheet beside its Japanese twin, with `docs/visual-qa-brief.md`:

    python -X utf8 "$(python tools/skill.py)/scripts/vqa.py" claude:claude-opus-5-6:high work/qa/chunks/chunk_*.txt \
        --verdicts work/qa/verdicts --brief docs/visual-qa-brief.md --glossary glossary.md --jp work/qa/tour_jp --jobs 4

`tools/qa.py check` is green when every sheet has a current `ok` or `fixed`. After a change to the build: tour, manifest
and vqa again; sheets whose pixels didn't change keep their verdict. Centred text is measured (`docs/centred.tsv`).

| Round (2026-12-23) | Sheets | Issues | Done with it |
|---|---|---|---|
| 1 | 121 | 10: the button mark touches "Tsume Game!" (2 sheets), pattern cut beside the wallpaper letters (2), 6 sheets too small to read | text reordered and the lint asks for 4 px of air; letters placed on tile edges; staff roll and demo line at double and triple size |
| 2 | 83 new or changed | 4: timer values not centred under the number (3), "EXECUTIVE PRODUCER" 8 px off centre | both centred by the build, measured by tests |
| 3, release candidate, `--passes 2` | 131, all again | none | - |
| 4, `--passes 2` | 13: the 12 on the Ura Game wallpaper, and `ura_match_end` (new) | none | after the fix for "1 WIN A MATCH", found by a playtester (`bugs.md`); the warps to the seesaw never drew that heading |

reviewed: da5a442788c15f3e16759d47bdd93eba6612d12a approved
