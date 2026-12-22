# Gotchas for the skill (reference file it belongs in: fact)

- emulator-qa.md: `emu.py` queues when other projects hold all the machine's emulator slots, and that wait is not part of
  its `--timeout`. A foreground call can hit the agent's own command timeout: start it in the background.
- setup.md: the template's `.gitignore` has `tools/*/` without `!tools/emu-config/`, so the committed emulator settings
  are ignored until that line is added.
