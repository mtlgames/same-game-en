# Glossary - Same Game

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Name-san). Name order: Western (given name first).
- Romanisation source: official English names where they exist, else an earlier fan patch, else Hepburn without macrons.
  The staff roll already spells its names in capitals: keep those spellings (SYOUJI, KOUSAKU), only swap the order.
- Credits: English.
- Abbreviations: full names and terms everywhere; prefer engine changes over shortening.

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...', ・・・ -> ..., ！？ -> !?
- A cheerful girl hosts the puzzles and the demo (わよ, のよ, で〜す): warm, teasing, short exclamations.
- Menu choices and headings are capitalised (New Game, Choose a Level!); messages are sentences.
- One word per action everywhere: なくす / けす = Clear, つなぐ = Link. The board label, the goals and the editor agree.

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| さめがめ / 鮫亀 | Same Game | | the game and its first mode; the game's own lettering says SAME GAME | Samegame, Shark Turtle |
| うらがめ | Ura Game | | versus mode; wallpaper says URA GAME | Reverse Game |
| つめがめ | Tsume Game | | puzzle mode; wallpaper says TSUME GAME | Tsumegame |
| こま | piece / pieces / Pieces | | | tile, stone |
| もんだい / 問題 | puzzle / puzzles / Puzzle / Puzzles | | | problem, question |
| つなげる / つなげて / つなぎ | Link / link | | | connect, chain |
| なくする / けして | Clear / clear | | | erase, delete |
| のこり | Left | | pieces still on the board | |
| とくてん / てんすう / すこあ〜 | Score / score / points | | | |
| かんたん | Easy | | | |
| ふつう | Normal / Fair | | Fair only in the default ranking names (4 cells) | |
| むずかしい | Hard | | | |
| マニアック | Maniac | | needs a memory pack | |
| ばらばらこま | Loose Pieces | | | |
| くっつきこま | Joined Pieces | | | |
| はじめから | New Game / New | | New in the editor: a new puzzle, not a game | |
| つづける / つづき | Continue | | | |
| やめる | Quit | | | |
| もういちど | Retry | | | |
| パーフェクト | PERFECT! | | | |
| ランキング | Rankings / Ranking | | | |
| ロード | Load / Loaded | | | |
| セーブ | Save / Saved | | | |
| ステージ | stage | | | |
| パスワード | Password | | | |

## Decisions from earlier batches
- 勝戦回数 (games needed to win a match) = "First to" + the number. タイム = Timer: Fast, Normal, Slow, Off (the game's order).
- くみたて = Editor. じょうけん = Goal ("Set Goal"). 10問正解 = 10 Solved!
- つぎのめん = Next Board: Same Game deals random boards, so it has no numbered stages; "stage" (ステージ) is the editor's
  slot. The demo ticker holds 224 px (about 42 letters), a ranking cell row 4 letters without digits.
- "Few Left" in the ranking of pieces left: deliberate, it tells that fewer is better; the row count has no room for "Top
  Five" and "Left" beside the game's name.
- 2.03 ひとりで / みんなで / じっくりさめがめ: "Play it ..." three times stands for the repeated さめがめ, which is too wide.
- Default ranking names spell a sentence over five rows of 4 cells, as in Japanese: "Easy Same Game Top Five".
  マニアック splits one word over two rows like the original's すぺしゃ/るだよー: "Spec" / "ial!", then "The Top Five" and
  "Very Few Left".
- Settled after several reviews, don't raise again: "Choose Sound!" (option.head), "new star" (2.02), plain "Score" on the
  puzzle board (board.score).
