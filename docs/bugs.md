# Bugs

From playtests and players, newest last. Tick when fixed (`fixed in <build sha1>`) or ruled (`waived: reason`).

## 2026-12-23 playtests on the release candidate (build 663e7ec6)

Five sessions, turn by turn (`docs/playtester-brief.md`): Same Game, Ura Game against the computer, Ura Game with a second
controller, Tsume Game with passwords, puzzle editor with saving.

- [x] Ura Game, seesaw after a round: a yellow "A" of our wallpaper filled the gap of the heading, "1 WIN A MATCH" -
  fixed in 93d87f51: that RA moved 16 px left (`gfx.WALLS`); new tour scene `ura_match_end`, a real match, shows the heading
- [x] Tsume Game: the last word of a long praise line stands only about 20 frames before the fade - waived: the original
  leaves its own long lines about as long, and the text can be read while it types out
