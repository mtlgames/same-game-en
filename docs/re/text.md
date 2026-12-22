# Message engine (real strings)

Only 50 strings are real text; everything else on screen is drawn as graphics (`graphics.md`). `python -X utf8
tools/dump_text.py` prints them all and exits 1 on an unknown code or an uncovered byte.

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

There is **no lowercase** and no Latin punctuation: phase 5 draws those glyphs (0x26-0x9D is free once no kana is left).

## Control codes (jump table `$81:9E05`) - none takes an argument (verified from the handlers)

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

The clear routine (`$81:9C66`) loops over 6 tile rows of 17 cells, so the puzzle-mode window is probably 3 lines of
16-17 characters: a **guess** until phase 5 measures it.

## Drawing - verified (disassembly; the demo read こ at `$C3:E1A0`; DMA log and VRAM dump of the demo)

- `$81:9C9F` starts string (`$48`, `$49`) as a task; `$0569/$056A` = x, y in tiles. `$81:9D00` draws a character every 5
  frames, with a typing sound for codes 26-CF except 2F.
- `$80:D007` builds one 8x16 glyph from the 1bpp font (16 bytes a glyph, base pointer in `$19C2`-`$19C4`; the ROM font
  is file 3E000-3EB6F) and queues it as two 2bpp tiles for BG3: ink on plane 0, a shadow one pixel right and down on
  plane 1.
- Glyphs go to a ring of 64 slots from VRAM word `$5800` (counter `$0568`, tile `$100` + 2 x slot); every character
  drawn takes a new slot. **A screen with more than 64 characters overwrites its first ones**: check long English
  menus in the phase 5 spike.
- Callers of `$81:9C9F`: 0x1918A (demo line), 0x1A6C9-0x1AAEE (editor), 0x1B6EE-0x1BA6E (puzzle mode): 18 calls, the
  same 18 in a raw byte search as in the trace. Puzzle mode takes `$49` from the goal type `$1918` (0.00-0.11), the
  praise table 0x1B75D (0.12-0.19, one byte per puzzle) or a constant (0.20, 0.23-0.25).
- **Never shown** (no caller passes them; read from the code): 0.21, 0.22, 0.26-0.31, 1.08, 1.09. Translate them anyway,
  but they need no fitted box and `textcover.py` should skip them.
- Any string in the game's own box: `python -X utf8 tools/debug/strings.py --ids 0:23,1:0-13` (`modes.md`).

## Other text that is not graphics

- **Staff roll** - verified by decoding: ASCII capitals, already English/romaji. Page list 0x2CBD6 (16-bit, bank `$82`,
  ends with 0) to pages at 0x2CC10-0x2D0C5: lines `[00 or 01][x][y]` ASCII `00`, page ends with `FF`. Font: tile block
  `64516`. Typos of the original ("EXECTIVE PRODUCER") are worth a look in phase 6.
- **Default ranking names** - verified (the decoded names match the ranking screen, route `ranking.txt`): `$82:B32D`, 40 records of `[4 font cells][score:32]`, copied to SRAM
  `$30:6030`. Cell number = 16x16 cell in tile blocks `4A0B6` + `4B997` (0 = blank, 1 = あ, 2 = い ...). Each table of 5
  spells a line, e.g. かんたん/さめがめ/とくてん/とっぷご/でーた (easy Same Game score top-five data). The maniac one
  has すぺしゃ/るだよー ("it's special!") across two rows. English needs the name-entry alphabet first (`graphics.md`).
- **Signatures, not text - never translate:** 0xAC4A `SameGame UraGame TsumeGame Data` (verified: `$80:AC29` compares
  its first 16 bytes with a memory pack). Guesses from their wording and place, leave them alone too: 0xABF7
  `さめがめＲＯＭ！` and 0xAC07 `さめがめデータ！SAME GAME DATA` (Shift-JIS), 0x1AE03 `tsumegame stage data   Ver 0.00`,
  0x82FC `SameGameByHudson`, 0xD5B6 `Same Game By HUDSON SOFT ver 1.0`.
- **Leftover developer tools:** a memory dump viewer at `$82:85A1` with the strings `DUMP ADDRESS`, `STEP ADDRESS`
  (0x2856C) and `[     CODE     ]` (0x289C9), and an 8x8 ASCII font (blocks `00040`, `00663`). How to open it is
  unknown.
