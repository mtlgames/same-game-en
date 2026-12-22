"""Phase-5 check: English text goes through the message engine pixel by pixel as planned, and every box is measured.

    python -X utf8 tools/marker_check.py [--jobs 3]

1. Builds two test ROMs: the marker build (every string "[id] The quick brown fox..." at full width) and a torture build
   (every printable character, double spaces, the most lines each box holds).
2. Boots both (tools/debug/strings.py), one shot and one dump of the text layer per string, and compares every pixel of
   ink and shadow with what tools/layout.py and tools/msgfont.py say. Shots and sheets: work/qa/marker, work/qa/torture.
3. Runs the lint of the messages (layout.problems) and the skill's boxes.py over all text groups with docs/boxes.tsv.
Exit 0 only when all of it holds.
"""
import argparse
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]

import build  # noqa: E402
import gametext  # noqa: E402
import layout  # noqa: E402
import msgfont  # noqa: E402
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
SHOTS = ROOT / "work" / "qa" / "shots"
NEW = ROOT / "work" / "qa" / "box_new"  # shots of the running check; they replace those in SHOTS when all runs are done
BOX_SHOTS = [("box_goal.png", "marker", 0, 11), ("box_puzzle.png", "marker", 0, 24), ("box_editor.png", "marker", 1, 1),
             ("box_demo.png", "marker", 2, 0)]
SCENE_SHOTS = [("staff_roll", 1450, "box_staff.png"), ("rank_easy", 0, "box_ranking.png")]
SHOT_NAMES = [s[0] for s in BOX_SHOTS] + [s[2] for s in SCENE_SHOTS]
NUMBERS = {"{num2}": "45", "{num5}": "12345"}  # strview.lua prints 12345
ALL = "".join(map(chr, range(0x20, 0x7F))).translate({ord("{"): None, ord("}"): None}) + "  " + msgfont.EXTRA + "  "


def torture_script():
    """Strings with a menu keep its items; the others get as many lines as their box holds."""
    script = build.marker_script()
    used = 0
    for e in script["messages"]:
        jp, box = e["jp"], e["box"] if e["box"] in layout.LINES else "puzzle"
        room = layout.widths()[box]
        rows = jp.removesuffix("{nl}").split("{nl}")
        end = "{nl}"
        if "{menu}" not in jp:
            rows = [r for r in rows if r] + [""] * layout.LINES[box]
            rows = rows[:layout.LINES[box]]
            end = "{stay}{nl}" if "{stay}" in jp else "{nl}"
        out = []
        for n, row in enumerate(rows, 1):
            head = "".join(re.findall(r"\{(?:instant|item)\}", row))
            if "{menu}" not in jp:
                head += {2: "{pal4}", 3: "{pal0}"}.get(n, "")
            text = " " if "{item}" in row else ""
            limit = layout.WAIT_X if n == len(rows) and layout.waits(jp) else room
            while layout.ends(layout.lines(head + text + ALL[used % len(ALL)])[0]) <= limit:
                text += ALL[used % len(ALL)]
                used += 1
            out.append(head + text + ("{menu}{stay}" if "{menu}" in row else ""))
        e["en"] = "{nl}".join(out) + end
    return script


def expected(text):
    """({(x, y) of ink}, {(x, y) of shadow}) from the text's first pixel."""
    cells, widths = msgfont.pack()
    ink, shadow = set(), set()
    for n, parts in enumerate(layout.lines(text)):
        for col, s in parts:
            for code, number in NUMBERS.items():
                s = s.replace(code, number)
            x = col * 8
            for c in s:
                g = msgfont.code(c) - msgfont.FIRST
                for y in range(16):
                    for dx in range(8):
                        if cells[g * 16 + y] >> (7 - dx) & 1:
                            ink.add((x + dx, n * 16 + y))
                            if y < 15:
                                shadow.add((x + dx + 1, n * 16 + y + 1))
                x += widths[g]
    return ink, shadow


def drawn(dump):
    """The same two sets from a dump of strview.lua: only tiles of the 64 slots count, as the box and marks have others."""
    x0, y0, tilemap, tiles = dump[0], dump[1], dump[2:0x802], dump[0x802:]
    ink, shadow = set(), set()
    for row in range(32 - y0):
        for col in range(32):
            at = 2 * ((row + y0) * 32 + (col + x0) % 32)
            tile = (tilemap[at] | tilemap[at + 1] << 8) & 0x3FF
            if not 0x100 <= tile < 0x180:
                continue
            for y in range(8):
                for plane, out in ((0, ink), (1, shadow)):
                    byte = tiles[(tile - 0x100) * 16 + y * 2 + plane]
                    out.update((col * 8 + x, row * 8 + y) for x in range(8) if byte >> (7 - x) & 1)
    return ink, shadow


def compare(script, folder):
    for e in script["messages"]:
        group, index = e["id"].split(".")
        found = list((ROOT / folder).glob(f"g{group}_*/s{group}_{index}.vram"))
        if len(found) != 1:
            yield f"{folder} {e['id']}: {len(found)} dumps, want 1"
            continue
        want, got = expected(gametext.message(e)), drawn(found[0].read_bytes())
        for name, a, b in zip(("ink", "shadow"), want, got):
            if a != b:
                yield (f"{folder} {e['id']}: {name}: {len(a - b)} px missing {sorted(a - b)[:3]}, "
                       f"{len(b - a)} px too many {sorted(b - a)[:3]}")


def run(name, rom, script, jobs):
    out = f"work/qa/{name}"
    for old in [*(ROOT / out).glob("g*/s*.vram"), *(ROOT / out).glob("g*/s*.png")]:
        old.unlink()  # this check's own output: another --jobs puts the strings in other folders
    r = subprocess.run(PY + ["tools/debug/strings.py", "--rom", str(rom), "--out", out, "--jobs", str(jobs)],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        return [f"{name}: strings.py exit {r.returncode}: {(r.stdout + r.stderr).strip()[-400:]}"]
    return list(compare(script, out))


def scene_shot(rom, scene, frames, shot):
    """`shot` of a debug scene, `frames` after the boot (0 = when the scene has settled)."""
    out = ROOT / "work/qa/box_scenes" / scene
    until = ["--var", "EXPLORE=1", "--frames", str(frames)] if frames else ["--frames", "2000"]
    (out / "final.png").unlink(missing_ok=True)
    r = subprocess.run(PY + [f"{SKILL}/scripts/emu.py", str(rom), "--out", str(out), "--script", "tools/debug/warp.lua",
                             "--var", f"SCENE='{scene}'", *until], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode or not (out / "final.png").is_file():
        return [f"{scene}: emu.py exit {r.returncode}: {(r.stdout + r.stderr).strip()[-300:]}"]
    shutil.copy(out / "final.png", NEW / shot)
    return []


def string_shots():
    for name, build_name, group, index in BOX_SHOTS:
        found = list((ROOT / "work/qa" / build_name).glob(f"g{group}_*/s{group}_{index:02d}.png"))
        if len(found) == 1:
            shutil.copy(found[0], NEW / name)
        else:
            yield f"{name}: {len(found)} shots of string {group}.{index:02d}"


def swap_shots():
    """Old box shots out, new ones in. Only after all runs, so a killed check leaves the last full set in place."""
    for name in SHOT_NAMES:
        (SHOTS / name).unlink(missing_ok=True)
        if (NEW / name).is_file():
            (NEW / name).replace(SHOTS / name)


def missing_shots():
    return [name for name in SHOT_NAMES if not (SHOTS / name).is_file()]


def box_text():
    """work/boxes_text.tsv for boxes.py: id, group, jp, en of every string with a box."""
    rows = []
    plain = re.compile(r"\{(?!num)\w+\}")
    for e in gametext.load("messages"):
        if e["box"] != "never_shown":
            jp, en = (re.sub(r"\{num(\d)\}", lambda m: "8" * int(m[1]), plain.sub("", s.removesuffix("{nl}")
                                                                                 .replace("{nl}", "\\n")))
                      for s in (e["jp"], gametext.message(e)))
            rows.append((e["id"], e["box"], jp, en))
    rows += [(e["id"], "staff", " " * e["x"] + e["jp"], " " * e["x"] + (e["en"] or e["jp"])) for e in gametext.load("staff")]
    rows += [(e["id"], "ranking", e["jp"], e["en"]) for e in gametext.load("ranking")]
    path = ROOT / "work" / "boxes_text.tsv"
    path.write_text("".join("\t".join(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=3, help="emulators per ROM")
    a = ap.parse_args()
    bad = []
    tests = {"marker": build.marker_script(), "torture": torture_script()}
    for name, script in [*tests.items(), ("script/", {"messages": gametext.load("messages")})]:
        bad += [f"{name}: {p}" for e in script["messages"] for p in layout.problems(e, gametext.message(e))]
    for folder in (SHOTS, NEW):
        folder.mkdir(parents=True, exist_ok=True)
    for old in NEW.glob("box_*.png"):
        old.unlink()
    roms = {name: build.build(ROOT / "build" / f"samegame_{name}.sfc", script) for name, script in tests.items()}
    with ThreadPoolExecutor(4) as ex:
        jobs = [ex.submit(run, name, roms[name], script, a.jobs) for name, script in tests.items()]
        jobs += [ex.submit(scene_shot, roms["marker"], *s) for s in SCENE_SHOTS]
        for job in jobs:
            bad += job.result()
    bad += string_shots()
    swap_shots()
    boxes = subprocess.run(PY + [f"{SKILL}/scripts/boxes.py", str(box_text()), "docs/boxes.tsv"], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8")
    if boxes.returncode:
        bad.append(f"boxes.py exit {boxes.returncode}: {(boxes.stdout + boxes.stderr).strip()}")
    print(*bad, sep="\n")
    print("marker check:", f"{len(bad)} problems" if bad else "OK: 2 x 50 strings drawn as planned, every box measured")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
