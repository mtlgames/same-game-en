# Battery save (8 KiB at `$30:6000`)

Verified from the boot check `$80:D580`, the writers, and edited saves the game accepts (`tools/debug/save.py`).

| Address | Contents |
|---|---|
| 6000 | 1 while a write runs; not 0 at boot = the whole save is wiped |
| 6001-600F | unused, 0 after a wipe (the edited test saves keep a marker in 600F) |
| 6010 | `Same Game By HUDSON SOFT ver 1.0`; compared at boot: **never translate** (ROM copy 0xD5B7) |
| 6030 | 8 rankings x 5 rows x [score, 32 bits][4 name cells]: points easy, normal, hard, maniac (best first), then pieces left easy to maniac (fewest first). Out of order = wipe |
| 6170 | `tsumegame stage data   Ver 0.00`; compared at boot: **never translate** (ROM copy 0x1AE05) |
| 6190 | own puzzles in the editor, 0-10; 61A0: their addresses; 6220 + 200 x n: data (186 bytes) |
| 7620 | checksum: 16-bit sum of the 495 bytes from 7622 |
| 7622 | さめがめ game in progress, first byte 1 = valid; a bad sum clears only this part |
| 7AB7 | puzzles solved, one byte for each of 16 sets; 50 or more = wipe |

- Name cells: numbers of 16x16 cells (`text.md`). **An English name alphabet changes what these numbers draw**, so saves of
  the Japanese game show other letters; the default names are written only when a save is new or wiped.
- The sound options are not saved.
- Test saves (`work/saves/`, rebuilt by `save.py cases`): `stress_names` (4 wide letters, 999,999 points (the
  ranking draws 6 digits; a 7th is a wrong tile in the original too), 49 puzzles, 10 own puzzles), `stress_low` (blank names, 0), `stress_one`. Phase 8 adds the widest English names.
