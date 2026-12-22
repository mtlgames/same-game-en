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
- setup.md: the template's `.gitignore` has `tools/*/` without `!tools/emu-config/`, so the committed emulator settings
  are ignored until that line is added.
