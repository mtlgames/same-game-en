"""Show every message string in the game's own box (tools/debug/strview.lua) and make contact sheets.

    python -X utf8 tools/debug/strings.py [--rom build/samegame_en.sfc] [--out work/qa/strings] [--ids 0:3,7-9] [--jobs 5]

Exit 1 unless every string asked for was drawn (reached its end, its button wait or its menu) and has a shot.
"""
import argparse
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
GROUPS = {0: 32, 1: 14, 2: 4}  # strings per group (docs/re/text.md)


def parse(spec):
    """"0:3,7-9;1:0-13" -> [(group, id)...]; empty = all."""
    if not spec:
        return [(g, i) for g, n in GROUPS.items() for i in range(n)]
    out = []
    for part in spec.split(";"):
        g, _, ids = part.partition(":")
        for r in ids.split(","):
            a, _, b = r.partition("-")
            out += [(int(g), i) for i in range(int(a), int(b or a) + 1)]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="build/samegame_en.sfc")
    ap.add_argument("--out", default="work/qa/strings")
    ap.add_argument("--ids", default="")
    ap.add_argument("--jobs", type=int, default=5)
    a = ap.parse_args()
    want = parse(a.ids)
    out = Path(a.out)
    blocks = []
    for g in GROUPS:
        ids = [i for gg, i in want if gg == g]
        size = max(1, -(-len(want) // a.jobs))
        blocks += [(g, ids[k:k + size]) for k in range(0, len(ids), size)]

    def run(b):
        g, ids = b
        d = out / f"g{g}_{ids[0]:02d}"
        for old in d.glob("s*.png"):
            old.unlink()
        t = time.time()
        r = subprocess.run(PY + [f"{SKILL}/scripts/emu.py", a.rom, "--out", str(d), "--script", "tools/debug/strview.lua",
                                 "--var", f"GROUP={g}", "--var", f"IDS='{','.join(map(str, ids))}'", "--frames", "99999"],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        log = (d / "log.txt").read_text(encoding="utf-8") if (d / "log.txt").exists() else ""
        ok = {tuple(map(int, ln.split()[1:3])) for ln in log.splitlines()
              if ln.startswith("STRING") and ln.split()[-1] in ("end", "wait", "menu")}
        print(f"group {g} ids {ids[0]}-{ids[-1]}: exit {r.returncode}, {len(ok)}/{len(ids)} drawn, {time.time() - t:.0f} s",
              flush=True)
        shots = {k: d / f"s{k[0]}_{k[1]:02d}.png" for k in ok}
        return {k: str(p) for k, p in shots.items() if p.exists()}

    done = {}  # (group, id) -> this run's shot; other folders may hold shots of older runs
    with ThreadPoolExecutor(a.jobs) as ex:
        for r in ex.map(run, blocks):
            done.update(r)
    shots = [done[k] for k in want if k in done]
    if shots:
        subprocess.run(PY + [f"{SKILL}/scripts/sheet.py", *shots, "--cols", "4", "--div", "1", "--max", "16",
                             "--out", str(out / "sheet.png")], cwd=ROOT, check=True)
    missing = [k for k in want if k not in done]
    print(f"{len(want) - len(missing)}/{len(want)} strings shown", *(f"MISS {g}:{i}" for g, i in missing), sep="\n")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
