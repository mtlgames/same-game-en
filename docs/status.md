# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (not started). Last build: unmodified copy of the ROM (2026-12-22).
- **Done:**
  - Phase 0, setup (2026-12-22): repo wired, MesenCE qa-3, asar 1.91 and Flips 198 in `tools/`; `emu.py --selfcheck`
    passes on the original ROM; the Claude Code guard blocked the canary in session; keyboard input works in the Mesen
    GUI (D = Start took the title to the mode menu).
- **Next:** phase 1: earlier patches and docs, header, compression, text encoding, pointer tables, control codes,
  graphics-text survey into `docs/re/`.
- **Seen so far (cold boot, no analysis yet):**
  - Header: HiROM + FastROM, 1 MiB, 8 KiB battery SRAM, checksum valid, internal title `Same Game Tsume Game`.
  - Title from about frame 250: logo 鮫亀 with small さめ / がめ kana, PUSH START and a copyright line. Left alone, it
    starts a demo at about frame 2300, with a status line in Japanese at the bottom.
  - Route `tools/routes/boot.txt`: title, mode menu (モードをえらんでね: さめがめ, うらがめ, つめがめ, ランキング,
    オプション), level select (レベルをえらんでね, three characters with labelled buttons), piece select
    (こまをえらんでね, one name label), then black: the route ends about there, so what follows is unseen.
  - The menu lettering looks drawn as graphics (outlined, coloured). Not proven yet.
- **Emulator runs can queue:** the slots are shared with the other projects on this machine (10 at once). Put many
  shots or probes into one run, and start long runs in the background.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
