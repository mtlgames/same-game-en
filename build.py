"""Build the English ROM: build/samegame_en.sfc from rom/Same Game (Japan).sfc.

    python -X utf8 build.py              the translation; a message without English shows its marker
    python -X utf8 build.py --marker     build/samegame_marker.sfc: every message as "[id] The quick brown fox..." at the
                                         full width of its box, every staff roll line as wide as the screen allows

Checks the dump against rom.sha1 first, writes the text of script/ (tools/gametext.py), adds the message font and its
engine patch (tools/engine.py), and packs graphics and strings back (tools/rebuild.py).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))

import check_rom  # noqa: E402
import engine  # noqa: E402
import gametext  # noqa: E402
import gfx  # noqa: E402
import rebuild  # noqa: E402

SRC = ROOT / "rom" / "Same Game (Japan).sfc"
OUT = ROOT / "build" / "samegame_en.sfc"
MARKER = ROOT / "build" / "samegame_marker.sfc"


def steps(original, script=None):
    """({step: the ROM after it}, blocks, strings). Where each step may write: docs/re/writes.tsv."""
    blocks, _ = rebuild.unpack(original)
    text, strings = gametext.apply(original, script=script)
    drawn, blocks = gfx.apply(text, blocks)
    patched = engine.apply(drawn)
    packed, _ = rebuild.pack(patched, blocks, strings)
    return {"text": text, "gfx": drawn, "engine": patched, "pack": packed}, blocks, strings


def build(out=OUT, script=None):
    """`script`: {file name: entries} instead of script/ (test builds)."""
    check_rom.check()
    rom = steps(SRC.read_bytes(), script)[0]["pack"]
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists() or out.read_bytes() != rom:  # the same ROM keeps its time: QA sheets are dated against it
        out.write_bytes(rom)
    if out == OUT:
        (ROOT / "build/strings.tsv").write_text(string_table(rom), encoding="utf-8", newline="\n")
    return out


def string_table(rom):
    """"group.id<TAB>address" of every message as this ROM's own pointers have it, for the skill's textcover.py."""
    lines = []
    for g, count in enumerate((32, 14, 4)):  # docs/re/text.md: group table $C3:7A38
        base = int.from_bytes(rom[0x37A38 + 2 * g:0x37A3A + 2 * g], "little")
        for i in range(count):
            p = 0x30000 + base + 2 * i
            lines.append(f"{g}.{i:02d}\tC3{int.from_bytes(rom[p:p + 2], 'little'):04X}\n")
    return "".join(lines)


def marker_script():
    script = {name: gametext.load(name) for name in gametext.SOURCES}
    for e in script["messages"]:
        e["en"] = ""
    for e in script["staff"]:  # "S01 1 THE QUICK ...": the roll has capitals and digits only
        text = f"{e['id'].upper().replace('.', ' ')} THE QUICK BROWN FOX JUMPS OVER"
        e["en"] = text[:32 - e["x"]].rstrip()
    return script


if __name__ == "__main__":
    path = build(MARKER, marker_script()) if "--marker" in sys.argv[1:] else build()
    print(f"built {path.relative_to(ROOT)} ({path.stat().st_size} bytes)")
