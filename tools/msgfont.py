"""The English message font: font/message.txt -> glyphs and widths for the engine patch (asm/vwf.asm), and line widths.

    python -X utf8 tools/msgfont.py [OUT.png]     check the font, print its widths, draw it

`pixels(text)` is the one place that says how wide a line is: the lint and the box measurements use it, and
tests/test_vwf.py compares it with the engine's drawing in the emulator.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT = ROOT / "font" / "message.txt"
FIRST = 0x20
SPACE = 4      # advance of a space
NOTHING = 0x7F  # no ink, no advance: the engine prints it for the leading zeros of a number
TOP = 2        # cell row of a glyph's first row
ROWS = 13
WIDEST = 7     # px of ink: the 8th column is the shadow's
EXTRA = "♪♥→©"  # codes 80 and up

# file offsets inside the original font's place, 3E000-3EB70 (asm/vwf.asm has the same addresses)
AT, WIDTHS_AT, END = 0x3E000, 0x3E800, 0x3EB70


class FontError(ValueError):
    pass


def code(char):
    return 0x80 + EXTRA.index(char) if char in EXTRA else ord(char)


def glyphs():
    """{character: 13 rows of # and .}"""
    out = {}
    lines = [ln for ln in FONT.read_text(encoding="utf-8").splitlines() if ln]
    lines = lines[next(i for i, ln in enumerate(lines) if ln.startswith("= ")):]  # a row may start with "# " too
    for i in range(0, len(lines), ROWS + 1):
        head, rows = lines[i], [ln.split() for ln in lines[i + 1:i + 1 + ROWS]]
        chars = head.split()[1:]
        if not head.startswith("= ") or len(rows) != ROWS or any(len(r) != len(chars) for r in rows):
            raise FontError(f"block {head!r}: want {ROWS} rows of {len(chars)} columns")
        for c, column in zip(chars, zip(*rows)):
            if len(set(map(len, column))) != 1 or set("".join(column)) - set("#."):
                raise FontError(f"{c!r}: ragged rows or another character than # and .")
            if len(column[0]) > WIDEST:
                raise FontError(f"{c!r}: wider than {WIDEST} px")
            if c in out:
                raise FontError(f"{c!r} is drawn twice")
            out[c] = column
    wrong = set(out) ^ (set(map(chr, range(0x21, 0x7F))) | set(EXTRA))
    if wrong:
        raise FontError(f"missing or unknown characters: {''.join(sorted(wrong))}")
    return out


def pack():
    """(glyph bytes, 16 each from code 20; one advance byte per code)"""
    last = 0x80 + len(EXTRA)
    cells, widths = bytearray(16 * (last - FIRST)), bytearray(last - FIRST)
    widths[0] = SPACE
    for c, rows in glyphs().items():
        n = code(c) - FIRST
        widths[n] = len(rows[0]) + 1
        for y, row in enumerate(rows):
            cells[n * 16 + TOP + y] = int(row.replace("#", "1").replace(".", "0").ljust(8, "0"), 2)
    if AT + len(cells) > WIDTHS_AT or WIDTHS_AT + len(widths) > END:
        raise FontError("the font does not fit in the original's place")
    return bytes(cells), bytes(widths)


def write(rom):
    cells, widths = pack()
    rom[AT:END] = bytes(END - AT)
    rom[AT:AT + len(cells)] = cells
    rom[WIDTHS_AT:WIDTHS_AT + len(widths)] = widths


_widths = None


def pixels(text, numbers={"num2": "88", "num5": "88888"}):
    """Width of one line as drawn, codes left out, a number at its widest. Includes the last glyph's shadow."""
    global _widths
    _widths = _widths or pack()[1]
    text = re.sub(r"\{(\w+)\}", lambda m: numbers.get(m[1], ""), text)
    return sum(_widths[code(c) - FIRST] for c in text)


def picture(path, zoom=4):
    from PIL import Image
    cells, widths = pack()
    im = Image.new("RGB", (16 * 10, -(-len(widths) // 16) * 18), (40, 40, 90))
    for n, w in enumerate(widths):
        for y in range(16):
            for x in range(8):
                if cells[n * 16 + y] >> (7 - x) & 1:
                    im.putpixel((n % 16 * 10 + x + 1, n // 16 * 18 + y + 1), (255, 255, 255))
    im.resize((im.width * zoom, im.height * zoom), 0).save(path)


if __name__ == "__main__":
    advance = pack()[1]
    print("advance:", " ".join(f"{chr(FIRST + n) if n < 0x5F else EXTRA[n - 0x60:n - 0x5F]}{w}"
                               for n, w in enumerate(advance) if w))
    if len(sys.argv) > 1:
        picture(sys.argv[1])
