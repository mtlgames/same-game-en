"""Inventory of the ROM's LZ blocks: tile blocks [words:16][LZ] and tilemap blocks [x][y][w][h][LZ w*h words].

    python -X utf8 tools/blocks.py            print the inventory and the gaps in the data banks
    python -X utf8 tools/blocks.py --out DIR  also write every block, decompressed, as <offset>.tiles / <offset>.map

How it finds them: candidates are every 24-bit pointer in the code and table area, every address loaded as three
immediates, and the start of each data region. A candidate counts only when its data ends where another candidate
starts, with at most a palette between them (blocks sit back to back), and when packing its data again gives the same
bytes: raw data that happens to decode never does.
"""
import argparse
import pathlib
import re

import lz

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROM = ROOT / "rom" / "Same Game (Japan).sfc"
HEAD = {"tiles": 2, "map": 4}  # bytes before the packed data
TABLES = (0x18000, 0x2E02E)  # code and resource tables that hold block pointers
DATA = ((0x40, 0xAAD), (0x3F000, 0x3F058), (0x40000, 0x731B0), (0x80000, 0x9E1A3))
IMMEDIATE = re.compile(rb"\xa9(.)\x85\xc5\xa9(.)\x85\xc6\xa9(.)\x85\xc7", re.S)  # LDA #lo STA $C5 ... STA $C7


def tile_block(d, o):
    n = d[o] | d[o + 1] << 8
    if n % 16 or not 16 <= n <= 0x2000:  # whole 4bpp tiles
        return None
    try:
        return lz.decompress(d, o + 2, n * 2)
    except lz.LzError:
        return None


def map_block(d, o):
    x, y, w, h = d[o:o + 4]
    if not (0 < w <= 32 and 0 < h <= 32 and x + w <= 32 and y + h <= 32) or w * h < 4:
        return None
    try:
        return lz.decompress(d, o + 4, w * h * 2)
    except lz.LzError:
        return None


def in_data(o):
    return any(a <= o < b for a, b in DATA)


def pointers(d):
    out = {}
    for i in range(TABLES[0], TABLES[1] - 2):
        if 0xC4 <= d[i + 2] <= 0xC9:
            o = d[i] | d[i + 1] << 8 | (d[i + 2] & 0x3F) << 16
            if in_data(o):
                out.setdefault(o, []).append(i)
    for m in IMMEDIATE.finditer(d, 0, 0x40000):
        o = m[1][0] | m[2][0] << 8 | (m[3][0] & 0x3F) << 16
        if m[3][0] >= 0xC0 and in_data(o):
            out.setdefault(o, []).append(m.start())
    return out


def inventory(d):
    """{offset: (kind, end, data)}. A block counts when its end is another pointer or a palette of 0x20*n bytes later,
    and its data packs to the same bytes again."""
    ptrs = pointers(d)
    blocks, todo, seen = {}, sorted(set(ptrs) | {a for a, _ in DATA}), set()
    edges = set(ptrs) | {b for _, b in DATA}
    while todo:
        o = todo.pop()
        if o in seen:
            continue
        seen.add(o)
        for kind, fn in (("map", map_block), ("tiles", tile_block)):
            r = fn(d, o)
            if not r:
                continue
            end = r[1]
            gap = next((g for g in (0, *range(0x20, 0x220, 0x20), *range(1, 0x20)) if end + g in edges), None)
            if gap is None or lz.compress(r[0]) != d[o + HEAD[kind]:end]:
                continue
            blocks[o] = (kind, end, r[0])
            break
    return blocks, ptrs


def gaps(blocks):
    out = []
    for a, b in DATA:
        pos = a
        for o in sorted(k for k in blocks if a <= k < b):
            if o > pos:
                out.append((pos, o))
            pos = max(pos, blocks[o][1])
        if pos < b:
            out.append((pos, b))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out")
    args = ap.parse_args()
    d = ROM.read_bytes()
    blocks, ptrs = inventory(d)
    for o in sorted(blocks):
        kind, end, data = blocks[o]
        what = "%d,%d %dx%d" % tuple(d[o:o + 4]) if kind == "map" else "%d tiles" % (len(data) // 32)
        print("%05X-%05X %-5s %-12s refs %s" % (o, end, kind, what, " ".join("%05X" % r for r in ptrs.get(o, [])[:4])))
        if args.out:
            p = pathlib.Path(args.out)
            p.mkdir(parents=True, exist_ok=True)
            (p / ("%05X.%s" % (o, kind))).write_bytes(data)
    print("gaps:")
    for a, b in gaps(blocks):
        inner = [p for p in sorted(ptrs) if a <= p < b]
        print("%05X-%05X %5X  ptrs %s" % (a, b, b - a, " ".join("%05X" % p for p in inner[:8])))


if __name__ == "__main__":
    main()
