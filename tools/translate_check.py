"""Phase-6 check: the whole script is translated, reviewed and drawn.

    python -X utf8 tools/translate_check.py

- `batches.py lint`: every Japanese line has English that fits its box, follows glossary.md and keeps its control codes;
- tests/test_gfx.py: every row of the graphics-text survey is redrawn in English (or has its reason to stay), and fits;
- the story pass has a current `ok`: the chapter files are written anew first, so an edit after the review fails here;
- the text review has no Critical or Important issue left: docs/review.md records the reviewed text's hash.
"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
STORY = "work/qa/story"
GATE = str(Path(SKILL) / "scripts/qa_gate.py")


def script_hash():
    """The reviewed text: every chapter file in order (JP and EN of all entries)."""
    data = b"".join(p.read_bytes() for p in sorted((ROOT / STORY / "chapters").glob("*.txt")))
    return hashlib.sha1(data).hexdigest()


def main():
    steps = (("lint", PY + ["tools/batches.py", "lint"]),
             ("graphics", PY + ["-m", "pytest", "-q", "tests/test_gfx.py"]),
             ("chapters", PY + ["tools/batches.py", "chapters"]),
             ("story manifest", PY + [GATE, "init", f"{STORY}/manifest.tsv", f"{STORY}/chapters", "--glob", "*.txt"]),
             ("story pass", PY + [GATE, "check", f"{STORY}/manifest.tsv", f"{STORY}/verdicts"]))
    failed = []
    for name, cmd in steps:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(f"{name}: " + ("ok" if r.returncode == 0 else f"FAILED\n{r.stdout}{r.stderr}"))
        failed += [name] if r.returncode else []
    review = ROOT / "docs/review.md"
    done = re.findall(r"^reviewed: ([0-9a-f]{40}) approved$", review.read_text(encoding="utf-8"), re.M) if review.is_file() else []
    current = script_hash()
    ok = current in done
    print("text review: " + ("ok" if ok else f"FAILED: docs/review.md has no approval for the current text ({current})"))
    failed += [] if ok else ["text review"]
    print("translate check:", f"FAILED ({', '.join(failed)})" if failed else "OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
