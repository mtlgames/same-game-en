"""Lettering for redrawn graphics: glyph sheets in font/*.txt, lines of text, and the game's lettering styles.

    python -X utf8 tools/letters.py make NAME FONT.ttf PX [--weight 700] [--width 100] [--ink 0.5] [--chars ...]
                                         draw a font once into font/NAME.txt (needs Pillow); fix glyphs there by hand
    python -X utf8 tools/letters.py show NAME OUT.png [TEXT]

The build reads only the sheets, never the .ttf, so it needs no Pillow and gives the same pixels everywhere.

Sheet: "@ rows R base B space S", then blocks like font/message.txt: "= " + characters and R rows of # and . in one column
per character. Row B is the last row of a capital letter. A glyph's ink fills its whole column; `text` puts the gaps in.

A picture is a list of rows of colour indices, 0 = clear. A mask is the same with 0 and 1.
"""
import argparse
import functools
import pathlib
import string
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "font"
CHARS = string.ascii_uppercase + string.ascii_lowercase + string.digits + "!?.,'&-:"


class LetterError(ValueError):
    pass


# ---- pictures ----

def blank(w, h):
    return [[0] * w for _ in range(h)]


def paste(dst, src, x, y):
    """Draw `src` on `dst`, clear pixels left out; ink outside `dst` is an error."""
    for j, row in enumerate(src):
        for i, v in enumerate(row):
            if v:
                if not (0 <= y + j < len(dst) and 0 <= x + i < len(dst[0])):
                    raise LetterError(f"ink at {x + i},{y + j} outside a picture of {len(dst[0])}x{len(dst)}")
                dst[y + j][x + i] = v


def box(pic):
    """(x, y, w, h) of the ink."""
    ys = [y for y, row in enumerate(pic) if any(row)]
    xs = [x for x in range(len(pic[0])) if any(row[x] for row in pic)]
    return (xs[0], ys[0], xs[-1] - xs[0] + 1, ys[-1] - ys[0] + 1) if ys else (0, 0, 0, 0)


def crop(pic, x, y, w, h):
    return [[pic[j][i] if 0 <= j < len(pic) and 0 <= i < len(pic[0]) else 0 for i in range(x, x + w)]
            for j in range(y, y + h)]


def trim(pic):
    return crop(pic, *box(pic))


def pad(mask, left, top, right, bottom):
    w = len(mask[0]) + left + right
    return ([[0] * w for _ in range(top)] + [[0] * left + row + [0] * right for row in mask]
            + [[0] * w for _ in range(bottom)])


# ---- glyph sheets ----

@functools.cache
def sheet(name):
    """({character: rows}, rows, base row, width of a space)"""
    lines = [ln for ln in (FONTS / f"{name}.txt").read_text(encoding="utf-8").splitlines() if ln]
    at = next(i for i, ln in enumerate(lines) if ln.startswith("@ "))
    head = lines[at].split()
    rows, base, space = int(head[2]), int(head[4]), int(head[6])
    out = {}
    for i in range(at + 1, len(lines), rows + 1):
        chars, body = lines[i].split()[1:], [ln.split() for ln in lines[i + 1:i + 1 + rows]]
        if not lines[i].startswith("= ") or len(body) != rows or any(len(r) != len(chars) for r in body):
            raise LetterError(f"{name}: block {lines[i]!r}: want {rows} rows of {len(chars)} columns")
        for c, column in zip(chars, zip(*body)):
            if len(set(map(len, column))) != 1 or set("".join(column)) - set("#."):
                raise LetterError(f"{name}: {c!r}: ragged rows or another character than # and .")
            out[c] = [[int(p == "#") for p in row] for row in column]
    return out, rows, base, space


@functools.cache
def message_sheet():
    """font/message.txt, the message engine's font, in the same form."""
    import msgfont
    return {c: [[int(p == "#") for p in row] for row in rows] for c, rows in msgfont.glyphs().items()}, 13, 9, 3


def text(s, font, gap=2, kern=()):
    """Mask of a line. `gap`: clear columns between letters; `kern`: {"Ta": -1} moves for pairs."""
    glyphs, rows, _, space = message_sheet() if font == "message" else sheet(font)
    kern = dict(kern)
    out = [[] for _ in range(rows)]
    last = ""
    for c in s:
        if c == " ":
            for row in out:
                row += [0] * space
            last = ""
            continue
        if c not in glyphs:
            raise LetterError(f"{font} has no {c!r}")
        lead = (gap if any(out[0:1]) or out[0] else 0) + kern.get(last + c, 0)
        for row, more in zip(out, glyphs[c]):
            if lead < 0:  # overlap: join the columns
                tail, keep = row[lead:], row[:lead]
                more = [a | b for a, b in zip(tail, more)] + more[-lead:]
                row[:] = keep + more
            else:
                row += [0] * lead + more
        last = c
    return out


# ---- styles ----

NEAR4 = ((0, -1), (-1, 0), (1, 0), (0, 1))
NEAR8 = NEAR4 + ((-1, -1), (1, -1), (-1, 1), (1, 1))


def grow(mask, near=NEAR4):
    h, w = len(mask), len(mask[0])
    return [[int(mask[y][x] or any(0 <= y + b < h and 0 <= x + a < w and mask[y + b][x + a] for a, b in near))
             for x in range(w)] for y in range(h)]


def bevel(core, light, dark, corner):
    """Fill lit from the top left: `light` and `dark` edges around `core`, `corner` where two dark edges meet."""
    def colour(ink):
        if not ink(0, 1) and not ink(1, 0) or not ink(0, 1) and not ink(-1, 0):
            return corner
        if not ink(0, 1) or not ink(1, 0):
            return dark
        return light if not ink(0, -1) or not ink(-1, 0) else core
    return colour


def style(mask, fill, outline=0, corner=0, middle=0, shadow=0, drop=(0, 0), wide=0, near=NEAR4):
    """Colour a mask: `fill` = colour, one per row from the top of the mask (the last one repeats) or bevel(); `outline` around
    it; `corner` on its convex corners; `middle` along the centre line of 3 px strokes; `shadow` = the outlined shape moved
    by `drop` and `wide` px wider on each side. The picture is 1 px larger on each side, plus the shadow's room."""
    dx, dy = drop
    side = (1 if outline else 0) + wide + abs(dx)
    top = 1 if outline else 0
    m = pad(mask, side, top, side, top + dy + 1)
    h, w = len(m), len(m[0])

    def ink(x, y):
        return 0 <= y < h and 0 <= x < w and m[y][x]
    body = grow(m, near) if outline else m
    out = blank(w, h)
    if shadow:
        cast = body
        for _ in range(wide):
            cast = grow(cast)
        for y in range(h):
            for x in range(w):
                a, b = x - dx, y - dy
                if 0 <= a < w and 0 <= b < h and cast[b][a]:
                    out[y][x] = shadow
    for y in range(h):
        for x in range(w):
            if m[y][x]:
                if callable(fill):
                    out[y][x] = fill(lambda a, b: ink(x + a, y + b))
                    continue
                v = fill if isinstance(fill, int) else fill[min(y - top, len(fill) - 1)]
                if corner and not (ink(x, y - 1) and ink(x, y + 1)) and not (ink(x - 1, y) and ink(x + 1, y)):
                    if any(not ink(x + a, y) and not ink(x, y + b) and ink(x - a, y) and ink(x, y - b)
                           for a in (-1, 1) for b in (-1, 1)):
                        v = corner
                if middle and all(ink(x + a, y + b) for a, b in NEAR4) and (
                        not (ink(x - 2, y) or ink(x + 2, y)) or not (ink(x, y - 2) or ink(x, y + 2))):
                    v = middle
                out[y][x] = v
            elif outline and body[y][x]:
                out[y][x] = outline
    return out


# ---- commands ----

def make(name, ttf, px, weight, width, level, chars, note):
    from PIL import Image, ImageDraw, ImageFont
    big = 8
    font = ImageFont.truetype(ttf, round(px * big))
    try:
        axes = font.get_variation_axes()
        font.set_variation_by_axes([weight if "eight" in str(a["name"]) else width for a in axes])
    except OSError:
        pass
    size = round(px * 2)
    found = {}
    base_y = round(px * 1.4)
    for c in chars:
        im = Image.new("L", (size * big, size * big), 0)
        ImageDraw.Draw(im).text((4 * big, base_y * big), c, fill=255, font=font, anchor="ls")
        cov = im.resize((size, size), Image.BOX)
        rows = [[int(cov.getpixel((x, y)) >= 255 * level) for x in range(size)] for y in range(size)]
        x, _, w, _ = box(rows)
        found[c] = [row[x:x + w] for row in rows]
    top = min(next(y for y, r in enumerate(g) if any(r)) for g in found.values())
    low = max(max(y for y, r in enumerate(g) if any(r)) for g in found.values())
    out = [f"# {note}", "# tools/letters.py reads it; glyphs may be edited by hand.", "",
           f"@ rows {low - top + 1} base {base_y - top - 1} space {round(px * 0.28)}", ""]
    todo = list(chars)
    while todo:
        part, used = [], 0
        while todo and used + len(found[todo[0]][0]) + 1 <= 116:
            used += len(found[todo[0]][0]) + 1
            part.append(todo.pop(0))
        out.append("= " + " ".join(part))
        for y in range(top, low + 1):
            out.append(" ".join("".join(".#"[v] for v in found[c][y]) for c in part))
        out.append("")
    (FONTS / f"{name}.txt").write_text("\n".join(out), encoding="utf-8", newline="\n")
    print(f"font/{name}.txt: {len(found)} glyphs, {low - top + 1} rows")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    m = sub.add_parser("make")
    m.add_argument("name")
    m.add_argument("ttf")
    m.add_argument("px", type=float)
    m.add_argument("--weight", type=int, default=700)
    m.add_argument("--width", type=int, default=100)
    m.add_argument("--ink", type=float, default=0.5, help="share of a pixel that must be covered")
    m.add_argument("--chars", default=CHARS)
    m.add_argument("--note", default="")
    s = sub.add_parser("show")
    s.add_argument("name")
    s.add_argument("out")
    s.add_argument("text", nargs="?", default="ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz 0123456789 !?")
    a = ap.parse_args()
    if a.command == "make":
        note = a.note or f"{pathlib.Path(a.ttf).name} at {a.px} px, weight {a.weight}, width {a.width} (docs/fonts.md)"
        return make(a.name, a.ttf, a.px, a.weight, a.width, a.ink, a.chars, note)
    from PIL import Image
    pic = text(a.text, a.name)
    im = Image.new("L", (len(pic[0]) + 4, len(pic) + 4))
    for y, row in enumerate(pic):
        for x, v in enumerate(row):
            im.putpixel((x + 2, y + 2), v * 255)
    im.resize((im.width * 3, im.height * 3), 0).save(a.out)


if __name__ == "__main__":
    sys.exit(main())
