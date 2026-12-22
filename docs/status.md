# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build (not started). Last build: text from `script/` (still all Japanese) and
  repacked graphics, identical to the original ROM (2026-12-23).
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
- **Next:** phase 5, engine spike and marker build:
  - message font: draw lowercase and Latin punctuation, then make `tbl/en.tbl` (`gametext.encode_message` loads it as
    soon as an entry has `en`; `tbl/cells_en.tbl` likewise for ranking names); decide fixed 8 px or narrower, and mind
    the 64-glyph ring (`text.md`, Drawing);
  - name entry: decide the English alphabet (cells, keyboard table, map 4CFB6) before the default names;
  - marker build over all 50 strings, then measure each `box` group in `messages.json` (goal, puzzle, editor, demo;
    `never_shown` needs none) and set the phase's `boxes.py` check. The `box` names are by caller, not measured yet.
- **Emulator runs can queue** for minutes: the slots are shared with the other projects on this machine (10 at once).
  Put many shots or probes into one run (`tour.py` does), start runs in the background, and never wrap `emu.py` in
  `timeout`: the wait counts, and the run dies before it starts.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
