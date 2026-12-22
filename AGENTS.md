# Same Game (SNES) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Setup:    `git config core.hooksPath tools/hooks` (once per clone; the pre-commit hook runs the check). Emulator and tools: `python -X utf8 "$(python tools/skill.py)/scripts/fetch_emu.py" mesen --version qa-3` (also `asar --version v1.91`, `flips --version v198`), then copy `tools/emu-config/mesen-settings.json` to `tools/mesen/settings.json`
- Build:    `python -X utf8 build.py`        -> build/samegame_en.sfc (checks the dump against `rom.sha1` first)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/samegame_en.sfc --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Doctor:   `python -X utf8 tools/doctor_check.py` (phase-0 check: repo wiring, guard, build + smoke)
- Scenes:   `python -X utf8 tools/debug/tour.py [scene ...]` (any screen from a cold boot, shots + sheets in `work/qa/tour/`; `--list` names them), `tools/debug/strings.py --ids 0:3,7-9` (any message in the game's own box), `tools/debug/save.py` (save editor). Details: `docs/re/modes.md`
- States:   `python -X utf8 tools/debug/check.py` (phase-2 check: a cold boot, state and proof shot per scene in `work/states/`, all strings, edited saves; slow, run it in the background; `--resume` after a killed run)
- Identity: `python -X utf8 tools/rebuild.py` (phase-3 check: unpack + repack = the original ROM); after a change to it, `python -X utf8 tools/debug/moved.py` (all blocks moved, 64 scenes compared with the original; run it in the background)
- Marker:   `python -X utf8 tools/marker_check.py` (phase-5 check: marker and torture builds, text layer compared pixel by pixel, box gate; about a minute); `build.py --marker` = every message as `[id] The quick brown fox...`
- Text:     `python -X utf8 tools/gametext.py` (phase-4 check: script/ against the ROM, roundtrip + coverage); `... dump` rewrites `jp`, keeps `en`
- Script:   `python -X utf8 tools/batches.py lint | fit "text" --id ID | fix FILE.tsv` (all of `script/`, graphics text too); `python -X utf8 tools/translate_check.py` (phase-6 check; after any text edit run `tools/review.py text` and `story`, see `docs/review.md`)
- Insert:   `python -X utf8 tools/insert_check.py` (phase-7 check, no emulator unless a box shot is missing: all tests, reviews current, boxes, polish list); a new place the build writes to needs a line in `docs/re/writes.tsv`
- QA:       `python -X utf8 tools/qa.py tour` (every screen, in the background; `--rom "rom/Same Game (Japan).sfc" --name jp` for the original), `... manifest`, reviews (`docs/review.md`), `... check` (phase-8 check)
- Graphics: `tools/gfx.py` (what is drawn), `tools/art.py` (import), `tools/letters.py` (sheets in `font/`), `tools/ppu.py` (layers of a `tour.py --dump`)
- Release:  `python -X utf8 tools/release.py --version X.Y [--force]` (phase-9 check: every gate, then patch, re-apply, zip in `release/`; the zip's README is `docs/zip/README.txt`; never publish without the user)
- Playtest: `docs/playtester-brief.md`, reports in `docs/bugs.md`; `--script tools/debug/pad2.lua` = a second player on the Ura Game board
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original ROM: `rom/Same Game (Japan).sfc` (HiROM + FastROM, 1 MiB, 8 KiB battery SRAM, no copier header; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Emulator: this repo's own copy in `tools/mesen/` (MesenCE QA fork, release `qa-3`, https://github.com/mtlgames/MesenCE/releases/download/qa-3/Mesen_qa-3_Windows.zip; gitignored; settings in `tools/emu-config/`). Also `tools/asar/`, `tools/flips/`; versions in each `SOURCE.txt`. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/*.json` (`jp` from the ROM, `en` ours; format in `tools/gametext.py`). Tables: `tbl/`. Boxes and widths: `docs/boxes.tsv`, `tools/layout.py`. Message font and engine patch: `font/`, `asm/vwf.asm`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Independent emulator runs and test groups go in parallel (separate `--out` folders); keep a check script to about a minute. Emulator slots are shared with other projects on this machine: a run may queue, don't raise `EMU_SLOTS`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
