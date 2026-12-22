# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [text.md](text.md) | message engine: encoding, pointers, control codes, font; staff roll, default ranking names, signatures | verified, two guesses marked |
| [graphics.md](graphics.md) | survey of every tile-drawn Japanese element, and the blocks checked and cleared | verified by rendering; many screens not seen live yet |
| [map.md](map.md) | ROM map, free-space candidates, LZ format, resource records, sprite frames | verified; free space is candidates only |

Tools: `tools/dump_text.py` (strings), `tools/blocks.py` (LZ inventory), `tools/assets.py` (record -> VRAM, renders
tilemaps), `tools/frames.py` (sprite phrases), `tools/lz.py` (codec), `tools/recon_check.py` (checks these notes).
