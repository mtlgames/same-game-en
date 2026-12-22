# Synopsis

No story: a puzzle game. Clear groups of two or more touching pieces of one kind. This file maps the text to one chapter,
in the order a player meets it, for the story pass (`tools/batches.py chapters`).

## Whole game
scripts: graphics.json messages.json ranking.json staff.json

- **Voice:** the host is a cheerful girl (feminine わよ / のよ / ね, drawn-out で〜す). She opens Tsume Game, cheers, teases
  and sulks between puzzles (0.12-0.20, 0.23-0.25), sets the goals (0.00-0.11) and speaks the demo ticker (2.xx).
- **Neutral voice:** menus, the puzzle editor (1.xx), the hardware errors (err.*).
- **Order in play:** title, menu, options; Same Game: level, pieces, board, end, name entry, rankings; Ura Game (versus):
  players, rules, match, again; Tsume Game: menu, 50 puzzles with a card every 10, password, staff roll after the last
  one; editor.
- `ranking.*`: default names. The five rows of a table read as one sentence, 4 letters a row ("Easy / Same / Game / Top /
  Five"); no real people.
- `wall.*`: single letters of the wallpaper, SAME, GAME, URA GAME, TSUME GAME.
- Messages marked `never_shown` are in the ROM, but no code shows them.
