"""Phase 8: QA tour of the finished build, side by side with the original, and the check that it was all reviewed.

    python -X utf8 tools/qa.py tour [--rom R --name jp]   every screen of the game, into work/qa/runs_en and work/qa/tour
    python -X utf8 tools/qa.py sheets [--name jp]         only the review sheets again, from the last tour's shots
    python -X utf8 tools/qa.py manifest             review sheets -> work/qa/manifest.tsv, chunks for the reviewers
                                                    (--new-round: all sheets again, for a release candidate)
    python -X utf8 tools/qa.py check                      the phase-8 check (builds, smoke test, all gates)

`tour` runs all debug scenes, all 50 messages, all 29 staff pages, the stress saves and a typed name after a restart.
The original goes to work/qa/tour_jp (`--rom "rom/Same Game (Japan).sfc" --name jp`), needed again only when the scene
list changes. Reviews: `vqa.py SPEC work/qa/chunks/*.txt --verdicts work/qa/verdicts --brief docs/visual-qa-brief.md
--glossary glossary.md --jp work/qa/tour_jp` (docs/review.md).
"""
import argparse
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools/debug"))
import strings as strview  # noqa: E402  (tools/debug/strings.py)
import tour  # noqa: E402
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
QA = ROOT / "work/qa"
BUILD = "build/samegame_en.sfc"
STAFF_PAGES = 29
RANKS = ["rank_easy", "rank_easy_left", "rank_normal", "rank_normal_left", "rank_hard", "rank_hard_left", "rank_maniac",
         "rank_maniac_left"]
STRESS = {"stress_names": RANKS + ["rank_password", "pz_menu", "pz_menu_load", "pz_select"],
          "stress_low": ["rank_easy", "rank_easy_left", "pz_menu_load"],
          "stress_one": ["rank_easy", "rank_easy_left", "pz_menu_load"]}
PANEL = "152,8,96,184"  # the puzzle panel with the message, the puzzle number and the girl
TICKER = "0,196,256,40"  # the demo's text line
STRINGS = [k for k in strview.parse("") if k[0] < 2]


def run(cmd, log):
    with open(log, "w", encoding="utf-8") as f:
        return subprocess.run(PY + cmd, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT).returncode


def sheet(out, shots, *args):
    subprocess.run(PY + [f"{SKILL}/scripts/sheet.py", *map(str, shots), "--max", "99", "--out", str(out), *args],
                   cwd=ROOT, check=True, stdout=subprocess.DEVNULL)


def string_shot(runs, key):
    """The one shot of string (group, id): strings.py splits the groups over folders g<group>_<first id>."""
    found = list((runs / "strings").glob(f"g{key[0]}_*/s{key[0]}_{key[1]:02d}.png"))
    if len(found) != 1:
        raise SystemExit(f"string {key}: {len(found)} shots")
    return found[0]


def expected():
    """Every sheet id a full tour makes."""
    ids = [n for n, _, _ in tour.scenes()] + [f"{s}__{n}" for s, names in STRESS.items() for n in names]
    ids += [f"strings_{i // 8 + 1}" for i in range(0, len(STRINGS), 8)] + ["strings_demo", "saved_name"]
    return ids + [f"staff_{i // 2 + 1:02d}" for i in range(0, STAFF_PAGES, 2)]


def folders(name):
    return QA / f"runs_{name}", QA / ("tour" if name == "en" else f"tour_{name}")


def do_tour(rom, name):
    runs = folders(name)[0]
    shutil.rmtree(runs, ignore_errors=True)  # holds only what this function writes
    runs.mkdir(parents=True)
    # both ROMs boot with the same saves; made again only after save.py changed, so two tours can run side by side
    made, source = [ROOT / f"work/saves/{c}.srm" for c in STRESS], ROOT / "tools/debug/save.py"
    if any(not s.exists() or s.stat().st_mtime < source.stat().st_mtime for s in made):
        if run(["tools/debug/save.py", "cases"], runs / "saves.log"):
            raise SystemExit(f"save cases failed: {runs / 'saves.log'}")
    rel = runs.relative_to(ROOT).as_posix()

    def scenes():
        return run(["tools/debug/tour.py", "--rom", rom, "--out", f"{rel}/scenes", "--jobs", "5"], runs / "scenes.log")

    def messages():
        return run(["tools/debug/strings.py", "--rom", rom, "--out", f"{rel}/strings", "--jobs", "2"], runs / "strings.log")

    def staff():
        return run([f"{SKILL}/scripts/emu.py", rom, "--out", f"{rel}/staff", "--script", "tools/debug/staff.lua",
                    "--frames", "16000", "--timeout", "900"], runs / "staff.log")

    def stress():
        def one(case):
            return run(["tools/debug/tour.py", *STRESS[case], "--rom", rom, "--sav", f"work/saves/{case}.srm",
                        "--jobs", "1", "--out", f"{rel}/{case}"], runs / f"{case}.log")
        with ThreadPoolExecutor(len(STRESS)) as ex:
            return max(ex.map(one, STRESS))

    def saved_name():
        """Type a name after a good score, switch off, start again with the battery save the game wrote."""
        rc = run(["tools/debug/tour.py", "sg_name_ranked", "--rom", rom, "--jobs", "1", "--out", f"{rel}/typed"],
                 runs / "typed.log")
        saves = list((runs / "typed/_run0").glob("*.srm"))
        if rc or len(saves) != 1:
            return 1
        return run(["tools/debug/tour.py", "rank_normal", "--rom", rom, "--sav", str(saves[0]), "--jobs", "1",
                    "--out", f"{rel}/saved"], runs / "saved.log")

    parts = (scenes, messages, staff, stress, saved_name)
    t = time.time()
    with ThreadPoolExecutor(len(parts)) as ex:
        codes = {p.__name__: ex.submit(p) for p in parts}
    bad = [n for n, f in codes.items() if f.result()]
    if bad:
        print(f"tour {name} FAILED:", *bad, f"(logs: {rel}/*.log)")
        return 1
    print(f"tour {name}: all screens shot in {time.time() - t:.0f} s")
    return make_sheets(name)


def make_sheets(name):
    """The review sheets from the shots of the last tour."""
    runs, out = folders(name)
    shutil.rmtree(out, ignore_errors=True)  # holds only what this function writes
    out.mkdir(parents=True)
    pages = sorted((runs / "staff").glob("p*.png"))
    if len(pages) != STAFF_PAGES:
        print(f"staff: {len(pages)} pages, not {STAFF_PAGES}")
        return 1
    for n, _, _ in tour.scenes():
        shutil.copy(runs / "scenes" / f"{n}.png", out / f"{n}.png")
    for case, names in STRESS.items():
        for n in names:
            shutil.copy(runs / case / f"{n}.png", out / f"{case}__{n}.png")
    shutil.copy(runs / "saved/rank_normal.png", out / "saved_name.png")
    for i in range(0, len(STRINGS), 8):
        sheet(out / f"strings_{i // 8 + 1}.png", [string_shot(runs, k) for k in STRINGS[i:i + 8]],
              "--crop", PANEL, "--zoom", "2", "--cols", "4")
    sheet(out / "strings_demo.png", [string_shot(runs, (2, i)) for i in range(4)], "--crop", TICKER, "--zoom", "3",
          "--cols", "1")
    for i in range(0, STAFF_PAGES, 2):  # two at double size: names were unreadable on sheets of six
        sheet(out / f"staff_{i // 2 + 1:02d}.png", pages[i:i + 2], "--zoom", "2", "--cols", "1")
    made, want = {p.stem for p in out.glob("*.png")}, set(expected())
    if made != want:
        print("sheets differ from the list:", sorted(made ^ want))
        return 1
    print(f"tour {name} ok: {len(made)} sheets")
    return 0


def gate(*args):
    return PY + [f"{SKILL}/scripts/qa_gate.py", *args]


def manifest(new_round=False):
    chunks = QA / "chunks"
    shutil.rmtree(chunks, ignore_errors=True)
    subprocess.run(gate("init", "work/qa/manifest.tsv", "work/qa/tour", "--glob", "*.png", "--build", BUILD,
                        *(["--new-round"] if new_round else [])), cwd=ROOT, check=True)
    subprocess.run(gate("todo", "work/qa/manifest.tsv", "work/qa/verdicts", "--size", "32", "--out-dir", str(chunks)),
                   cwd=ROOT, check=True)
    return 0


def listed():
    """The manifest holds every sheet of a full tour (a scene added later must be toured too)."""
    lines = (QA / "manifest.tsv").read_text(encoding="utf-8").splitlines()
    ids = {ln.split("\t")[0] for ln in lines if ln and ln[0] != "#"}
    missing = sorted(set(expected()) - ids)
    print("not in the manifest: " + " ".join(missing) if missing else f"{len(ids)} sheets listed")
    return 1 if missing else 0


def centred():
    """docs/centred.tsv: shot, rect inside the box, tolerance: ink margins left and right (the skill's inkbox.py)."""
    def measure(ln):
        shot, rect, args, what = ln.split("\t")
        r = subprocess.run(PY + [f"{SKILL}/scripts/inkbox.py", f"work/qa/tour/{shot}.png", rect, *args.split()],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        return f"{shot} {rect} ({what}): {(r.stdout + r.stderr).strip()}" if r.returncode else None
    rows = [ln for ln in (ROOT / "docs/centred.tsv").read_text(encoding="utf-8").splitlines() if ln and ln[0] != "#"]
    with ThreadPoolExecutor(6) as ex:
        bad = [b for b in ex.map(measure, rows) if b]
    print(*bad, f"{len(rows) - len(bad)}/{len(rows)} centred", sep="\n")
    return 1 if bad or not rows else 0


def check():
    if subprocess.run(PY + ["build.py"], cwd=ROOT).returncode:
        return 1
    steps = {"smoke": PY + [f"{SKILL}/scripts/emu.py", BUILD, "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt",
                            "--smoke"],
             "visual QA": gate("check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish", "docs/polish.md"),
             "text coverage": PY + [f"{SKILL}/scripts/textcover.py", "work/qa/runs_en", "build/strings.tsv"],
             "sheet list": PY + ["tools/qa.py", "listed"],
             "centred boxes": PY + ["tools/qa.py", "centred"]}
    failed = []
    # the steps don't depend on each other, so they run at the same time
    with ThreadPoolExecutor(len(steps)) as ex:
        runs = {name: ex.submit(subprocess.run, cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                                errors="replace") for name, cmd in steps.items()}
    for name, future in runs.items():
        r = future.result()
        print(f"{name}: " + ("ok" if r.returncode == 0 else f"FAILED\n{r.stdout}{r.stderr}"), flush=True)
        failed += [name] if r.returncode else []
    print("QA check:", f"FAILED ({', '.join(failed)})" if failed else "OK")
    return 1 if failed else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["tour", "sheets", "manifest", "check", "listed", "centred"])
    ap.add_argument("--rom", default=BUILD)
    ap.add_argument("--name", default="en", help="tour: en = work/qa/tour, else work/qa/tour_<name>")
    ap.add_argument("--new-round", action="store_true", help="manifest: every sheet needs a fresh verdict")
    a = ap.parse_args()
    if a.cmd == "tour":
        return do_tour(a.rom, a.name)
    if a.cmd == "manifest":
        return manifest(a.new_round)
    if a.cmd == "sheets":
        return make_sheets(a.name)
    return {"check": check, "listed": listed, "centred": centred}[a.cmd]()


if __name__ == "__main__":
    sys.exit(main())
