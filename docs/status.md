# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release (done: v1.0 published 2026-12-24, D16). Released build: sha1 93d87f51, smoke passes, every
  screen toured and reviewed on it; the owner's human QA session filed no reports.
- **Done:**
  - Phase 0, setup (2026-12-22): repo wired, MesenCE qa-3, asar 1.91 and Flips 198 in `tools/`; `emu.py --selfcheck`
    passes on the original ROM; the Claude Code guard blocked the canary in session; keyboard input works in the Mesen
    GUI (D = Start took the title to the mode menu).
  - Phase 1, recon (2026-12-23): notes in `docs/re/` (index: `docs/re/README.md`); check `tools/recon_check.py`. In
    short: 50 real strings in one engine (`text.md`), everything else is LZ-packed graphics with 29 survey rows
    (`graphics.md`), pointers sit in one resource table (`map.md`). No earlier English patch turned up in a web search.
  - Phase 2, debug tool (2026-12-23): 64 scenes from a cold boot, string viewer, save editor; commands in AGENTS.md and
    `docs/re/modes.md`; check `tools/debug/check.py`. Every survey row names its scenes. Settled on the way:
    - the pause window (L or R) uses block 52056 (row 15); 65D75 is the password shown from the puzzle pause (row 23);
    - none of the ROM's six piece themes carries Japanese lettering;
    - 10 of the 50 strings are never shown by the game (`text.md`); マニアック needs a memory pack.
  - Phase 3, identity build (2026-12-23): `tools/rebuild.py` unpacks 125 LZ blocks and 50 strings and packs them back
    with all pointers to the original ROM; that command is the check, `build.py` uses it. The packer copies the
    developers' choices byte for byte (`map.md`), so unedited blocks never change. `tools/debug/moved.py`: all 64 scenes
    look identical with every block and string moved to free space. Not covered, still raw bytes: sprite frame tables,
    palettes, the message font.
  - Phase 4, extract (2026-12-23): `script/messages.json` (50), `staff.json` (68 lines, 29 pages), `ranking.json` (40
    names); tables `tbl/jp.tbl`, `tbl/cells.tbl`; check `tools/gametext.py` (roundtrip, coverage, no other text in the
    ROM); tests `tests/test_text.py`. `build.py` writes `en` where it is filled in, else the Japanese. The name-entry
    keyboard and its voicing tables are found (`text.md`).
  - Phase 5, engine and marker build (2026-12-23): messages use a proportional font of our own (D10; `text.md`, English
    engine). `tools/marker_check.py` is the check: marker and torture builds match the font tables pixel by pixel in VRAM,
    and all six text groups have a measured box (`docs/boxes.tsv`). Until a message has `en`, the build shows its marker.
  - Phase 6, translate (2026-12-23): all 238 entries of `script/` (50 messages, 68 staff lines, 40 ranking names, 80 pieces
    of graphics text) in English, all 29 survey rows redrawn; check `tools/translate_check.py` (lint, graphics tests, story
    pass, text review for exactly this text: any script edit needs a new round, `docs/review.md`). Only the two title kanji
    stay (D5, D13). Seen in the emulator: all 64 scenes, all 50 strings, typing a name, the staff roll. The outside
    review found the Ura Game timer labels swapped (Fast/Slow); fixed, tested against the ROM's timer lengths, compared
    with the original on screen, text and story reviewed again (round 5).
  - Phase 7, insert, fit, check (2026-12-23): check `tools/insert_check.py` (8 s, no emulator; when a gitignored
    box shot is missing it runs `marker_check.py`, about a minute). `tests/test_insert.py`
    holds each build step to its ranges in `docs/re/writes.tsv` and reads every block, frame, string, name and staff
    line back through the finished ROM's own pointers; eight kinds of deliberate damage were all caught. Polish list
    empty; five lines improved, text and story reviewed again (rounds 6 and 7, approved).
  - Phase 8, QA (2026-12-23): `tools/qa.py` tours 90 scenes, 50 messages, 29 staff pages, three stress saves and a typed
    name after a restart, on both ROMs; the review agent passed all 131 sheets beside their Japanese twins (`review.md`,
    Screens). Its check: smoke, verdicts, text coverage, sheet list, 32 centred texts measured (`docs/centred.tsv`).
    Found and fixed: button mark touching "Tsume Game!" (0.23 reordered, text reviews round 8), pattern cut beside the
    wallpaper letters, timer values and "EXECUTIVE PRODUCER" off centre. Phase 2's check passes with the new scenes.
  - Phase 9, release (2026-12-23): `tools/release.py --version 1.0 --force` is the check (about a minute): all gates,
    patch, re-apply to a clean original, audit, zip in `release/` (gitignored). The release candidate had a review of all
    sheets in two passes and five playtests (`bugs.md`, `playtester-brief.md`): whole games and matches in every mode, a
    second controller, right and wrong passwords, editor puzzles and progress after a restart. One bug, fixed: "1 WIN A
    MATCH". Its scene `ura_match_end` is new in the tour. README, the zip's README (`docs/zip/`) and page images are done.
- **Next:** player bug reports (GitHub issues). `tools/clean.py --yes` ran after the release: before new work, redo
  Setup in AGENTS.md (emulator, asar, flips) and `build.py`. After any script edit run
  `tools/review.py text` and `story` again, after any build change `qa.py tour`, `manifest` and `vqa.py`, then release.py.
- **Not tested:** real hardware, memory packs with extra pieces and puzzles (none available); both are in the READMEs. Only
  toured, not played: PERFECT! after a real cleared board, puzzles after 4 (except 10).
- `work/qa` (tours, verdicts) is gitignored: on a new clone the phase-8 and 9 checks need both tours and the reviews again.
- **Emulator runs can queue** for minutes: the slots are shared with the other projects on this machine (10 at once).
  Put many shots or probes into one run (`tour.py` does), start runs in the background, and never wrap `emu.py` in
  `timeout`: the wait counts, and the run dies before it starts.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
