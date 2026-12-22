"""Build the English ROM: build/samegame_en.sfc from rom/Same Game (Japan).sfc.

    python -X utf8 build.py

Checks the dump against rom.sha1 first, writes the text of script/ (tools/gametext.py), and packs graphics and strings
back (tools/rebuild.py). An entry without English keeps its Japanese; with no English at all the output is identical to
the original.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))

import check_rom  # noqa: E402
import gametext  # noqa: E402
import rebuild  # noqa: E402

SRC = ROOT / "rom" / "Same Game (Japan).sfc"
OUT = ROOT / "build" / "samegame_en.sfc"


def build(out=OUT):
    check_rom.check()
    original = SRC.read_bytes()
    blocks, _ = rebuild.unpack(original)
    base, strings = gametext.apply(original)
    rom, _ = rebuild.pack(base, blocks, strings)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(rom)
    return out


if __name__ == "__main__":
    path = build()
    print(f"built {path.relative_to(ROOT)} ({path.stat().st_size} bytes)")
