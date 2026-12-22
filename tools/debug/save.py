"""Battery-save editor: writes test saves the game accepts (layout: docs/re/save.md).

    python -X utf8 tools/debug/save.py cases [--rom build/samegame_en.sfc] [--out work/saves]
    python -X utf8 tools/debug/save.py show FILE.srm
    python -X utf8 tools/debug/save.py edit BASE.srm OUT.srm [--name 1,2,3,4] [--score 999999] [--progress 49] [--stages 10]

`cases` writes one save per case below, each from a save the game itself wrote (a cold boot; kept as OUT/base.srm).
The game wipes a save whose ranking tables are out of order or whose progress is 50 or more, and it clears $30:6001-600F
when it does, so every edited save carries MARK there: still set after boot = the game accepted the save.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))

SIZE = 0x2000
SIGNATURE = (0x10, b"Same Game By HUDSON SOFT ver 1.0")
RANKS = 0x30          # 8 tables x 5 x [score, 32 bits][4 name cells]: points easy-maniac, then pieces left easy-maniac
STAGE_SIGNATURE = 0x170
STAGES, STAGE0, STAGE_STEP, STAGE_LEN = 0x190, 0x220, 0x200, 0x186  # count (0-10), first stage, distance, length
RESUME_SUM, RESUME, RESUME_LEN = 0x1620, 0x1622, 0x495  # checksum, さめがめ game in progress (first byte 1 = valid)
PROGRESS = 0x1AB7     # 16 puzzle sets: puzzles solved (0-49)
MARK_AT, MARK = 0x0F, 0xA5
CASES = {
    # 999999: the ranking has room for 6 digits, a 7th draws a wrong tile in the original too
    # 0x17 = W, the widest letter of the English alphabet (tbl/cells_en.tbl)
    "stress_names": dict(name=[0x17] * 4, score=999999, progress=49, stages=10),
    "stress_low": dict(name=[0, 0, 0, 0], score=0, progress=0, stages=0),
    "stress_one": dict(name=[1, 0, 0, 0], score=1, progress=1, stages=1),
}


def problems(d):
    """Why the game would wipe this save (its own boot checks, $80:D580); empty = accepted."""
    out = []
    if len(d) != SIZE:
        return [f"size {len(d)}, not {SIZE}"]
    if d[0]:
        out.append("write-in-progress flag $30:6000 is set")
    if d[SIGNATURE[0]:SIGNATURE[0] + 32] != SIGNATURE[1]:
        out.append("signature at $30:6010")
    for t in range(8):
        s = [score(d, t, i) for i in range(5)]
        if s != sorted(s, reverse=t < 4):
            out.append(f"ranking table {t} not in order: {s}")
    if any(p >= 50 for p in d[PROGRESS:PROGRESS + 16]):
        out.append("puzzle progress of 50 or more")
    return out


def score(d, table, row):
    o = RANKS + table * 40 + row * 8
    return int.from_bytes(d[o:o + 4], "little")


def edit(base, name=None, score=None, progress=None, stages=None):
    d = bytearray(base)
    for t in range(8):
        for i in range(5):
            o = RANKS + t * 40 + i * 8
            if name is not None:
                d[o + 4:o + 8] = bytes(name)
            if score is not None:
                # the screen has room for 180 pieces at most, so the "pieces left" tables get a capped value
                value = score if t < 4 else min(score, 180)
                d[o:o + 4] = value.to_bytes(4, "little")
    if progress is not None:
        d[PROGRESS:PROGRESS + 16] = bytes([progress] * 16)
    if stages is not None:
        d[STAGES] = stages
    if d[RESUME] == 1:
        d[RESUME_SUM:RESUME_SUM + 2] = (sum(d[RESUME:RESUME + RESUME_LEN]) & 0xFFFF).to_bytes(2, "little")
    d[MARK_AT] = MARK
    bad = problems(d)
    if bad:
        raise ValueError("the game would wipe this save: " + "; ".join(bad))
    return bytes(d)


def game_written(rom, out):
    """A save the game wrote on a cold boot."""
    from skill import SKILL
    run = out / "_base"
    shutil.rmtree(run, ignore_errors=True)
    subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/emu.py", rom, "--out", str(run), "--frames", "300"],
                   cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    data = next(run.glob("*.srm")).read_bytes()
    if problems(data):
        raise ValueError(f"the game's own save fails: {problems(data)}")
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("cases")
    c.add_argument("--rom", default="build/samegame_en.sfc")
    c.add_argument("--out", default="work/saves")
    s = sub.add_parser("show")
    s.add_argument("file")
    e = sub.add_parser("edit")
    e.add_argument("base")
    e.add_argument("outfile")
    e.add_argument("--name", type=lambda v: [int(x) for x in v.split(",")], help="4 name cells (docs/re/text.md)")
    for k in ("score", "progress", "stages"):
        e.add_argument("--" + k, type=int)
    a = ap.parse_args()
    if a.cmd == "show":
        d = Path(a.file).read_bytes()
        for t in range(8):
            print("points" if t < 4 else "left  ", t % 4,
                  [(score(d, t, i), list(d[RANKS + t * 40 + i * 8 + 4:RANKS + t * 40 + i * 8 + 8])) for i in range(5)])
        print("progress", list(d[PROGRESS:PROGRESS + 16]), "own stages", d[STAGES], "resume", d[RESUME] == 1)
        print("problems:", problems(d) or "none")
        return
    if a.cmd == "edit":
        Path(a.outfile).write_bytes(edit(Path(a.base).read_bytes(), a.name, a.score, a.progress, a.stages))
        return
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    base = game_written(a.rom, out)
    (out / "base.srm").write_bytes(base)
    for name, args in CASES.items():
        (out / f"{name}.srm").write_bytes(edit(base, **args))
        print(f"{a.out}/{name}.srm", args)


if __name__ == "__main__":
    main()
