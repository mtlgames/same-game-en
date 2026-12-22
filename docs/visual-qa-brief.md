# Visual-QA reviewer brief - Same Game (SNES)

You review screens from the English build's QA tour and give each one a verdict. Read-only on everything except your one
verdict file: no edits to the repo, no git, no subagents.

## Inputs
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Each sheet comes as a pair: left the English build, right the original at the same moment.
- `glossary.md`: the binding names and terms.

The game: a tile-clearing puzzle. Same Game (one player), Ura Game (versus), Tsume Game (set puzzles, with an editor).
Ids starting with `sg_` `ura_` `pz_` `ed_` are its screens, `rank_` and `stress_` the rankings and menus (stress = saves
with the widest and the emptiest values), `strings_*` crops of the message panel (one message each), `staff_*` the credits.

## Judge
An `issue` is any of:
- Japanese still visible in the English half;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its button, a label, a heading;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters, Japanese pixels left beside English;
- broken line breaks: a word split mid-line, a message ending mid-sentence;
- an empty box where text belongs;
- a cursor or icon covering a letter; two choices joined on one line or under one cursor; a number that touches or
  covers a word; text left over from the previous screen; a line cut at a screen edge;
- the English says something else than the Japanese beside it (a wrong label, value or number);
- a name or term that differs from `glossary.md`.

A defect that repeats across sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or "nit" is
never a reason for `ok`. Say exactly where it is and what is wrong. Don't report wording you would merely phrase
differently: the text has been reviewed; report text only when it is wrong, cut or unreadable.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink, a character in another pose;
- a different board (pieces are dealt at random), a different password under "Your Password" or different scores;
- anything that looks the same in the original's half;
- the two large kanji of the title logo stay Japanese on purpose (decision D5), with SAME / GAME beside them;
- the background wallpaper is a repeating pattern: its letters run off the screen edges and behind boxes, as in the
  original;
- `ed_*`: the red dot in the lower box is the piece in hand; an empty board is normal;
- `strings_*`: every message is drawn in the same panel, also ten messages the game never shows, among them the three
  "Saved to Data" and three "Loaded Data" lines; numbers in goals are test values (45, 12345);
- `strings_demo` and `demo`: a ticker that scrolls through the picture, so its ends may be off screen;
- rankings: names have 4 letters at most, so the default names spell a sentence downwards over the five rows ("Easy /
  Same / Game / Top / Five"); "Fair" stands for Normal there; the stress saves hold WWWW, blank names and 0 or 1;
- the original's staff roll is in capitals too; names there are turned to given name first.

## Verdicts
One line per id in the chunk: `id<TAB>ok|issue<TAB>what and where`.
