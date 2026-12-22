"""Render sprite frames (bank $C0) with a chosen set of OBJ tiles.

    python -X utf8 tools/frames.py 1CC5 OUT.png 461A8@000 47472@100 [--first 0 --count 70]

TABLE is a list of 16-bit pointers to frames: [count:8][flag:8] then count times [attr][x][y][tile]. attr is as in OAM
(vhoopppN), except bit 3: set = 16x16 sprite, clear = 8x8. TILES@N puts a decompressed tile block at OBJ tile number N.
Frames that mostly use tiles of another set are left out. Needs Pillow.
"""
import argparse

import blocks


def word(d, o):
    return d[o] | d[o + 1] << 8


def table(d, base, limit=80):
    """Frame offsets of a table: the pointers up to the first frame it points at."""
    out, low = [], 0x10000
    while base < low and len(out) < limit:
        p = word(d, base)
        if not 0xAA0 <= p < 0x62EF:
            break
        low = min(low, p) if p > base else low
        out.append(p)
        base += 2
    return out


def sprites(d, p):
    return [tuple(d[p + 2 + i * 4:p + 6 + i * 4]) for i in range(d[p])]


def draw(obj, frame):
    from PIL import Image
    s8 = lambda v: v - 256 if v > 127 else v
    im = Image.new("L", (272, 272), 30)
    px = im.load()
    hit = 0
    for attr, x, y, tile in reversed(frame):
        big = attr >> 3 & 1
        for q in range(4 if big else 1):
            n = (attr & 1) << 8 | (tile + (q & 1) + (q >> 1) * 16) & 0xFF
            b = obj.get(n)
            if b is None:
                continue
            hit += 1
            for yy in range(8):
                p = b[yy * 2], b[yy * 2 + 1], b[16 + yy * 2], b[17 + yy * 2]
                for xx in range(8):
                    v = sum((r >> (7 - xx) & 1) << k for k, r in enumerate(p))
                    if v:
                        X, Y = (q & 1) * 8 + xx, (q >> 1) * 8 + yy
                        end = 15 if big else 7
                        X, Y = end - X if attr & 0x40 else X, end - Y if attr & 0x80 else Y
                        px[128 + s8(x) + X, 128 + s8(y) + Y] = 40 + v * 14
    return im, hit


def main():
    from PIL import Image, ImageDraw
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("table", type=lambda s: int(s, 16))
    ap.add_argument("out")
    ap.add_argument("tiles", nargs="+")
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--count", type=int, default=80)
    args = ap.parse_args()
    d = blocks.ROM.read_bytes()
    blk, _ = blocks.inventory(d)
    obj = {}
    for t in args.tiles:
        a, n = t.split("@")
        data = blk[int(a, 16)][2]
        obj.update((int(n, 16) + i, data[i * 32:i * 32 + 32]) for i in range(len(data) // 32))
    W, x, y, rh, done = 1100, 0, 0, 0, 0
    page = Image.new("L", (W, 3000), 0)
    dr = ImageDraw.Draw(page)
    for i, p in enumerate(table(d, args.table)[args.first:args.first + args.count], args.first):
        if not 0 < d[p] <= 128:
            continue
        frame = sprites(d, p)
        im, hit = draw(obj, frame)
        if hit * 2 < sum(4 if s[0] & 8 else 1 for s in frame):  # most of it belongs to another tile set
            continue
        box = im.point(lambda v: 255 if v != 30 else 0).getbbox()
        if not box:
            continue
        im = im.crop(box)
        if x + im.width + 6 > W:
            x, y, rh = 0, y + rh + 14, 0
        dr.text((x, y), "%d %05X" % (i, p), fill=255)
        page.paste(im, (x, y + 12))
        x += max(im.width, 50) + 6
        rh = max(rh, im.height)
        done += 1
    page.crop((0, 0, W, min(3000, y + rh + 14))).save(args.out)
    print(args.out, done, "frames")


if __name__ == "__main__":
    main()
