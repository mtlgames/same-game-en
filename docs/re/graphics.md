# Text drawn as graphics

Sources: every LZ block was rendered as 4bpp and as 2bpp, tilemaps were rebuilt with `tools/assets.py --maps`, sprite
phrases with `tools/frames.py`, and every row below was seen in the emulator (phase 2). `python -X utf8
tools/recon_check.py` fails if a tile block is missing from this file.

Blocks are file offsets. "Map" = tilemap block that places the text; "frame" = sprite frame, as table/number. Scenes are
warps of the debug tool: `python -X utf8 tools/debug/tour.py <scene>` (`modes.md`).

## Survey: Japanese to redraw

| # | Screen | Japanese | Tiles | Placed by | Scenes |
|---|---|---|---|---|---|
| 1 | Title | logo 鮫亀 with さめ / がめ | 68C66 6ABAA 6CE41 | map 68552 | `title` |
| 2 | Mode menu | モードをえらんでね; さめがめ, うらがめ, つめがめ, ランキング, オプション | 6FD28 715A4 | map 6FB28 | `menu` |
| 3 | Option | サウンドをえらんでね; ステレオ, モノラル | 6FD28 72AA8 | map 72A1D, ステレオ/モノラル swapped by code | `options` `options_mono` |
| 4 | Level select | レベルをえらんでね | 6FD28 | map 40B58 | `sg_level` |
| 5 | Level select | buttons かんたん, ふつう, むずかしい, マニアック (this one only with a memory pack) | 4246D | frames 1CC5 | `sg_level` `sg_level_maniac` |
| 6 | Piece select | こまをえらんでね; ばらばらこま, くっつきこま | 432E1 | frames 1CC5/11-15 | `sg_piece_loose` `sg_piece_joined` |
| 7 | Game end | もうとれません | 47472 | frame 1CC5/22, moves down over the board | `sg_end` |
| 8 | Game end, all cleared | パーフェクト (arched) | 461A8 | frame 1CC5/18 | `sg_perfect` |
| 9 | Ranking, name entry | headings かんたん / ふつう / むずかしい / マニアック + さめがめランキング; おめでとう | 4891E 4B997 | maps 4D2A5 4D217 4D335 48875 4CFB6 | `rank_easy` `rank_normal` `rank_hard` `rank_maniac` `name_entry` |
| 10 | Ranking | 1ばん-5ばん | 4891E 4B997 | maps 4D87A 4D5E6 | `rank_easy` `rank_password` |
| 11 | Name entry | kana keyboard with ゛゜ and 終 | 4A0B6 4B997 | map 4CFB6 | `name_entry` |
| 12 | Ranking | subheadings とくてん, のこりこま; 今回のパスワード (on the ranking after a game, mode 0E: the score as a contest code) | 4D955 | frames 1CC5/25-26; 24 | `rank_easy` `rank_easy_left` `rank_password` |
| 13 | うらがめ setup | えらんでね; ルールをきめてね, 勝戦回数, タイム (value `$18F4`: 0 はやい, 1 ふつう, 2 おそい, 3 OFF; lengths at `$81:C909`) | 6FD28 | maps 4EFEB 51F16, values swapped by code | `ura_who` `ura_rules` `ura_rules_2` `ura_rules_3` |
| 14 | うらがめ setup | COM よわい, ふつう, つよい | 4F108 | frames 378A/2-4 | `ura_com_weak` `ura_com_normal` `ura_com_strong` |
| 15 | さめがめ, つめがめ pause window (L or R; also after the ranking) | もういちど, つぎのめん, もうやめる, パスワード | 52056 | frames from the record at `$1D2F` + 9 + 3 x (`$0EC8` - 1) | `sg_pause` `sg_after` `pz_pause` |
| 16 | うらがめ after a match | えらんでね; つづける, やめる | 5ADCB | map 5ACD1 | `ura_again` |
| 17 | つめがめ menu | えらんでね; はじめから, ロード, パスワード, くみたて | 5ADCB | map 5E060 | `pz_menu` |
| 18 | つめがめ menu | もんだいをえらんでね; もんだい, 1もん (only with a memory pack: the ROM has one set) | 5D202 | map 5D122 | `pz_select` |
| 19 | つめがめ password | パスワード (large) | 5E58F | map 5E4EA | `pz_password` |
| 20 | つめがめ board | 問題, のこり, つなぎ, すこあ〜 | 8A289 | map 8AC6D | `pz_goal_left` `pz_goal_link` `pz_goal_score` |
| 21 | つめがめ, every 10 puzzles | 10問正解, 20, 30, 40 | 61133 | frames 2F61/12-15, 17 for the outline set | `pz_card_10` `pz_card_20` `pz_card_30` `pz_card_40` `pz_clear_10` |
| 22 | つめがめ, all solved | パーフェクト (straight) | 62926 | frame 2F61/17 | `pz_card_50` |
| 23 | つめがめ pause window, パスワード picked | パスワード with the digits 0-9 | 65D75 | frames from the record at `$19AF` + 9 | `pz_pause_password` |
| 24 | Error: ROM pack | ROMパックがセットされていません。スーパーファミコンの電源を切り、セット後に再度電源を入れてください。 | 67A66 (2bpp) | map 68158 | `err_rom_pack` |
| 25 | Error: controller | コントローラーの接続が異常です。 | 67A66 (2bpp) | map 682B3 | `err_controller` |
| 26 | Error: memory pack | メモリーパックがセットされていません。 (then as 24) | 67A66 (2bpp) | map 68336 | `err_memory_pack` |
| 27 | Menu wallpaper | 鮫 and 亀 among SAME GAME | 4022C | maps 40000 4090D 4D3DE 4D640 6F87E 7280A | `menu` `sg_level` |
| 28 | うらがめ wallpaper | うらがめ among URA GAME | 5053A | maps 50151 55E16 5A972 4EC7F 51BDF | `ura_who` `ura_draw` `ura_1p_win` `ura_match_end` |
| 29 | つめがめ wallpaper | つめがめ among TSUME GAME | 5BAC5 | maps 5CD93 5DCFE 5E144 60D3B | `pz_menu` `pz_card_10` |

**State (phase 6, 2026-12-23): all 29 rows are redrawn.** Texts: `script/graphics.json` (by row); drawing: `tools/gfx.py`
(one function per screen), importer `tools/art.py`, lettering `tools/letters.py` and `font/`; `tests/test_gfx.py` fails if
a row has no English or a text isn't drawn. Kept Japanese: only the two kanji 鮫亀 of row 1 (D5); the red boxes beside
them read SAME / GAME. `tools/ppu.py` cuts single layers out of a `tour.py --dump`.

Found while drawing: the timer of row 13 has a fourth value, OFF (values at 0x51FD2, tables `$81:D6FB` / `$81:D750`). The
wallpaper patterns repeat every 88x32 px (27: no shift, 28: 64 px to the right every 32 rows) and 96x32 px (29). The menu
cursor's x is at 0x2A738.

Things that shaped the plan:
- **The lettering is a kana set of 16x16 cells shared by several screens** (6FD28 serves rows 2, 3, 4, 13). English
  needs new tile sets per screen, or a shared 8x16 Latin alphabet in the same style, which would fit better: 2 letters
  per cell.
- Rows 24-26 are 2bpp, the only such block. They can't be reached in normal play without the hardware fault.
- Row 1: the logo already contains GAME GAME / SAME GAME in Latin letters. Decision D5: keep the original logo if there
  is no official English one, else translate; settle it in phase 6.
- Row 11 defines which characters a ranking name can hold, so rows 9-11 and the default names (`text.md`) go together.
- Row 15 draws the picked line green, the others white, over a tinted 64x80 window: the longest English line has about
  the width of 5 kana. Frames are per line set (`$0EC8`), not per word.
- Memory packs can bring their own piece sets, puzzle sets and マニアック level; their lettering is not in this ROM.

## Checked on screen, no Japanese (phase 2)

- The ROM's six piece themes (`sg_theme_easy`, `sg_theme_normal`, `sg_theme_hard1`-`4`), the うらがめ board (`ura_play`)
  and the つめがめ boards: pieces, backgrounds and SCORE / GET / LEFT carry no Japanese.
- `ura_draw`, `ura_1p_win`, `ura_2p_win`, `ura_match_1p`, `ura_match_2p`: DRAW, 1P WIN, 2P WIN (wallpaper = row 28).
- `staff_roll`, `staff_end`: English capitals.

## Blocks with English or no text (checked, nothing to do)

- English: 471B7 (0-9, BONUS), 52505 (GAMES, TR-), 53C76 (WIN, MATCH), 561DD 5747F 58B0F (1P WIN, 2P WIN), 58F47 (DRAW),
  6F461 (PUSH START), 64516 (staff roll font), 81391 840FE 891B9 8B917 8E433 (SCORE GET LEFT), 9D4FD (1P 2P), 9D14C
  (digits), 00040 00663 (debug font).
- Pictures only: 3F000 (2bpp ▶ ▼ marks) 00A51 40C56 43FF2 44AE3 53147 55708 5A48E 5EA07 60036 63998 649ED 6608C 678EB 71B6C 89842 89C36 8AF74
  8C976 8DC62 8F606 9D867 9DDDD.
