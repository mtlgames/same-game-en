"""Rebuild the layers of a screen from a PPU dump (tour.py --dump).

    python -X utf8 tools/ppu.py DIR SCENE LAYER OUT.png [--crop X Y W H] [--zoom 3] [--ids]

    python -X utf8 tools/ppu.py montage DIR OUT.png SCENE:LAYER:X,Y,W,H ...      several crops on one sheet

LAYER 1-3 = background, obj = sprites. --ids prints the crop's tilemap words (backgrounds) or the sprites in the crop.
As a module: Dump(DIR, SCENE).bg(1) / .obj() give (width, height, pixels), a pixel = colour number in CGRAM, 0 = clear.
"""
import argparse
import pathlib
import re
import sys


def word(b, o):
    return b[o] | b[o + 1] << 8


def tile(data, o, bpp=4):
    """8 rows of 8 colour indices."""
    out = []
    for y in range(8):
        p = [data[(o + y * 2 + 16 * (k // 2) + k % 2) & 0xFFFF] for k in range(bpp)]
        out.append([sum((q >> (7 - x) & 1) << k for k, q in enumerate(p)) for x in range(8)])
    return out


class Dump:
    SIZES = {0: (8, 16), 1: (8, 32), 2: (8, 64), 3: (16, 32), 4: (16, 64), 5: (32, 64)}

    def __init__(self, folder, scene):
        at = pathlib.Path(folder) / scene
        self.vram = at.with_name(scene + ".vram.bin").read_bytes()
        self.pal = at.with_name(scene + ".pal.bin").read_bytes()
        self.oam = at.with_name(scene + ".oam.bin").read_bytes()
        self.reg = dict(re.findall(r"ppu\.(\S+)=(\S+)", at.with_name(scene + ".ppu.txt").read_text()))

    def rgb(self, n):
        c = word(self.pal, n * 2)
        return tuple((c >> s & 31) * 255 // 31 for s in (0, 5, 10))

    def layer(self, n, key):
        return int(self.reg[f"layers[{n - 1}].{key}"])

    def cell(self, n, x, y):
        """Tilemap word at tile x, y of the first 32x32 screen."""
        return word(self.vram, (self.layer(n, "tilemapAddress") + (y % 32) * 32 + x % 32) * 2 & 0xFFFF)

    def bg(self, n):
        bpp = 2 if n == 3 else 4
        base = self.layer(n, "chrAddress") * 2
        px = [[0] * 256 for _ in range(256)]
        for cy in range(32):
            for cx in range(32):
                w = self.cell(n, cx, cy)
                t = tile(self.vram, base + (w & 0x3FF) * bpp * 8, bpp)
                pal = (w >> 10 & 7) << bpp
                for y in range(8):
                    row = t[7 - y if w & 0x8000 else y]
                    for x in range(8):
                        v = row[7 - x if w & 0x4000 else x]
                        px[cy * 8 + y][cx * 8 + x] = pal + v if v else 0
        return px

    def sprites(self):
        """[(x, y, size, tile, palette, flags)], first = front."""
        out = []
        small, big = self.SIZES[int(self.reg.get("oamMode", 0))]
        for i in range(128):
            x, y, t, a = self.oam[i * 4:i * 4 + 4]
            hi = self.oam[0x200 + i // 4] >> (i % 4 * 2)
            x -= 256 * (hi & 1)
            size = big if hi & 2 else small
            if y < 224 or y + size > 256:
                out.append((x, y if y < 224 else y - 256, size, t | (a & 1) << 8, a >> 1 & 7, a))
        return out

    def obj(self):
        base = int(self.reg["oamBaseAddress"]) * 2
        off = int(self.reg["oamAddressOffset"]) * 2
        px = [[0] * 256 for _ in range(256)]
        for x, y, size, t, pal, a in reversed(self.sprites()):
            for q in range((size // 8) ** 2):
                tx, ty = q % (size // 8), q // (size // 8)
                n = (t & 0x100) | (t + tx + ty * 16) & 0xFF
                rows = tile(self.vram, base + (n & 0xFF) * 32 + (off if n & 0x100 else 0))
                for yy in range(8):
                    for xx in range(8):
                        v = rows[yy][xx]
                        X, Y = tx * 8 + xx, ty * 8 + yy
                        X = x + (size - 1 - X if a & 0x40 else X)
                        Y = y + (size - 1 - Y if a & 0x80 else Y)
                        if v and 0 <= X < 256 and 0 <= Y < 256:
                            px[Y][X] = 128 + pal * 16 + v
        return px

    def image(self, px, paper=(90, 90, 90)):
        from PIL import Image
        im = Image.new("RGB", (len(px[0]), len(px)))
        im.putdata([self.rgb(v) if v else paper for row in px for v in row])
        return im


def montage(folder, items, out, zoom=2, width=1100):
    """Several crops on one labelled sheet; an item is "scene:layer:x,y,w,h" (layer 1-3 or obj)."""
    from PIL import Image, ImageDraw
    page = Image.new("RGB", (width, 6000))
    draw = ImageDraw.Draw(page)
    left = top = high = 0
    for item in items:
        scene, layer, box = item.split(":")
        x, y, w, h = map(int, box.split(","))
        d = Dump(folder, scene)
        im = d.image(d.obj() if layer == "obj" else d.bg(int(layer))).crop((x, y, x + w, y + h))
        im = im.resize((w * zoom, h * zoom), Image.NEAREST)
        if left + im.width > width:
            left, top, high = 0, top + high + 4, 0
        draw.text((left, top), f"{scene} {layer}", fill=(255, 255, 0))
        page.paste(im, (left, top + 12))
        left += im.width + 6
        high = max(high, im.height + 12)
    page.crop((0, 0, width, top + high)).save(out)


def main():
    from PIL import Image
    if len(sys.argv) > 4 and sys.argv[1] == "montage":
        return montage(sys.argv[2], sys.argv[4:], sys.argv[3])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("scene")
    ap.add_argument("layer")
    ap.add_argument("out")
    ap.add_argument("--crop", nargs=4, type=int, default=[0, 0, 256, 224])
    ap.add_argument("--zoom", type=int, default=3)
    ap.add_argument("--ids", action="store_true")
    a = ap.parse_args()
    d = Dump(a.dir, a.scene)
    x, y, w, h = a.crop
    px = d.obj() if a.layer == "obj" else d.bg(int(a.layer))
    im = d.image(px).crop((x, y, x + w, y + h))
    im.resize((w * a.zoom, h * a.zoom), Image.NEAREST).save(a.out)
    if a.ids and a.layer == "obj":
        for s in d.sprites():
            if x <= s[0] < x + w and y <= s[1] < y + h:
                print("x %d y %d size %d tile %03X pal %d attr %02X" % s)
    elif a.ids:
        for cy in range(y // 8, (y + h) // 8):
            print("%2d:" % cy, " ".join("%04X" % d.cell(int(a.layer), cx, cy) for cx in range(x // 8, (x + w) // 8)))


if __name__ == "__main__":
    main()
