"""Independent review of the whole script through the review agent (docs/decisions.md D8).

    python -X utf8 tools/review.py text     accuracy, terms, wording (docs/reviewer-brief.md) -> work/review/text.md
    python -X utf8 tools/review.py story    one read from start to end (docs/story-reviewer-brief.md) -> work/review/story.md

After an edit of the script: fix what the reports ask, then `qa_gate.py verdict work/review/story.md
work/qa/story/verdicts/01_whole_game.tsv`, and add the hash that tools/translate_check.py prints to docs/review.md.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

AGENT = "claude:claude-opus-5-6:high"
CHAPTER = "work/qa/story/chapters/01_whole_game.txt"
FACTS = """
Facts about this game (all inputs are below, no file reading needed):
- Puzzle game, no plot. Codes in {braces} are control codes: {nl} line break, {stay} wait, {item} menu mark, {num2}/{num5}
  numbers, {cheer} the host's animation, {instant}, {palN}, {menu}; they are checked by a tool.
- A puzzle panel line is only 72 px wide (11-13 letters) and 4 lines high: suggest wording that fits.
- Buttons, headings and plates (graphics.json) are drawn as pictures and have tight widths.
- title.logo is kept Japanese by the owner's ruling D5. Wallpaper rows (wall.*) and ranking rows are fragments by nature:
  the five rows of a ranking table read as one sentence, 4 letters a row, as in the Japanese.
"""


def main():
    kind = sys.argv[1]
    brief, extra = {"text": ("docs/reviewer-brief.md", []),
                    "story": ("docs/story-reviewer-brief.md", ["docs/synopsis.md"])}[kind]
    subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "chapters"], cwd=ROOT, check=True)
    parts = [(ROOT / brief).read_text(encoding="utf-8"), FACTS]
    for name in ["glossary.md", "docs/style-reference.md", *extra, CHAPTER]:
        parts.append(f"# {name}\n{(ROOT / name).read_text(encoding='utf-8')}")
    out = ROOT / f"work/review/{kind}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    return subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), AGENT,
                           "--out", str(out)], input="\n\n".join(parts).encode("utf-8"), cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main())
