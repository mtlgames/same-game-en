# ROM map, compression, resources

HiROM + FastROM, 1 MiB, 8 KiB SRAM at `$30:6000`. Vectors: reset `$8000`, NMI `$80A8`, IRQ `$8124`. File offset =
address & 0x3FFFFF.

## Map

| File range | Contents | State |
|---|---|---|
| 00040-00AAD | LZ blocks: 8x8 ASCII debug font, ⊗ mark | verified (rendered) |
| 00AAD-062EF | sprite frame tables and animation scripts | verified (28 tables; frames render) |
| 08000-0EB05 | code, bank `$80` | verified |
| 18000-1F59A | code, bank `$81`: game modes, message engine, puzzle data | verified |
| 28000-2E02E | code, bank `$82`: menus, ranking, staff roll, resource records | verified |
| 37800-37CDF | message strings | verified (`text.md`) |
| 3C000-3EB70 | message font: blank cells, then glyphs from 3E000 | verified |
| 3F000-3F058 | LZ block, 2bpp: the ▶ and ▼ marks of the message window | verified (rendered) |
| 40000-731B0 | LZ tile and tilemap blocks with palettes between them | verified: `tools/blocks.py` covers it |
| 80000-9E1A3 | board themes: LZ backgrounds, raw piece sprites (stored row by row), palettes | verified for the LZ part |
| A0000-F6A60 | sound: BRR samples and sequences, streamed to the APU by `$80:B6D3` | verified for the samples |

## Free-space candidates (runs of 0xFF; filled with noise except 3EB70-3F000 and the end of 37CDF-3C000: 64 scenes unchanged)

062EF-08000, 0EB05-0FFA0, 10000-18000, 1F59A-28000, 2E02E-37800, 37CDF-3C000, 3EB70-3F000 (0x00), 3F058-40000,
731B0-80000, 9E1A3-A0000, F6A60-100000. In use by the build: 1F5A0-1FA00 (engine patch), 2E030-2E400 (longer staff roll pages), 062F0-07000 (sprite frames). About 200 KiB, so no expansion should be needed. The lower half of each bank is
only reachable as `$C0-$CF:0000-7FFF`.

Free RAM: `$7E:1D40-1FBF`, cleared at boot, then never written in any of the 64 scenes (write hooks) nor named in the
traced code. `$1F00-1F47` belong to the English engine. `$0CB0-0E7F` looks free in the code but is the sprite buffer.

## Compression - verified (`tools/lz.py`; all 125 blocks unpack and pack back to the same bytes)

LZSS, decoder `$80:A5BA` (init) and `$80:A5E3` (next byte):
- Flag byte, MSB first: 1 = literal byte, 0 = match.
- Match: one byte = absolute position in a 256-byte window, then a length nibble. Two matches share a byte: the low
  nibble belongs to the first. Length = nibble + 2 (2-17).
- The window (`$0300`) starts zero-filled with the write position at `$EF`.
- `lz.compress` repeats the developers' packer: Okumura's LZSS.C with one search tree for the whole window instead of
  one per first byte, and comparisons that stop at the end of the input. Between equally long matches the tree's shape
  decides, so any other packer gives valid but different bytes.
- The decoder carries into the bank byte (blocks 4F108, 5EA07, 6FD28 and 8F606 cross a bank), so a block fits anywhere.

## Repacking - verified (`tools/rebuild.py`)

- `unpack` gives the 125 blocks and 50 strings, `pack` writes them back with all 159 block pointers and the string
  pointers. Unedited = the original ROM (`tests/test_identity.py`). Block pointers are 24-bit addresses in the records,
  in tables at 0x1B1D8, 0x2805A and 0x2D60A, one at 0x909E (block 3F000), and `LDA #` triples in code.
- A block that outgrows its place moves to free space; strings may grow up to 0x3BFFF. Groups 2 and 1 move behind
  group 0 when they no longer fit before the table of groups, whose address is fixed in code.
- `tools/debug/moved.py`: all 64 debug scenes are pixel-identical to the original with every block and string moved and
  random bytes in the old places and the unused free space. So no pointer is missing, and no scene reads those bytes.
- `docs/re/writes.tsv` lists where each step of `build.py` may write; `tests/test_insert.py` compares step by step with
  the skill's `romdiff.py`, then follows every block, frame and text pointer in the finished ROM. A new code patch or
  redrawn frame needs its line there. One change sits in no table above: 51FE6-52015, raw tile numbers of the Ura Game
  timer values between two blocks.
- Boards and colour cycling depend on the frame a load or text ends. A different shot with another random board is a
  timing change, not broken data: compare the tiles, not the layout.

Block types: tiles `[words:16][LZ]`, loader `$80:CDA6`; tilemap `[x][y][w][h][LZ, w*h words]`, loaders `$80:CED2`
(as stored) and `$80:CE83` (offset by `$8D/$8E`). `$0EF0` is added to every tilemap word (tile base and palette). `$C8`
= VRAM word address. Uploads go through a queue in `$7E:8000`, sent in vblank by `$80:C8C2`.

## Resource records - verified (`tools/assets.py` resolves pointer -> RAM variable -> VRAM)

`$82:D902`: `[id][length][24-bit pointers...]` until a 0. `$80:90DD` walks them; the handler for an id is at
`$80:925A + id*2` and copies the pointers to fixed RAM variables, which the scene code loads. To replace a graphic:
change the pointer in the record, nothing else. `$82:D690-D8FF` holds the same kind of streams, one per board theme.
Slots `$E0-$EE` are scanned for memory packs with extra themes, which use the same records (bank fixed up at
`$80:AC82`). Text in such packs is outside this ROM.

## Sprite frames - verified by rendering (`tools/frames.py`)

- Frame table: 16-bit pointers (bank `$C0`) to `[count][flag]` + count x `[attr][x][y][tile]`; x, y signed. attr is
  OAM-like (vhoopppN), but bit 3 = 16x16 sprite (clear = 8x8). Bits as the game reads them: C0 flips, 20 y negative,
  10 x negative, 08 16x16, 06 added to the palette, 01 tile page. `flag` (0, 1 or 2) works as a palette offset
  (verified by redrawn frames).
- New frames of the English build go to 062F0-07000 (`tools/art.py`, FRAMES), or over the old frame when only one
  pointer names it. Identical frames are stored once.
- Pause window: table 0x1621; frames 0-5 the three-line sets, 6-9 two lines, 10-15 with パスワード, 16 the password label
  of 65D75, 17-26 its digits. Block 52056 loads at sprite tile 0x60, room for 40 tiles.
- Animation: `[duration][frame]` pairs; `00 xx` ends or loops.
- Lettering drawn as sprites can be laid out again by editing the frame, as long as its size fits or it is moved.

## Reaching screens

- Any screen from a cold boot: the debug tool (`modes.md`). Routes with plain button presses, for checks without a warp,
  in `tools/routes/`: `play1` (first board), `ura`, `puzzle1`, `password`, `editor`, `ranking`, `options`.
