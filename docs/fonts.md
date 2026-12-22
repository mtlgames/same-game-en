# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `font/message.txt` | drawn for this project (2026-12-23) | MIT, same as the repo | yes | message engine: proportional, capitals 10 px, small letters 7 px, 1 px strokes | - |
| `font/title.txt`, `font/narrow.txt` | drawn for this project (2026-12-23) | MIT, same as the repo | yes | headings, menu items, rankings, name-entry cells; narrow "Normal" and the END and space keys | - |
| `font/big.txt`, `font/huge.txt`, `font/round.txt` | Fredoka, `font/src/Fredoka.ttf` (Google Fonts, copyright 2016 The Fredoka Project Authors), rendered with `tools/letters.py make` at 27, 40 and 24 px, bold; round at width 88 | SIL OFL 1.1, text in `font/src/Fredoka-OFL.txt` | yes: OFL allows embedding and modified versions under the same licence; no reserved font name | big: Password heading; huge: PERFECT! after puzzle 50; round: No More Moves! and wallpaper letters | rendered to 1-bit sheets |
| `font/arch.txt` | the same Fredoka, PERFECT! set on an arc | SIL OFL 1.1 | yes | Same Game, board cleared | letters turned along the arc, 1-bit |

The three groups of sheets made from Fredoka stay under the OFL; the rest of the repo is MIT.
