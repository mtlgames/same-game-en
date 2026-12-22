"""Phase 1 gate: the RE notes match the ROM. Exit 0 only when every claim below holds.

    python -X utf8 tools/recon_check.py

- the message area decodes with no unknown code and no uncovered byte (tools/dump_text.py);
- every LZ tile block is classified in docs/re/graphics.md, and every block that file names exists;
- every tilemap the survey names decodes;
- the LZ blocks cover the graphics bank except for palettes and raw sprites: no gap above 0x300 bytes in 40000-731B0;
- every free-space candidate in docs/re/map.md is one repeated byte;
- the index lists every note.
"""
import pathlib
import re
import subprocess
import sys

import blocks

ROOT = blocks.ROOT
RE_DOCS = ROOT / "docs" / "re"


def problems():
    d = blocks.ROM.read_bytes()
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / "dump_text.py")], capture_output=True)
    if r.returncode:
        yield "dump_text.py: " + r.stdout.decode("utf-8").splitlines()[-1]

    blk, _ = blocks.inventory(d)
    tiles = {"%05X" % o for o, b in blk.items() if b[0] == "tiles"}
    maps = {"%05X" % o for o, b in blk.items() if b[0] == "map"}
    doc = (RE_DOCS / "graphics.md").read_text(encoding="utf-8")
    named = set(re.findall(r"\b[0-9A-F]{5}\b", doc))
    for o in sorted(tiles - named):
        yield f"tile block {o} is not classified in graphics.md"
    for o in sorted(named - tiles - maps):
        yield f"graphics.md names {o}, which is not a block"
    rows = re.findall(r"^\| \d+ \|.*$", doc, re.M)
    if len(rows) < 29:
        yield f"graphics.md: {len(rows)} survey rows, expected at least 29"
    for row in rows:
        if not set(re.findall(r"\b[0-9A-F]{5}\b", row.split("|")[4])) & tiles:
            yield f"survey row without a tile block: {row[:60]}"

    for a, b in blocks.gaps(blk):
        if 0x40000 <= a < 0x731B0 and b - a > 0x300:
            yield f"unexplained gap {a:05X}-{b:05X}"

    text = (RE_DOCS / "map.md").read_text(encoding="utf-8")
    free = text.split("## Free-space", 1)[1].split("##", 1)[0]
    ranges = re.findall(r"\b([0-9A-F]{5})-([0-9A-F]{5,6})\b", free)
    if not ranges:
        yield "map.md lists no free space"
    for a, b in ranges:
        run = d[int(a, 16):int(b, 16)]
        if len(set(run)) != 1:
            yield f"free space {a}-{b} is not one repeated byte"

    index = (RE_DOCS / "README.md").read_text(encoding="utf-8")
    for p in RE_DOCS.glob("*.md"):
        if p.name != "README.md" and p.name not in index:
            yield f"docs/re/README.md doesn't list {p.name}"


def main():
    bad = list(problems())
    print("\n".join(bad) or "recon check: OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
