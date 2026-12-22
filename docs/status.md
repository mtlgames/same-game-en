# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (not started). Last build: unmodified copy of the ROM (2026-12-22).
- **Done:**
  - Phase 0, setup (2026-12-22): repo wired, MesenCE qa-3, asar 1.91 and Flips 198 in `tools/`; `emu.py --selfcheck`
    passes on the original ROM; the Claude Code guard blocked the canary in session; keyboard input works in the Mesen
    GUI (D = Start took the title to the mode menu).
  - Phase 1, recon (2026-12-23): notes in `docs/re/` (index: `docs/re/README.md`); check `tools/recon_check.py`. In
    short: 50 real strings in one engine (`text.md`), everything else is LZ-packed graphics with 29 survey rows
    (`graphics.md`), pointers sit in one resource table (`map.md`). No earlier English patch turned up in a web search.
- **Next:** phase 2, debug tool: reach every row of the survey table in `docs/re/graphics.md` from a cold boot. Rows
  marked "no" under "Seen in emulator" are the ones to reach first; rows 24-26 (hardware error screens) need the check
  forced. Hints are at the end of `docs/re/map.md`.
- **Still open from recon** (settle while touring in phase 2):
  - which sprite frames place the pause/retry words (row 15) and where block 65D75 is used (row 23);
  - the raw piece sprites of the board themes are stored row by row and were not checked for lettering one by one:
    look at every theme on screen.
- **Emulator runs can queue** for minutes: the slots are shared with the other projects on this machine (10 at once).
  Put many shots or probes into one run, start runs in the background, and never wrap `emu.py` in `timeout`: the wait
  counts, and the run dies before it starts.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
