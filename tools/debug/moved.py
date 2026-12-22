"""On-screen proof of the pointer writer: every scene looks the same when all LZ blocks and strings have moved.

    python -X utf8 tools/debug/moved.py [--jobs 3] [--reuse]

Tours the original ROM and the two test ROMs of `tools/rebuild.py --moved` (at the same time, --jobs emulators each) and
compares each scene's shot pixel by pixel. The original's shots are kept until the warp scripts change. --reuse compares the shots of the last tours again. Run it in the
background: the emulator slots are shared. Needs Pillow. Exit 1 on a missing scene or a different shot.
"""
import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops

import tour

SCRIPTS = ("scenes.tsv", "scenes.lua", "warp.lua", "tour.py")
OUT = "work/qa/moved"
ROMS = {"orig": "rom/Same Game (Japan).sfc", "moved1": f"{OUT}/moved1.sfc", "moved2": f"{OUT}/moved2.sfc"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--reuse", action="store_true")
    a = ap.parse_args()
    bad = 0
    if not a.reuse:
        subprocess.run(tour.PY + ["tools/rebuild.py", "--moved", OUT], cwd=tour.ROOT, check=True)
        # The original's shots depend only on the scripts that take them: tour it again only when those change.
        stamp = tour.ROOT / OUT / "orig.sha1"
        now = hashlib.sha1(b"".join((tour.ROOT / "tools/debug" / f).read_bytes() for f in SCRIPTS)).hexdigest()
        keep = stamp.exists() and stamp.read_text() == now
        if keep:
            print("orig: shots of an earlier run")
        else:
            stamp.unlink(missing_ok=True)
        runs = [(k, subprocess.Popen(tour.PY + ["tools/debug/tour.py", "--rom", rom, "--out", f"{OUT}/{k}", "--jobs",
                                                str(a.jobs)], cwd=tour.ROOT, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace"))
                for k, rom in ROMS.items() if not (keep and k == "orig")]
        for k, p in runs:
            out = p.communicate()[0].rstrip()
            print(f"{k} (exit {p.returncode}): " + out[out.rfind("\n", 0, out.find("scenes ok")) + 1:], flush=True)
            bad += p.returncode != 0
            if k == "orig" and not p.returncode:
                stamp.write_text(now)
    names = [r[0] for r in tour.scenes()]
    for k in list(ROMS)[1:]:
        for n in names:
            pair = [tour.ROOT / OUT / x / f"{n}.png" for x in ("orig", k)]
            if not all(p.exists() for p in pair):
                print(f"{k} {n}: no shot")
                bad += 1
                continue
            one, two = (Image.open(p).convert("RGB") for p in pair)
            box = ImageChops.difference(one, two).getbbox() if one.size == two.size else "size"
            if box:
                print(f"{k} {n}: differs in {box}")
                bad += 1
    print("moved check:", f"{bad} problems" if bad else f"OK, {len(names)} scenes the same in both ROMs")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
