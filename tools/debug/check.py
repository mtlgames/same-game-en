"""Phase-2 check: every screen, string and edited save is reachable from a cold boot, with no user save.

    python -X utf8 tools/debug/check.py [--rom build/samegame_en.sfc] [--jobs 10] [--resume]

1. tools/debug/save.py cases: edited saves from a save the game writes itself.
2. scene_states.py regen: one cold boot per scene of scenes.tsv -> work/states/<scene>.mss + .png; the edited saves boot,
   open the ranking screen, and must still carry their marker (the game wipes a save it rejects).
3. tools/debug/strings.py: every message string in the game's own box.
4. Every survey row of docs/re/graphics.md names scenes that exist in scenes.tsv.
Steps 2 and 3 run side by side. --resume keeps states that are newer than the ROM and the scene list (a killed run).
Exit 0 only when all pass. For a quick look at some scenes use tour.py instead.
"""
import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))

PY = [sys.executable, "-X", "utf8"]
DEBUG = ROOT / "tools/debug"
STATES = ROOT / "work/states"
RANKING = "400 -;4 start;200 -;6 down;40 -;6 down;40 -;6 down;40 -;4 start;260 -"  # title > mode menu > ランキング


def scene_names():
    return [ln.split()[0] for ln in (DEBUG / "scenes.tsv").read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#")]


def survey():
    """{row number: [scene names]} from the survey table's last column."""
    rows = {}
    for ln in (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\| (\d+) \|", ln)
        if m:
            rows[int(m[1])] = re.findall(r"`(\w+)`", ln.rstrip().rstrip("|").rsplit("|", 1)[1])
    return rows


def problems():
    """What is wrong with the lists themselves; needs no ROM."""
    names = scene_names()
    lua = (DEBUG / "scenes.lua").read_text(encoding="utf-8")
    body = lua[lua.index("\nSCENES = {"):]
    defined = set(re.findall(r"(?:^  |, )(\w+) = (?:\{|\w+\()", body, re.M))
    for n in sorted(set(names) - defined):
        yield f"{n}: in scenes.tsv, not in scenes.lua"
    for n in sorted(defined - set(names) - {"at", "ram", "steps"}):  # fields of a scene, not scenes
        yield f"{n}: in scenes.lua, not in scenes.tsv"
    if len(set(names)) != len(names):
        yield "a scene is listed twice in scenes.tsv"
    rows = survey()
    if sorted(rows) != list(range(1, len(rows) + 1)) or not rows:
        yield "graphics.md: survey rows are not numbered 1..n"
    for r, scenes in rows.items():
        if not scenes:
            yield f"graphics.md row {r}: no scene"
        for s in set(scenes) - set(names):
            yield f"graphics.md row {r}: unknown scene {s}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="build/samegame_en.sfc")
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    bad = list(problems())
    if bad:
        print(*bad, sep="\n")
        return 1
    from skill import SKILL
    if not (ROOT / a.rom).is_file():
        subprocess.run(PY + ["build.py"], cwd=ROOT, check=True)
    subprocess.run(PY + ["tools/debug/save.py", "cases", "--rom", a.rom], cwd=ROOT, check=True)
    if a.resume:  # scene_states.py only compares states with the ROM: a changed scene list needs them again too
        newest = max((DEBUG / f).stat().st_mtime for f in ("scenes.lua", "scenes.tsv", "warp.lua"))
        for s in STATES.glob("*.mss"):
            if s.stat().st_mtime < newest:
                s.unlink()
    regen = PY + [f"{SKILL}/scripts/scene_states.py", "regen", "tools/debug/scenes.tsv", "--rom", a.rom,
                  "--warp", "tools/debug/warp.lua", "--out", "work/states", "--jobs", str(a.jobs),
                  "--sav-cases", "work/saves/stress_*.srm", "--sav-route", RANKING, "--sav-flag", "30600F=A5"]
    runs = {"scenes": regen + (["--resume"] if a.resume else []),
            "strings": PY + ["tools/debug/strings.py", "--rom", a.rom, "--jobs", "3"]}
    t, procs, failed = time.time(), {}, False
    for name, cmd in runs.items():
        log = open(ROOT / f"work/qa/debug_{name}.log", "w", encoding="utf-8")
        procs[name] = subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    for name, p in procs.items():
        rc = p.wait()
        lines = (ROOT / f"work/qa/debug_{name}.log").read_text(encoding="utf-8", errors="replace").splitlines()
        keep = [ln for ln in lines if ln.startswith("MISS") or re.match(r"\d+/\d+ ", ln)] or lines[-5:]
        print(f"{name}: exit {rc} after {time.time() - t:.0f} s", *keep, sep="\n  ", flush=True)
        failed |= rc != 0
    print("debug tool:", "FAILED" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
