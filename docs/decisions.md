# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 are the owner's standing answers, injected into the unattended run (2026-12-22), except where marked as the
skill's default.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-22 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-22 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-22 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-22 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms, engine work first; abbreviate only as a flagged last resort. |
| D5 | 2026-12-22 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the original Japanese logo only if it has no official English version. |
| D6 | 2026-12-22 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint. |
| D7 | 2026-12-22 | Existing saves, memory cards, savestates | the user's, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-22 | Review agent for independent reviews | claude, codex, opencode, antigravity | `claude:claude-opus-5-6:high`, through the skill's `scripts/review_agent.py`. Set by the harness prompt, which wins over this file. |
| D9 | 2026-12-22 | Git identity, publishing | - | Identity already set: don't change it. Commit and push to main; never run `gh release create` or change the repo's visibility. The run ends at a built and verified release zip. Publishing part replaced by D16. |
| D10 | 2026-12-23 | Message font (agent, pre-approved by D6) | fixed 8 px; proportional | Proportional, own font: a puzzle panel line is 72 px, 9 fixed letters but 12-13 proportional ones, which avoids abbreviations (D4). |
| D11 | 2026-12-23 | Name-entry alphabet (agent, pre-approved by D6) | capitals and digits; capitals and small letters | A-Z, a-z, `. ! ? - & ♥`, space, END in the 16x16 cells, 4 letters a name (`tbl/cells_en.tbl`). No digits, like the original keyboard. Names stay 4 cells: the save format holds 4 bytes. |
| D12 | 2026-12-23 | Mode names (agent, pre-approved by D6) | translate (Reverse Game, Puzzle Game); romanize | "Same Game", "Ura Game", "Tsume Game": the original's own wallpapers spell them SAME GAME, URA GAME, TSUME GAME, so they are its official English names (D2). |
| D13 | 2026-12-23 | Title logo (agent, by D5) | redraw the kanji; keep them | The kanji 鮫亀 stay: no official English logo. The red さめ / がめ boxes became SAME / GAME, so the title can be read. |
| D14 | 2026-12-23 | Wallpaper letters 鮫 亀 うらがめ つめがめ (agent, by D5) | leave as pattern; redraw | Redrawn as SA/ME GA/ME, U RA GA ME, TSU GA ME in the same colours: D5 asks for all graphics text. |
| D15 | 2026-12-23 | Default ranking names (agent, pre-approved by D6) | leave kana; new names | A sentence over five rows like the original ("Easy Same Game Top Five"), 4 letters a row. "Fair" stands for Normal, which has 6 letters. |
| D16 | 2026-12-24 | Publish v1.0 | - | The owner opened a human QA session, filed no reports, and said to publish and clean up. Repo public, release v1.0 on GitHub, then `tools/clean.py --yes`. |
