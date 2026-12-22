# Text

The 50 strings of the message engine, the staff roll and the default ranking names are the only text; everything else on
screen is drawn as graphics (`graphics.md`). All three are in `script/*.json` (fields: `tools/gametext.py`), with the
tables in `tbl/`. `python -X utf8 tools/gametext.py` checks them against the ROM: roundtrip, coverage of the three areas,
and no other run in the code banks or unpacked blocks that reads as ASCII or Shift-JIS text, except the listed `NOT_TEXT`.

## Where - verified (dump_text.py: 0 unknown codes, every byte of 0x37800-0x37CDE covered)

| What | Address | Format |
|---|---|---|
| Group table | `$C3:7A38` (file 0x37A38) | 3 x 16-bit pointer (bank `$C3`), group = `$48` |
| String pointers | group 0 `$7A3E` (32), group 1 `$788A` (14), group 2 `$7800` (4) | 16-bit, bank `$C3`, index = `$49` |
| Strings | file 0x37800-0x37CDE | one byte per character, ends with `00` |

- Group 0: puzzle-mode (つめがめ) goals, praise, save/load results. Group 1: puzzle editor (くみたて / つくる) menus.
  Group 2: the four scrolling lines under the title demo.
- Pointers are 16-bit with a fixed bank (`LDA #$C3` at `$81:9CC7`), so longer English text must stay in bank `$C3` or
  that load is patched. `$C3:7CDF-BFFF` is 0xFF (free-space candidate, 17 KiB, `map.md`).

## Encoding - verified (decoded strings match the demo line and the editor screen in the emulator)

Code - 0x20 = glyph number.

| Codes | Characters |
|---|---|
| 20 | space |
| 21-25 | 。「」、・ |
| 26-5F | を ぁぃぅぇぉゃゅょっ 〜 あ-ん ゛゜ (JIS X0201 order, minus 0x80) |
| 66-9D | ヲ ァィゥェォャュョッ ー ア-ン (JIS X0201 order, minus 0x40) |
| A0-B9 | A-Z |
| C0-C9 | 0-9 |
| D0-D6 | → ♪ ？ ！ ♡ ♯ ♬ |
| others | solid blocks: unused |

There is **no lowercase** and no Latin punctuation, so an English build has its own font and codes: see "English engine".

## Control codes (jump table `$81:9E05`) - none takes an argument (verified from the handlers)

Names in the script (`tbl/jp.tbl`): 01 `{nl}`, 05-07 `{pal0}` `{pal1}` `{pal4}`, 08 `{item}`, 09 `{menu}`, 0B `{stay}`, 0E
`{instant}`, 10 `{num2}`, 11 `{num5}`, 12 `{cheer}`; 03 and 04 are part of the voiced kana. `{stay}` ends the string, so the
`{nl}` after it does nothing.

| Code | Effect | State |
|---|---|---|
| 00 | wait for a button with a blinking mark (`$81:9BC8`), then end | verified (code) |
| 01 | new line (two tile rows down, x = 0); if the next byte is `00`, does what `00` does | verified (code) |
| 02, 0C | wait for a button with a blinking mark; no string uses them | verified (code) |
| 03 / 04 | the next kana gets ゛ / ゜ (glyph `$3D`+n is ORed over it) | verified (decode) |
| 05 / 06 / 07 | text colour: `$056B` = 00 / 04 / 10, added to the tilemap attribute | verified (code) |
| 08 | remember this position as a menu item (up to 9: `$056D`, `$0575`) | verified (code) |
| 09 | run the menu on the remembered items (result in `$0567`) | verified (code) |
| 0A | clear the text area and go to the top left; no string uses it | verified (code) |
| 0B | set bit 1 of `$057D` and end at once: the text stays on screen | verified (code) |
| 0D | toggle bit 1 of `$057D` | verified (code) |
| 0E | toggle bit 2 of `$057D`: draw at once instead of letter by letter | verified (code) |
| 0F | like `01`, but one tile row down | verified (code) |
| 10 / 11 | print the number in `$0580`: last 2 digits / all 5, leading zeros blank | verified (code) |
| 12 | sets `$0587` = 1; it sits before で〜す and ね〜 | the speaker's gesture: seen in the emulator, she cheers at つめがめで〜す (scene `pz_greeting`) |
| 13, 14 | nothing | verified (code) |

The clear routine (`$81:9C66`) loops over 6 tile rows of 17 cells, but it is not what clears the puzzle panel: the callers
use `$81:B9B6`, which restores the panel's rows 3-20.

## English engine (phase 5) - verified (`tools/marker_check.py`: every ink and shadow pixel of 100 strings in VRAM)

- `asm/vwf.asm` packs glyphs pixel by pixel into the original's tile slots; hooks at `$81:9C9F` (start of a string) and
  `$81:9D49` (draw a character), code at `$81:F5A0`, variables at `$7E:1F00-1F47`. `tools/engine.py` applies it and lists
  every place it writes. Letters come every 3 frames (was 5); digits, letters and `?` make the typing sound.
- Font: `font/message.txt` (drawn for this project), packed by `tools/msgfont.py` over the original font (3E000), widths
  at 3E800. Codes: `tbl/en.tbl` = ASCII, then ♪ ♥ → © at 80-83; 7F = nothing, printed for a number's leading zeros.
- A new tile starts at a line, a menu item and a colour change; so a colour change inside a word leaves a gap up to 7 px.
  Ink over a shadow takes the palette's colour 3, near white, as in the original: coloured words look patchy (no shown
  string has any).
- `tools/layout.py` knows the boxes and is the lint: width per box in `docs/boxes.tsv`, lines per box, 60 px on the last
  line of a string that waits (the ▼ stands at 64 px, whatever the text), at most 64 tiles a string, items start with a space.
- All panel strings are drawn at tile 21,7. The panel fits 72 px (12-13 letters) x 4 lines above the girl, 7 in the editor.
  The demo line is a ticker on a 256 px ring.
- A message without English shows `[id] The quick brown fox...`; `build.py --marker` does so for all.

## Drawing - verified (disassembly; the demo read こ at `$C3:E1A0`; DMA log and VRAM dump of the demo)

- `$81:9C9F` starts string (`$48`, `$49`) as a task; `$0569/$056A` = x, y in tiles. `$81:9D00` draws a character every 5
  frames, with a typing sound for codes 26-CF except 2F.
- `$80:D007` builds one 8x16 glyph from the 1bpp font (16 bytes a glyph, base pointer in `$19C2`-`$19C4`; the ROM font
  is file 3E000-3EB6F) and queues it as two 2bpp tiles for BG3: ink on plane 0, a shadow one pixel right and down on
  plane 1.
- Glyphs go to a ring of 64 slots from VRAM word `$5800` (counter `$0568`, tile `$100` + 2 x slot); every character
  drawn takes a new slot. A screen with more than 64 characters overwrites its first ones; the English engine takes a
  slot per 8 px instead, and `layout.py` checks the count.
- Callers of `$81:9C9F`: 0x1918A (demo line), 0x1A6C9-0x1AAEE (editor), 0x1B6EE-0x1BA6E (puzzle mode): 18 calls, the
  same 18 in a raw byte search as in the trace. Puzzle mode takes `$49` from the goal type `$1918` (0.00-0.11), the
  praise table 0x1B75D (0.12-0.19, one byte per puzzle) or a constant (0.20, 0.23-0.25).
- **Never shown** (no caller passes them; read from the code): 0.21, 0.22, 0.26-0.31, 1.08, 1.09. Translate them anyway,
  but they need no fitted box and `textcover.py` should skip them.
- Any string in the game's own box: `python -X utf8 tools/debug/strings.py --ids 0:23,1:0-13` (`modes.md`).

## Other text that is not graphics

- **Staff roll** - verified (roundtrip): ASCII capitals, already English/romaji. Page list 0x2CBD6 (28 x 16-bit, bank
  `$82`, ends with 0), pages at 0x2CC10-0x2D0C5: lines `[00 or 01][x][y]` ASCII `00`, page ends with `FF`. The 29th page
  (PRESENTED BY HUDSON SOFT) is not in the list: its address is in code (`LDA #` at 0x29081, 0x29085, 0x29089). Font:
  tile block `64516` with A-Z, 0-9 and © (written `@`); `$82:929C` draws anything else blank and small letters as
  capitals. The original's typo "EXECTIVE PRODUCER" is worth a look in phase 6. The area is full, so longer pages go to
  0x2E030 (`gametext.write_staff`). `$1CD4` points to a second list, in a memory pack (guess: nothing in the ROM fills it).
- **Default ranking names** - verified (roundtrip; the names match the ranking screen, route `ranking.txt`): `$82:B32D`,
  40 records of `[score:32][4 font cells]`, copied to SRAM `$30:6030`. Cell number = 16x16 cell in tile blocks `4A0B6` +
  `4B997`, table `tbl/cells.tbl`: tile = (n / 8) * 32 + (n % 8) * 2, plus 1, 16 and 17. Each table of 5 spells a line,
  e.g. かんたん/さめがめ/とくてん/とっぷご/でーた (easy Same Game score top-five data). The maniac one has
  すぺしゃ/るだよー ("it's special!") across two rows. English needs the name-entry alphabet first (`graphics.md`).
- **Name-entry keyboard** - verified (code): `$82:A8B5`, 6 rows of 11 cell numbers (0 = no key, 32/33 = ゛゜, 38 = 終);
  `$82:ACB0` adds the row's start (`$82:A86D`, row `$08FA`) and the column (`$08F9`). `$82:ACE4` puts the cell in
  `$7F:6B25` + `$08FB` (4 at most). The ゛ key turns a cell into the one at `$82:A8F7` + cell, ゜ at `$82:A949` + cell
  (`$82:AD09`). The map 4CFB6 draws the same grid, so change both. `$82:A873` says which keys the cursor may land on:
  0 = a key, 1 = skip one, 2 = the gap between the halves. English layout: `gfx.KEYS`; the space key types cell 00, the
  sign on it is cell 31 (`tbl/cells_en.tbl`). Verified by typing in the emulator.
- **Signatures, not text - never translate:** 0xAC4A `SameGame UraGame TsumeGame Data` (verified: `$80:AC29` compares
  its first 16 bytes with a memory pack). Guesses from their wording and place, leave them alone too: 0xABF7
  `さめがめＲＯＭ！` and 0xAC07 `さめがめデータ！SAME GAME DATA` (Shift-JIS), 0x1AE03 `tsumegame stage data   Ver 0.00`,
  0x82FC `SameGameByHudson`, 0xD5B6 `Same Game By HUDSON SOFT ver 1.0`.
- **Leftover developer tools:** a memory dump viewer at `$82:85A1` with the strings `DUMP ADDRESS`, `STEP ADDRESS`
  (0x2856C) and `[     CODE     ]` (0x289C9), and an 8x8 ASCII font (blocks `00040`, `00663`). How to open it is
  unknown.
