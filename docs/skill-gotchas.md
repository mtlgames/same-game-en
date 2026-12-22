# Gotchas for the skill (reference file it belongs in: fact)

- emulator-qa.md: `emu.py` queues when other projects hold all the machine's emulator slots, and that wait is not part of
  its `--timeout`. A foreground call can hit the agent's own command timeout: start it in the background.
- emulator-qa.md: don't wrap `emu.py` in shell `timeout`: the slot wait counts, so a queued run is killed before it
  starts, and a batch ending in `wait` still exits 0. Count the shots of each run before trusting the sheet.
- emulator-qa.md: `snes_romreads.lua` hooks every ROM read from power-on even with a late `FROM`; save a state just
  before the window and probe a few frames from there.
- emulator-qa.md (Debug tool): the slot queue costs more than the emulation. A tour that saves a state before the first
  mode dispatch and reloads it per scene shows ~8 scenes per process (`tools/debug/tour.py`); keep one cold boot per
  scene for the phase check only.
- emulator-qa.md (Debug tool): a mode byte alone doesn't prove a scene, it is set before the screen is drawn. Also
  require the screen's own input loop (an exec hook on its PC in the last 30 frames), and let steps wait for a PC
  instead of a frame count, so they still work when the English text is longer.
- emulator-qa.md (Debug tool): `scene_states.py` uses the frame count as the run length. A warp that calls `L.stop()`
  when the scene has settled turns it into a cap, so timed screens aren't over by the time of the shot.
- emulator-qa.md (String viewer): strings that end at once are overdrawn by the game's next message, so the shot shows
  the wrong string and the run still counts as shown. Hold the caller (here: the "message running" flag) until the shot
  and fail on a second message start.
- emulator-qa.md (Stress saves): check a save editor's own rules against a save the game wrote before editing it. Here
  score and name were swapped, and only that check caught it: tests on made-up saves passed.
- graphics.md (Survey): sweep every block as 2bpp as well as 4bpp. Three full-kanji error screens (Same Game, block
  67A66) looked like noise in 4bpp sheets and would have been missed.
- graphics.md (Find the source): block pointers can be three 8-bit immediates (`LDA #lo STA / LDA #hi STA / LDA #bank
  STA`), which a scan for 24-bit pointers misses.
- pipeline.md (Recon): with one message routine, compare its calls in a raw byte search with those in the trace, then
  read their arguments: that lists the strings the game never shows, which `textcover.py` would report for ever.
- pipeline.md (Identity build): a window write position of `256-17` (or `4096-18`) points to Okumura's LZSS.C. If its
  tree search gives the right lengths but some other positions, try one tree for the whole window instead of 256 roots:
  that made all 125 blocks of Same Game byte-identical. Score every token, not only the first mismatch: when all
  lengths agree, the packer's state doesn't depend on the positions it chose.
- pipeline.md (Recon): with a byte-exact packer, "packs to the same bytes" is the best test for a real block. It threw
  out 8 of 133 blocks that the pointer and end-offset rules had accepted.
- pipeline.md (Extract): a credits roll's page list ended one page early: the last page ("PRESENTED BY ...") had its
  address as immediates in code. Only the byte coverage of the whole area showed it.
- pipeline.md (Extract): `tbl.py` handles a prefix voicing mark (`03` + か = が) with two-byte keys (`0336=が`) beside a
  `03={dakuten}` control entry for the odd case: roundtrip exact, and the script reads as normal kana.
- setup.md: the template's `.gitignore` has `tools/*/` without `!tools/emu-config/`, so the committed emulator settings
  are ignored until that line is added.
- platform-snes.md (Assemblers): asar 1.91 warns that `warnpc` and `math pri` are deprecated: write `assert pc() <= $xxxxxx` and start the patch with `asar 1.90`.
- pipeline.md (Marker build): dump the text layer from VRAM (tilemap + glyph slots) for every string and compare it with the font tables, ink and shadow: 100 strings checked pixel by pixel, no eyes needed, and the lint and the engine cannot disagree.
- emulator-qa.md (Hooks): when looking for free RAM with a write hook, log each PC once per 16 bytes and skip the boot clear. Logging only the first write shows nothing but the clear.
- graphics.md (Edit and re-import): give every shared tile block a private copy per screen (one more resource record) and
  an allocator that hands out only tiles no map or sprite frame still shows. It refused every overwrite that would have
  spoiled another screen, on 29 rows.
- graphics.md (Edit and re-import): an 8bpp title used all 768 tiles; the room came from exact doubles (4) and one pair
  that differed in two pixels of shade. List equal and nearly equal tiles before cutting a design.
- graphics.md (Survey): a value list in code can have more entries than the screens show: the うらがめ timer has a fourth
  value OFF that the survey of shots had missed. Read the table, not only the screen.
- translation.md (batches.py): names split over several list rows ("Easy / Same / Game") fail a per-row glossary check;
  exempt those entries. `--selftest` stops working once the ADAPTER is fitted, so it was dropped.
- emulator-qa.md (Debug tool): a warp script that stops its run when the scene settles ignores `--route`; save a state
  with `--state-out` there and go on from it with the same build.
- translation.md (Review): a `jp` entered for the wrong value of a code-picked label (はやい/おそい swapped) passes every
  text review, because the English matches the wrong `jp`. Compare each such scene on both ROMs, or test against the ROM.
- translation.md (Story pass): `qa_gate.py verdict` before `init` on the new chapter gives a stale verdict, and the same
  verdict line written again stays stale (`.mtimes` keeps the first-seen time by content). Run `init` first.
- pipeline.md (Checks, romdiff.py): one flat list of allowed ranges can't see a repacker overwriting a block inside its
  own range. Diff step by step (text, graphics, engine, pack) with a list per step, demand that no two lists share a
  byte, and read every block, frame and string back through the built ROM's own pointers. Flip one byte per kind of data
  to prove the test notices.
- emulator-qa.md (Visual QA): with `--jp` a sheet of six full screens comes out as twelve and names can't be read: the
  reviewer said "unreadable" on 6 of 10 issues. Two screens a sheet at `--zoom 2`, or crops, for anything with small text.
- emulator-qa.md (Visual QA): name the standing non-bugs narrowly. "The wallpaper is a repeating pattern" was in the
  brief, yet the reviewer still compared it with the original and found a pattern row blanked by our own redraw.
- graphics.md (Edit and re-import): a stamp that clears the pattern in every tile it touches should sit on tile edges: 1 px
  over the edge blanked an 8 px row beside every letter, and cost more tiles.
- pipeline.md (Width gate): a fixed "press a button" mark needs a few px of air in the lint, not just "text ends before it".
- pipeline.md (Extract): re-centring a credits line by `x + (old - new) // 2` always rounds left: one more letter moves the
  line a whole 8 px cell. Centre a line of another length on the screen, not relative to the old one.
- graphics.md (Edit and re-import): a value that code swaps in (timer Fast / Normal / Slow / Off) keeps a fixed field; centre
  every word in the field, since the original's equally long words hide that it was centred.
- emulator-qa.md (Debug tool): never rebuild while a warp check is running on `build/`: emulators started later load the
  new ROM, so one run mixes two builds.
- emulator-qa.md (Agent playtest): `play.py` has no second pad. A Lua script with `emu.setInput(buttons, 1)` plays one, but
  only with `"Port2": {"Type": "SnesController"}` in Mesen's settings.json (`emu.py` sets up port 1 only), and it must keep
  its hands off outside the board (exec hook on the board's loop), or it moves the menu cursor too.
- pipeline.md (Release): the template's `.gitignore` line `release/` matches at any depth, so a zip README kept in
  `docs/release/` is silently never committed.
- pipeline.md (Release): `jp_left.py --tbl` over an engine whose English codes reuse the kana byte values reports the English
  as Japanese; with `--orig` (unchanged bytes only) the scan is exact.
- emulator-qa.md (Agent playtest): a press that starts with a dash (`-*70`, no button held) is read as an option by `play.py`:
  options first, then `--`, then SESSION and the presses.
- graphics.md (Edit and re-import): redrawn wallpaper letters can fill a gap in a heading drawn over them ("1 WIN A MATCH"
  from the A of URA GAME). Look at every heading over the new wallpaper, also ones the original already had in English.
- emulator-qa.md (Debug tool): a warp straight into a screen can miss sprites that an earlier screen loads (here the title
  or mode menu), and then a heading is simply absent on both ROMs, so a side-by-side review passes it. Compare such a warp
  once with the same screen reached by playing.
