"""Decode every string of the message engine ($81:9C9F) and check that the text area has no unexplained byte.

    python -X utf8 tools/dump_text.py      prints id, address and decoded text; exit 1 on a gap or an unknown code

Group table $C3:7A38 -> 16-bit string pointers -> strings in bank $C3. One byte per character, codes < $20 are
commands without arguments (docs/re/text.md).
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROM = ROOT / "rom" / "Same Game (Japan).sfc"
BANK = 0x30000
AREA = (0x37800, 0x37CDF)
GROUPS, NGROUPS = 0x37A38, 3
HIRA = "を" "ぁぃぅぇぉゃゅょっ" "〜" "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわん" "゛゜"
KATA = "ヲ" "ァィゥェォャュョッ" "ー" "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワン"


def table():
    t = {0x20: " "}
    t.update(zip(range(0x21, 0x26), "。「」、・"))
    t.update(zip(range(0x26, 0x60), HIRA))
    t.update(zip(range(0x66, 0x9E), KATA))
    t.update((0xA0 + i, chr(65 + i)) for i in range(26))
    t.update((0xC0 + i, str(i)) for i in range(10))
    t.update(zip(range(0xD0, 0xD7), "→♪？！♡♯♬"))
    return t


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
        e = p
        while d[e]:
            e += 1
        used.update((slot, slot + 1), range(p, e + 1))
        s, mark = "", ""
        for b in d[p:e]:
            if b in (3, 4):
                mark = "\u3099" if b == 3 else "\u309a"
            elif b < 0x20:
                s += "<%02X>" % b
            elif b in t:
                s, mark = s + t[b] + mark, ""
            else:
                s += "[%02X]" % b
                bad += 1
        print("%d.%02d %05X %s" % (g, i, p, s))
    missing = [a for a in range(*AREA) if a not in used]
    print("unknown codes: %d, bytes not covered: %d %s" % (bad, len(missing), [hex(a) for a in missing[:8]]))
    sys.exit(1 if bad or missing else 0)


if __name__ == "__main__":
    main()
