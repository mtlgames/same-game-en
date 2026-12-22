# Playtester brief - Same Game

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test), a session dir of your own, and a goal. Optional: `--sav` or `--state` to start near the scene.
- Turn budget (default 80 calls). Stop at the goal or the budget, whichever comes first.
- `glossary.md` for names, `docs/bugs.md` for known bugs: don't report an open one again; do report a ticked one that is back.
- A file over about 4 KB comes back shortened: read it in parts (offset and limit).

## The loop
Run from the repo root. `$S` is what `python tools/skill.py` prints.
```
python -X utf8 $S/scripts/play.py SESSION --rom ROM --wait 500       # once: cold boot, step 0000 = title
python -X utf8 $S/scripts/play.py SESSION a                          # press A, wait 60 frames
python -X utf8 $S/scripts/play.py SESSION right right a --gap 12     # several presses
python -X utf8 $S/scripts/play.py SESSION start --wait 600 --every 60   # long animation: a sheet with a frame every 60
python -X utf8 $S/scripts/play.py SESSION --back 2                   # undo 2 steps
```
Each call prints one or more PNG paths. Read the PNG, then decide the next press. Never read a PNG in the same batch of
tool calls as the command that makes it.
- The emulator slots are shared with other projects: a call can queue for a minute or more. Give each call a long
  timeout (600000 ms) and wait for it. Never start a second call on your session while one runs.
- On a new screen, press once and look; batch presses only on a screen you understand.
- `--back` then a replay overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try B, Start, L, then `--back` and take another path. Note
  it if a real player would get stuck too.
- To switch the console off and on: `--route` does not do that; the newest battery save is under `SESSION/_run/` (`*.srm`).
  Copy it out of that folder and start a new session dir with `--rom ROM --sav FILE`.

## Watch for (each shot)
- Japanese left on screen (the two big kanji of the title logo stay on purpose); garbage or missing glyphs; text clipped
  by or spilling out of its box; a line cut mid-word, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from the glossary, a menu label that doesn't say what the option
  does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Same Game notes
- Start or A confirms, B goes back in most menus; L or R opens the pause window on a board.
- Pieces: A on a group of two or more linked pieces of one colour clears it (the first press may only mark the group, a
  second one clears it). Pieces fall down, empty columns close up.
- Mode menu: Same Game (score), Ura Game (versus, against the computer or a second player), Tsume Game (puzzles, with an
  editor), Rankings, Options.
- The board is dealt at random. You don't have to play well; reach the end of a game and read every message on the way.
- Passwords belong to a puzzle: the pause window in Tsume Game shows the current one.
- Known and the same in the original: ranking names have 4 letters; the default ones spell a sentence downwards.

## Report
### Route
What you reached, steps used, last step number.
### Issues
Most severe first, one checklist line each:
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading). Write "none" when there are none.
### Notes
Controls and screens learned, for the next playtester.
