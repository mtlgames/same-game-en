Same Game - English translation patch v{VERSION}
================================================================

Unofficial English fan translation of Same Game (Super Famicom, Hudson Soft, 1996).

This zip holds only the patch (Same_Game_EN_v{VERSION}.bps) and this README. It
contains no game data. You need your own dump of the Japanese cartridge. Do not ask
for, or share, patched ROMs.


Base ROM (apply the patch to exactly this file, without a copier header)
------------------------------------------------------------------------
  No-Intro name: Same Game (Japan).sfc
  {BASE}
  MD5 35a61b2ec6e63d16799c09e1957fcdb4

Patched result
--------------
  {PATCHED}


How to patch
------------
The patch is BPS. Use Floating IPS (Flips), beat, or the web patcher at
https://www.marcrobledo.com/RomPatcher.js/ : pick the Japanese ROM and the .bps file,
then save the result as a .sfc file. A wrong base ROM is refused by the patcher (BPS
checks the CRC32).


Playing
-------
Tested in MesenCE (build qa-3, based on Mesen 2) only, not on a real console.
Start from a cold boot: savestates made with the Japanese game or another version of
the patch carry old text and graphics.


Translation status
------------------
  Puzzle mode, puzzle editor and demo messages      Translated
  Menus, options, rules, pause windows, rankings    Translated
  Graphics with text (headings, buttons, cards,
  wallpapers, error screens)                        Translated
  Name entry                                        Latin letters (kana keyboard redrawn)
  Default ranking names                             Translated
  Staff roll                                        Translated
  Title logo                                        The two large kanji stay (no official
                                                    English logo); SAME / GAME is added


Known issues
------------
  - Names in a battery save of the Japanese game show as other letters: the name
    keyboard now holds Latin letters. Scores and solved puzzles are not affected.
  - Memory packs with extra pieces and puzzles were not tested; any lettering they
    carry stays Japanese.
  Report bugs (a savestate helps most): https://github.com/mtlgames/same-game-en/issues


Credits
-------
  Translation, hacking and tools: minhnhattonthat
  Lettering of some headings: Fredoka, (c) 2016 The Fredoka Project Authors,
  SIL Open Font License 1.1 (https://openfontlicense.org)
  The translation was made with extensive AI assistance (Claude by Anthropic).
  Corrections are very welcome.

Same Game is (c) Hudson Soft. This is an unofficial fan project, not affiliated with
them.
