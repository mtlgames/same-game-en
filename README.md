# Same Game English translation

Unofficial English fan translation of **Same Game** (Super Famicom, Hudson Soft, 1996): the source text and tools
that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Messages: puzzle mode, puzzle editor, title demo | Translated |
| Menus, options, versus rules, pause windows, rankings | Translated |
| Graphics with text: headings, buttons, puzzle cards, wallpapers, error screens | Translated |
| Name entry | Translated (the kana keyboard now has Latin letters) |
| Default ranking names, staff roll | Translated |
| Title logo | The two large kanji stay in Japanese (no official English logo); SAME / GAME is added beside them |

Known issues: names in a battery save of the Japanese game show as other letters (scores and solved puzzles are not
affected); memory packs with extra pieces and puzzles are untested, and any lettering they carry stays Japanese. See
[Issues](../../issues).

## Base ROM

Apply the patch to `Same Game (Japan).sfc` (No-Intro name), 1,048,576 bytes, no copier header:

| Hash | Value |
|---|---|
| CRC32 | `133E1C5B` |
| MD5 | `35a61b2ec6e63d16799c09e1957fcdb4` |
| SHA-1 | `a6ad0f89c3e75327d70aa0f0239c7b06f151e0a4` |

The patch is BPS (Flips, beat or RomPatcher.js); the patched ROM's size and hashes are in the release README. Tested in
MesenCE (build qa-3) only, not on a real console. Start from a cold boot, not from an old savestate.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/same-game-en
cd same-game-en
# copy your dump to: rom/Same Game (Japan).sfc
#   (1,048,576 bytes, SHA-1 a6ad0f89c3e75327d70aa0f0239c7b06f151e0a4; the build refuses any other dump, see rom.sha1)
python -X utf8 build.py                                # -> build/samegame_en.sfc
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Hudson Soft's and is included only so
the translation can be checked against it. Same Game is (c) Hudson Soft; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
