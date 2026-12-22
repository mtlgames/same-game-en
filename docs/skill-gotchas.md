# Gotchas for the skill (reference file it belongs in: fact)

- emulator-qa.md: `emu.py` queues when other projects hold all the machine's emulator slots, and that wait is not part of
  its `--timeout`. A foreground call can hit the agent's own command timeout: start it in the background.
- emulator-qa.md: don't wrap `emu.py` in shell `timeout`: the slot wait counts, so a queued run is killed before it
  starts, and a batch ending in `wait` still exits 0. Count the shots of each run before trusting the sheet.
- emulator-qa.md: `snes_romreads.lua` hooks every ROM read from power-on even with a late `FROM`; save a state just
  before the window and probe a few frames from there.
- graphics.md (Survey): sweep every block as 2bpp as well as 4bpp. Three full-kanji error screens (Same Game, block
  67A66) looked like noise in 4bpp sheets and would have been missed.
- graphics.md (Find the source): block pointers can be three 8-bit immediates (`LDA #lo STA / LDA #hi STA / LDA #bank
  STA`), which a scan for 24-bit pointers misses.
- setup.md: the template's `.gitignore` has `tools/*/` without `!tools/emu-config/`, so the committed emulator settings
  are ignored until that line is added.
