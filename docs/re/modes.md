# Game modes, tasks and the debug warp

`python -X utf8 tools/trace_dis.py` disassembles all code reachable from the vectors, the mode table and every task
start to `work/re/dis/all.txt`; `--show START END` prints a range compactly. Everything here is **verified** by the warps
(`tools/debug/scenes.lua`) unless marked.

## Tasks (cooperative, 64 slots, run once a frame from the main loop `$80:A679`)

- Slot X: address `$135C/$139C/$13DC,x` (low, high, bank), priority `$129C,x`, sleep counter `$12DC,x` (FF = waits for a
  child), parent `$125C,x`. Every task runs with 8-bit A and X/Y and returns with RTL; next frame it starts again at its
  stored address, so "the loop" of a screen is simply the code after its last YIELD.
- `$80:DD76` YIELD (resume after this call next frame), `$80:DD71` WAIT A frames, `$80:DD8A` ENDTASK.
- `$AE-$B0` = task address, then `$80:DE29`/`DE2F` = run it as a child and wait for it (CALLTASK); `$80:DC87` with `$B1` =
  priority, or `$80:DC7F`, starts it beside the caller.
- `$80:D7DC` fade in, `$80:D7C2` fade out, `$80:826D` / `$80:825B` screen off / on, `$80:B10F` sound command A.

## Modes

`$80:A749`: `$41` = `$43`, then the task of that mode from the table at `$80:A77C` (24-bit entries). A mode ends by
writing the next one to `$43`. `$42` = the previous mode.

| Mode | Task | Screen |
|---|---|---|
| 03 | 82DE9C | leftover: memory dump viewer (`$82:839D`) when `$043E` is not 0, else mode 0F; nothing starts it |
| 04 | 82D0C6 | title; after 30 s mode 13 |
| 05 | 82A44D | mode menu; next mode from the table `$82:A505` = 0B 08 15 14 06 |
| 06 | 82ADB3 | option |
| 07 | 819FA6 | さめがめ board |
| 08 | 81E840 | うらがめ: players (81CFA5), rules (81D3F0), board (81E938), round (81DA7A), match (81E2BB), again (81E5D5) |
| 09 | 81B24A | つめがめ board; `$1914` puzzle index, `$1918` goal type, `$1928` 1-2 = played from the editor |
| 0A | 81A03E | さめがめ after the ranking: the board with the pause window (`$0EC8` = 81) |
| 0B | 81A28B | さめがめ setup: level (82BE3A), pieces (82C255), then 07 |
| 0C | 8194B5 | error: memory pack missing, or ROM pack when `$0552` = 7. Any mode ends here when the pack check `$80:ACDD` fails |
| 0D | 819480 | error: controller |
| 0E | 82B56D | ranking after a game, with 今回のパスワード; next mode in `$44` |
| 0F | 828AE5 | staff roll; page counter `$0453`, end `$0452` = FF |
| 10 | 81A5EE | puzzle editor (くみたて) |
| 11, 12 | 81B219, 81B1E7 | つめがめ boards of the editor's test play (guess: not followed) |
| 13 | 818D3D | title demo |
| 14 | 82BBE1 | ranking from the menu; page `$0EEA` 0-5, 6-7 マニアック when a memory pack adds that level (`$19DB`) |
| 15 | 82933C | つめがめ menu: puzzle set (829473, only with a pack), menu (82998E), password (829D20) |

- End of a さめがめ game: `$80:9C13` sets `$1D` = 1 (board empty) or 2 (no moves); `$81:A1F4` picks パーフェクト (82C4AB, bonus
  in `$0F3F`) or もうとれません (82C7A5); then name entry (82A99B) if the score ranks, then mode 0E, then 0A.
- つめがめ: goal check `$81:B7D9` (counter `$0467` + 2 x colour); solved = message, and at 10, 20, 30, 40, 50 the card
  (82A083, by `$1914`); not solvable = 「もうキライ！」. Goal types (`$81:B7CD`): 0-5 clear all / a colour, 6-10 link n, 11
  score. Puzzle data: pointer table at `[$19B3]`, first byte = goal type. `$1914` = 9 and up without passing the menu
  (mode 15) reads garbage: the puzzle set is not loaded yet.
- Pause window: `$81:A350`, line set `$0EC8` (1 さめがめ, 3 つめがめ, 4 past puzzle set 16; bit 7 = can't be closed).
- Board: `$7E:2320` + 32 x row + column; size `$22/$23`; cursor `$26/$27`; `$1C` level; `$1B` game (0 さめ, 1 うら, 2 つめ).
- Input: `$96` = pressed this frame, 16-bit as in `$4218` (Start 1000, A 0080, B 8000, L/R 0030).

## Debug tool

| Command | Does |
|---|---|
| `python -X utf8 tools/debug/tour.py [scene ...] [--rom R] [--out D] [--jobs N]` | quick look: many scenes per emulator, a shot each and contact sheets (all of them in 1-3 minutes); `--sav` boots with a battery save |
| `python -X utf8 tools/debug/strings.py [--ids 0:3,7-9]` | string viewer: any of the 50 messages in the game's own box, one shot each |
| `python -X utf8 tools/debug/save.py cases` / `show` / `edit` | battery-save editor (`save.md`) |
| `python -X utf8 tools/debug/check.py [--resume]` | the phase-2 check: a cold boot, state and proof shot per scene in `work/states/`, all strings, the edited saves |

- `scenes.lua` holds the warps, `scenes.tsv` the mode byte that proves each and a frame cap; a warp also proves itself by
  its `proof` address, the screen's own input loop, still running. A new scene needs a row in both (a test checks it).
- Steps wait for an address, not a frame count, so longer English messages don't break them.
- One scene by hand: `emu.py ROM --out D --script tools/debug/warp.lua --var "SCENE='sg_end'" --frames 1400`; it stops when
  the scene has settled. `--var EXPLORE=1` runs on, e.g. the whole staff roll with `--frames 12000 --shot-every 60`.
- Editor scenes (`ed_*`) walk its menus from an empty save; `ed_save` places two pieces, clears them in the test play and
  so reaches 「セーブする？」 the real way. The editor's board has 8 px cells: a 5-frame press of a direction moves two.
- `sg_name_*` end a game with 123,456 points (`$0F2B`, 32 bits, set when the ranking check `$80:CB98` starts) and type a
  name; the game writes it to the battery save. The number entry (`$81:AB40`) starts on its last digit.
- `tools/debug/staff.lua` shoots all 29 staff pages; `tools/qa.py tour` runs everything for phase 8 (`docs/review.md`).
- The string viewer draws every string where the screen's first message goes (x, y in `$0569/$056A`), including the ten
  that the game never shows (`text.md`): 0.26-0.31 are wider than the puzzle panel there, which is harmless.
