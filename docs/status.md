# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract (not started). Last build: unpacked and repacked, identical to the original ROM (2026-12-23).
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
    palettes, staff roll pages, default ranking names, the message font.
- **Next:** phase 4, extract: strings to a text format in `script/` with a table in `tbl/` (`tools/dump_text.py` has the
  character table and decodes all 50; `rebuild.pack_text` writes them), plus the staff roll and the default ranking
  names (`text.md`, "Other text that is not graphics"). Roundtrip and coverage tests.
- **Emulator runs can queue** for minutes: the slots are shared with the other projects on this machine (10 at once).
  Put many shots or probes into one run (`tour.py` does), start runs in the background, and never wrap `emu.py` in
  `timeout`: the wait counts, and the run dies before it starts.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
