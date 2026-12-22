"""Quick tour: many warp scenes per emulator (a savestate from before the first screen restarts each one), then a sheet.

    python -X utf8 tools/debug/tour.py [NAME ...] [--rom build/samegame_en.sfc] [--out work/qa/tour] [--jobs 5] [--sav S.srm] [--list]

No NAME = every scene of tools/debug/scenes.tsv. OUT/<scene>.png is the proof shot, OUT/sheet*.png the contact sheets.
Exit 1 unless every scene did all its steps, shows the mode byte of scenes.tsv and still runs its own screen's loop.
For savestates and one cold boot per scene use scene_states.py regen (docs/re/modes.md).
"""
import argparse
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]


def scenes():
    """[(name, mode, frames)] of scenes.tsv, in order."""
    out = []
    for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if line:
            name, flag, frames = line.split()
            out.append((name, int(flag.split("=")[1], 16), int(frames)))
    return out


def split(rows, jobs):
    """Rows in `jobs` groups of about equal length in frames."""
    groups = [[0, []] for _ in range(min(jobs, len(rows)))]
    for r in sorted(rows, key=lambda r: -r[2]):
        g = min(groups, key=lambda g: g[0])
        g[0] += r[2]
        g[1].append(r)
    return [g[1] for g in groups]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--rom", default="build/samegame_en.sfc")
    ap.add_argument("--out", default="work/qa/tour")
    ap.add_argument("--jobs", type=int, default=5)
    ap.add_argument("--sav", help="battery save to boot with (tools/debug/save.py cases)")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--dump", action="store_true", help="also OUT/<scene>.vram.bin, .pal.bin, .oam.bin, .ppu.txt")
    a = ap.parse_args()
    rows = scenes()
    if a.list:
        print(*(r[0] for r in rows), sep="\n")
        return 0
    unknown = set(a.names) - {r[0] for r in rows}
    if unknown:
        sys.exit("not in scenes.tsv: " + " ".join(sorted(unknown)))
    rows = [r for r in rows if not a.names or r[0] in a.names]
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)

    def run(job):
        i, part = job
        d = out / f"_run{i}"
        shutil.rmtree(d, ignore_errors=True)  # a run dir of this script: shots of an older build must not count
        t = time.time()
        r = subprocess.run(PY + [f"{SKILL}/scripts/emu.py", a.rom, "--out", str(d), "--script", "tools/debug/warp.lua",
                                 "--var", f"MULTI='{','.join(x[0] for x in part)}'", "--frames", "999999",
                                 *(["--sav", a.sav] if a.sav else []), *(["--var", "DUMP=1"] if a.dump else [])],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        log = (d / "log.txt").read_text(encoding="utf-8") if (d / "log.txt").exists() else ""
        got = {ln.split()[1]: ln for ln in log.splitlines() if ln.startswith("MULTI ")}
        miss = []
        for name, mode, _ in part:
            ln = got.get(name)
            if not ln:
                miss.append(f"{name}: not reached (emu exit {r.returncode}) {(r.stdout + r.stderr).strip()[-200:]}")
            elif f"mode {mode:02X} " not in ln or "proof true" not in ln or not ln.endswith("steps done"):
                miss.append(ln[6:])
            if (d / f"{name}.png").exists():
                shutil.copy(d / f"{name}.png", out / f"{name}.png")
            for f in d.glob(f"{name}.*.*") if a.dump else ():
                shutil.copy(f, out / f.name)
        print(f"job {i}: {len(part)} scenes, {time.time() - t:.0f} s", flush=True)
        return miss

    for name, _, _ in rows:
        (out / f"{name}.png").unlink(missing_ok=True)
    with ThreadPoolExecutor(a.jobs) as ex:
        misses = [m for ms in ex.map(run, enumerate(split(rows, a.jobs))) for m in ms]
    shots = [str(out / f"{n}.png") for n, _, _ in rows if (out / f"{n}.png").exists()]
    if shots:
        subprocess.run(PY + [f"{SKILL}/scripts/sheet.py", *shots, "--cols", "5", "--div", "1", "--max", "20",
                             "--out", str(out / "sheet.png")], cwd=ROOT, check=True)
    print(f"{len(rows) - len(misses)}/{len(rows)} scenes ok", *("MISS " + m for m in misses), sep="\n")
    return 1 if misses else 0


if __name__ == "__main__":
    sys.exit(main())
