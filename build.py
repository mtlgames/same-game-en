"""Build the English ROM: build/samegame_en.sfc from rom/Same Game (Japan).sfc.

    python -X utf8 build.py

Checks the dump against rom.sha1 first, unpacks graphics and strings, and packs them back (tools/rebuild.py). Edits go
in between as the project reaches them; until then the output is identical to the original.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))

import check_rom  # noqa: E402
import rebuild  # noqa: E402

SRC = ROOT / "rom" / "Same Game (Japan).sfc"
OUT = ROOT / "build" / "samegame_en.sfc"


def build(out=OUT):
    check_rom.check()
    original = SRC.read_bytes()
    blocks, strings = rebuild.unpack(original)
    rom, _ = rebuild.pack(original, blocks, strings)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(rom)
    return out


if __name__ == "__main__":
    path = build()
    print(f"built {path.relative_to(ROOT)} ({path.stat().st_size} bytes)")
