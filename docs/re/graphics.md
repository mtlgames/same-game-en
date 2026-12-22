# Text drawn as graphics

Sources: every LZ block was rendered as 4bpp and as 2bpp, tilemaps were rebuilt with `tools/assets.py --maps`, sprite
phrases with `tools/frames.py`, and the menus, うらがめ, password, editor, ranking and option screens were compared with
the emulator. `python -X utf8 tools/recon_check.py` fails if a tile block is missing from this file.

Blocks are file offsets. "Map" = tilemap block that places the text; "frame" = sprite frame, as table/number.

## Survey: Japanese to redraw

| # | Screen | Japanese | Tiles | Placed by | Seen in emulator |
|---|---|---|---|---|---|
| 1 | Title | logo 鮫亀 with さめ / がめ | 68C66 6ABAA 6CE41 | map 68552 | yes |
| 2 | Mode menu | モードをえらんでね; さめがめ, うらがめ, つめがめ, ランキング, オプション | 6FD28 715A4 | map 6FB28 | yes |
| 3 | Option | サウンドをえらんでね; ステレオ, モノラル | 6FD28 72AA8 | map 72A1D, ステレオ/モノラル swapped by code | yes |
| 4 | Level select | レベルをえらんでね | 6FD28 | map 40B58 | yes |
| 5 | Level select | buttons かんたん, ふつう, むずかしい, マニアック | 4246D | frames 1CC5 | yes (first three) |
| 6 | Piece select | こまをえらんでね; ばらばらこま, くっつきこま | 432E1 | frames 1CC5/11-15 | yes |
| 7 | Game end | もうとれません | 47472 | frame 1CC5/22 | no |
| 8 | Game end, all cleared | パーフェクト (arched) | 461A8 | frame 1CC5/18 | no |
| 9 | Ranking, name entry | headings かんたん / ふつう / むずかしい / マニアック + さめがめランキング; おめでとう | 4891E 4B997 | maps 4D2A5 4D217 4D335 48875 4CFB6 | かんたん, ふつう only |
| 10 | Ranking | 1ばん-5ばん | 4891E 4B997 | maps 4D87A 4D5E6 | yes |
| 11 | Name entry | kana keyboard with ゛゜ and 終 | 4A0B6 4B997 | map 4CFB6 | no |
| 12 | Ranking | subheadings とくてん, のこりこま; 今回のパスワード (when it shows: unknown) | 4D955 | frames 1CC5/25-26; 24 | subheadings yes, 24 no |
| 13 | うらがめ setup | えらんでね; ルールをきめてね, 勝戦回数, タイム, ふつう, おそい, はやい | 6FD28 | maps 4EFEB 51F16, values swapped by code | yes (partly) |
| 14 | うらがめ setup | COM よわい, ふつう, つよい | 4F108 | frames 378A/2-4 | no |
| 15 | うらがめ, つめがめ pause / retry | もういちど, つぎのめん, やる, パスワード | 52056 | frames 378A and 2F61 (which ones: unknown) | no |
| 16 | うらがめ after a match | えらんでね; つづける, やめる | 5ADCB | map 5ACD1 | no |
| 17 | つめがめ menu | えらんでね; はじめから, ロード, パスワード, くみたて | 5ADCB | map 5E060 | yes |
| 18 | つめがめ menu | もんだいをえらんでね; もんだい, 1もん | 5D202 | map 5D122 | no |
| 19 | つめがめ password | パスワード (large) | 5E58F | map 5E4EA | yes |
| 20 | つめがめ board | 問題, のこり, つなぎ, すこあ〜 | 8A289 | map 8AC6D | yes (問題, のこり) |
| 21 | つめがめ, every 10 puzzles | 10問正解, 20, 30, 40 | 61133 | frames 2F61/12-15, 17 for the outline set | no |
| 22 | つめがめ, all solved | パーフェクト (straight) | 62926 | frame 2F61/17 | no |
| 23 | つめがめ result | パスワード | 65D75 | unknown | no |
| 24 | Error: ROM pack | ROMパックがセットされていません。スーパーファミコンの電源を切り、セット後に再度電源を入れてください。 | 67A66 (2bpp) | map 68158 | no |
| 25 | Error: controller | コントローラーの接続が異常です。 | 67A66 (2bpp) | map 682B3 | no |
| 26 | Error: memory pack | メモリーパックがセットされていません。 (then as 24) | 67A66 (2bpp) | map 68336 | no |
| 27 | Menu wallpaper | 鮫 and 亀 among SAME GAME | 4022C | maps 40000 4090D 4D3DE 4D640 6F87E 7280A | yes |
| 28 | うらがめ wallpaper | うらがめ among URA GAME | 5053A | maps 50151 55E16 5A972 4EC7F 51BDF | yes |
| 29 | つめがめ wallpaper | つめがめ among TSUME GAME | 5BAC5 | maps 5CD93 5DCFE 5E144 60D3B | yes |

Things that shape the plan:
- **The lettering is a kana set of 16x16 cells shared by several screens** (6FD28 serves rows 2, 3, 4, 13). English
  needs new tile sets per screen, or a shared 8x16 Latin alphabet in the same style, which would fit better: 2 letters
  per cell.
- Rows 24-26 are 2bpp, the only such block. They can't be reached in normal play: warp or force the check.
- Row 1: the logo already contains GAME GAME / SAME GAME in Latin letters. Decision D5: keep the original logo if there
  is no official English one, else translate; settle it in phase 6.
- Row 11 defines which characters a ranking name can hold, so rows 9-11 and the default names (`text.md`) go together.
- Memory packs can bring their own piece sets; their lettering is not in this ROM.

## Blocks with English or no text (checked, nothing to do)

- English: 471B7 (0-9, BONUS), 52505 (GAMES, TR-), 53C76 (WIN, MATCH), 561DD 5747F 58B0F (1P WIN, 2P WIN), 58F47 (DRAW),
  6F461 (PUSH START), 64516 (staff roll font), 81391 840FE 891B9 8B917 8E433 (SCORE GET LEFT), 9D4FD (1P 2P), 9D14C
  (digits), 00040 00663 (debug font).
- Pictures only: 3F000 (2bpp ▶ ▼ marks) 00A51 40C56 43FF2 44AE3 53147 55708 5A48E 5EA07 60036 63998 649ED 6608C 678EB 71B6C 89842 89C36 8AF74
  8C976 8DC62 8F606 9D867 9DDDD.
- False hits of the block scan (raw sprite data that happens to decode): 8193E 87E20 88500 88580 88582.
