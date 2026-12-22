"""Phase-7 check: everything is inserted, fits and is reviewed.

    python -X utf8 tools/insert_check.py

- tools/check.py: all tests (tests/test_insert.py holds each build step to docs/re/writes.tsv and reads blocks, frames
  and texts back from the finished ROM) and the text lint;
- tools/translate_check.py: story pass and text review are current for exactly this text;
- the skill's boxes.py: every text group has a measured box and every English line fits it. Its shots are gitignored:
  when one is missing (new clone, cleaned work/) tools/marker_check.py takes them first, about a minute of emulator;
- docs/polish.md has no open line, so phase 8 looks at final text.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import marker_check  # noqa: E402
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]


def main():
    boxes = PY + [f"{SKILL}/scripts/boxes.py", str(marker_check.box_text()), "docs/boxes.tsv"]
    if missing := marker_check.missing_shots():
        print(f"box shots missing ({', '.join(missing)}): running tools/marker_check.py", flush=True)
        boxes = PY + ["tools/marker_check.py"]  # takes them, then runs the same boxes.py
    steps = (("tests and lint", PY + ["tools/check.py"]),
             ("translation and reviews", PY + ["tools/translate_check.py"]),
             ("boxes", boxes))
    # the steps don't depend on each other, so they run at the same time
    running = [(name, subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                       encoding="utf-8", errors="replace")) for name, cmd in steps]
    failed = []
    for name, proc in running:
        out, _ = proc.communicate()
        print(f"{name}: " + ("ok" if proc.returncode == 0 else f"FAILED\n{out}"), flush=True)
        failed += [name] if proc.returncode else []
    polish = (ROOT / "docs/polish.md").read_text(encoding="utf-8")
    todo = re.findall(r"^- \[ \].*", polish, re.M)
    print("polish list: " + ("ok" if not todo else "FAILED\n" + "\n".join(todo)))
    failed += ["polish list"] if todo else []
    print("insert check:", f"FAILED ({', '.join(failed)})" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
