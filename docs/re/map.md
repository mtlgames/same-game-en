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

## Free-space candidates (runs of 0xFF; not proven free - trap-fill and tour before use)

062EF-08000, 0EB05-0FFA0, 10000-18000, 1F59A-28000, 2E02E-37800, 37CDF-3C000, 3EB70-3F000 (0x00), 3F058-40000,
731B0-80000, 9E1A3-A0000, F6A60-100000. About 200 KiB, so no expansion should be needed. The lower half of each bank is
only reachable as `$C0-$CF:0000-7FFF`.

## Compression - verified (`tools/lz.py`; 100+ blocks end exactly where the next block or palette starts)

LZSS, decoder `$80:A5BA` (init) and `$80:A5E3` (next byte):
- Flag byte, MSB first: 1 = literal byte, 0 = match.
- Match: one byte = absolute position in a 256-byte window, then a length nibble. Two matches share a byte: the low
  nibble belongs to the first. Length = nibble + 2 (2-17).
- The window (`$0300`) starts zero-filled with the write position at `$EF`.
- No compressor yet: phase 3 writes one. If a redraw packs larger than the original, move it to free space and update
  its pointer in the resource record.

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
  OAM-like (vhoopppN), but bit 3 = 16x16 sprite (clear = 8x8). `flag` (0, 1 or 2) is unexplained.
- Animation: `[duration][frame]` pairs; `00 xx` ends or loops.
- Lettering drawn as sprites can be laid out again by editing the frame, as long as its size fits or it is moved.

## Hints for phase 2 (guesses until tried)

- Mode menu order: さめがめ, うらがめ, つめがめ, ランキング, オプション. Cold-boot routes that work, in
  `tools/routes/`: `play1` (first board), `ura`, `puzzle1`, `password`, `editor`, `ranking`, `options`.
- Puzzle passwords are 4 digits, and the editor (くみたて) saves to SRAM: both are cheap ways into late puzzles.
- `$48/$49` choose the string: calling `$81:9C9F` with them shows any message in its own box.
