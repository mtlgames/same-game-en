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
| [graphics.md](graphics.md) | survey of every tile-drawn Japanese element with the scenes that show it, and the blocks checked and cleared | verified by rendering and in the emulator |
| [map.md](map.md) | ROM map, free-space candidates, LZ format, resource records, sprite frames | verified; free space is candidates only |
| [modes.md](modes.md) | task system, mode table, how each screen is reached, debug tool commands | verified by the warps; one guess marked |
| [save.md](save.md) | battery save layout and the boot checks that wipe it, save editor | verified; edited saves boot in the check |

Tools: `tools/gametext.py` (all text: `script/` <-> ROM), `tools/dump_text.py` (prints the strings), `tools/blocks.py` (LZ inventory), `tools/assets.py` (record -> VRAM, renders
tilemaps), `tools/frames.py` (sprite phrases), `tools/lz.py` (codec), `tools/rebuild.py` (unpack, repack, move blocks),
`tools/trace_dis.py` (disassembly of all reachable code), `tools/recon_check.py` (checks these notes), `tools/debug/` (warps, strings, saves: `modes.md`).
