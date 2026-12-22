"""Decode every string of the message engine ($81:9C9F) and check that the text area has no unexplained byte.

    python -X utf8 tools/dump_text.py      prints id, address and decoded text; exit 1 on a gap or an unknown code

Group table $C3:7A38 -> 16-bit string pointers -> strings in bank $C3. One byte per character, codes < $20 are
commands without arguments (docs/re/text.md). Character table: tbl/jp.tbl. The editable text is in script/
(tools/gametext.py).
"""
import pathlib
import sys

from tbl import Table

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROM = ROOT / "rom" / "Same Game (Japan).sfc"
BANK = 0x30000
AREA = (0x37800, 0x37CDF)
GROUPS, NGROUPS = 0x37A38, 3


def table():
    return Table.load(ROOT / "tbl" / "jp.tbl")


def word(d, o):
    return d[o] | d[o + 1] << 8


def pointers(d):
    """[(group, index, slot, target)], each table ending where its first (lowest) string starts."""
    out = []
    for g in range(NGROUPS):
        base = BANK + word(d, GROUPS + g * 2)
        o, low = base, 0x40000
        while o < low:
            p = BANK + word(d, o)
            low = min(low, p) if p > base else low
            out.append((g, (o - base) // 2, o, p))
            o += 2
    return out


def main():
    d = ROM.read_bytes()
    t = table()
    used = {i for i in range(GROUPS, GROUPS + NGROUPS * 2)}
    bad = 0
    for g, i, slot, p in pointers(d):
        e = d.index(0, p)
        used.update((slot, slot + 1), range(p, e + 1))
        s, _ = t.decode(d, p, e - p)
        bad += s.count("[")
        print("%d.%02d %05X %s" % (g, i, p, s))
    missing = [a for a in range(*AREA) if a not in used]
    print("unknown codes: %d, bytes not covered: %d %s" % (bad, len(missing), [hex(a) for a in missing[:8]]))
    sys.exit(1 if bad or missing else 0)


if __name__ == "__main__":
    main()
