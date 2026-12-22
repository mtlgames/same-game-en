"""Static asset map: resource record -> RAM variable -> loader call site -> VRAM address.

    python -X utf8 tools/assets.py               table of every resource pointer and where the game loads it
    python -X utf8 tools/assets.py --maps DIR    also render every tilemap as the screen shows it (needs Pillow)

Records [id][len][3-byte pointers] at $82:D902 (docs/re/graphics.md). The handler of record <id> ($80:925A,id*2) copies
its pointers to consecutive RAM variables; scene code loads a variable with LDA var / STA $C5.. / JSL loader.
"""
import argparse
import pathlib
import re

import blocks

LOADERS = {0xCDA6: "tiles", 0xCE11: "tiles", 0xCED2: "map", 0xCE83: "map", 0xCF71: "map"}
STREAM = 0x2D902


def word(d, o):
    return d[o] | d[o + 1] << 8


def records(d, o=STREAM):
    while d[o] and d[o] < 0x8E:
        yield o, d[o], d[o + 2:o + 2 + d[o + 1]]
        o += 2 + d[o + 1]


def variables(d):
    """{ram variable: (file offset, record id, index)}"""
    out = {}
    for _, i, body in records(d):
        h = word(d, 0x925A + i * 2)
        m = re.match(rb"\xa9(.)\x85\x16\xa9(.)\x85\x17((?:\x20\x33\x92)+)", d[h:h + 80], re.S)
        if not m:
            continue
        var = m[1][0] | m[2][0] << 8
        for k in range(min(len(m[3]) // 3, len(body) // 3)):
            p = body[k * 3] | body[k * 3 + 1] << 8 | body[k * 3 + 2] << 16
            out[var + k * 3] = (p & 0x3FFFFF, i, k)
    return out


def calls(d):
    """[(site, variable, kind, vram word address or None, tile number added to a map)]"""
    pat = re.compile(rb"\xad(..)\x85\xc5\xe2\x20\xad(..)\x85\xc7(.{2,24}?)\x22(..)\x80", re.S)
    out = []
    for m in pat.finditer(d, 0, 0x40000):
        t = word(m[4], 0)
        if t not in LOADERS or word(m[2], 0) != word(m[1], 0) + 2:
            continue
        mid = m[3]
        hi = re.search(rb"\xa9(.)\x85\xc9", mid, re.S)
        lo = re.search(rb"\xa9(.)\x85\xc8", mid, re.S)
        vram = (hi[1][0] << 8 if hi else 0) | (lo[1][0] if lo else 0) if hi or b"\x64\xc9" in mid else None
        pre = d[m.start() - 16:m.start()] + mid
        a0 = re.search(rb"(?:\xa9(.)\x8d|\x9c)\xf0\x0e", pre, re.S)
        a1 = re.search(rb"(?:\xa9(.)\x8d|\x9c)\xf1\x0e", pre, re.S)
        add = (a0[1][0] if a0 and a0[1] else 0) | (a1[1][0] << 8 if a1 and a1[1] else 0)
        out.append((m.start(), word(m[1], 0), LOADERS[t], vram, add))
    return out


def render(d, blk, maps_dir):
    from PIL import Image
    maps_dir = pathlib.Path(maps_dir)
    maps_dir.mkdir(parents=True, exist_ok=True)
    var, sites = variables(d), calls(d)
    tiles = [(s, blk[var[v][0]][2], vr) for s, v, k, vr, _ in sites
             if k == "tiles" and vr is not None and v in var and var[v][0] in blk]
    for s, v, k, vr, add in sites:
        if k != "map" or v not in var or var[v][0] not in blk or blk[var[v][0]][0] != "map":
            continue
        o = var[v][0]
        x, y, w, h = d[o:o + 4]
        cells = blk[o][2]
        vram = bytearray(0x10000)
        for ts, data, tv in sorted(tiles, key=lambda t: -abs(t[0] - s)):  # nearest load wins
            if abs(ts - s) < 0x500:
                vram[tv * 2:tv * 2 + len(data)] = data[:0x10000 - tv * 2]
        ids = [(word(cells, i * 2) + add) & 0xFFFF for i in range(w * h)]
        best = max(range(0, 0x10000, 0x2000), key=lambda b: sum(
            any(vram[(b + (t & 0x3FF) * 32) & 0xFFFF:][:32]) for t in ids if t & 0x3FF))
        im = Image.new("L", (w * 8, h * 8))
        px = im.load()
        for i, t in enumerate(ids):
            b = vram[(best + (t & 0x3FF) * 32) & 0xFFFF:][:32].ljust(32, b"\0")
            for yy in range(8):
                r = 7 - yy if t & 0x8000 else yy
                p = b[r * 2], b[r * 2 + 1], b[16 + r * 2], b[17 + r * 2]
                for xx in range(8):
                    c = xx if t & 0x4000 else 7 - xx
                    px[i % w * 8 + xx, i // w * 8 + yy] = sum((q >> c & 1) << n for n, q in enumerate(p)) * 17
        im.save(maps_dir / ("%05X_%05X.png" % (o, s)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--maps")
    args = ap.parse_args()
    d = blocks.ROM.read_bytes()
    blk, _ = blocks.inventory(d)
    var, sites = variables(d), calls(d)
    for v in sorted(var):
        o, i, k = var[v]
        kind = blk[o][0] if o in blk else "raw"
        use = ["%05X>%s%s" % (s, "?" if vr is None else "%04X" % vr, "+%X" % a if a else "")
               for s, x, _, vr, a in sites if x == v]
        print("$%04X rec %02X.%d %05X %-5s %s" % (v, i, k, o, kind, " ".join(use)))
    if args.maps:
        render(d, blk, args.maps)


if __name__ == "__main__":
    main()
