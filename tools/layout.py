"""Where the message engine puts a string, how much room it has, and the marker text for strings without English.

    lines(text)          [[(tile column, piece of text), ...] per line]: a new tile starts at a line, a menu item or a
                         colour change (asm/vwf.asm), everything else is packed pixel by pixel
    problems(entry)      what doesn't fit in the box of the entry (docs/boxes.tsv: width in px; LINES: lines)
    marker(entry)        "[id] The quick brown fox..." at the full width of every line, codes and menu items kept
"""
import functools
import pathlib
import re

import msgfont

ROOT = pathlib.Path(__file__).resolve().parent.parent
BOXES = ROOT / "docs" / "boxes.tsv"
LINES = {"goal": 4, "puzzle": 4, "editor": 7, "demo": 1}  # lines of 16 px that fit, measured (docs/re/text.md)
WAIT_X = 60   # a string that waits for a button: its blinking mark stands at 64 px on the last line, 4 px stay free
RING = 64     # tile slots: more tiles than this in one string overwrite its first ones
FILLER = "The quick brown fox jumps over the lazy dog. "
CODE = re.compile(r"(\{\w+\})")
COLOURS = {"{pal0}", "{pal1}", "{pal4}"}


@functools.cache
def widths():
    """{box: px} from docs/boxes.tsv; boxes measured in characters (staff roll, ranking) are left out."""
    rows = [ln.split("\t") for ln in BOXES.read_text(encoding="utf-8").splitlines() if ln and not ln.startswith("#")]
    return {r[0]: int(r[2]) for r in rows if r[1] == "px"}


def lines(text):
    out = []
    for line in text.removesuffix("{nl}").split("{nl}"):
        col, px, parts = 0, 0, []
        start = True
        for piece in filter(None, CODE.split(line)):
            if piece == "{item}" or (piece in COLOURS and px):
                col, px, start = col + -(-px // 8) + (piece == "{item}"), 0, True
            elif piece in ("{num2}", "{num5}") or not CODE.fullmatch(piece):
                if start:
                    parts.append((col, ""))
                    start = False
                parts[-1] = (parts[-1][0], parts[-1][1] + piece)
                px = msgfont.pixels(parts[-1][1])
        out.append(parts)
    return out


def ends(parts):
    """Right edge of a line in px."""
    return max((col * 8 + msgfont.pixels(s) for col, s in parts), default=0)


def waits(text):
    """The string ends with a button wait, whose mark stands on the last line."""
    return "{stay}" not in text and "{menu}" not in text


def problems(entry, text):
    box = entry["box"]
    if box not in widths():
        return
    rows = lines(text)
    if len(rows) > LINES[box]:
        yield f"{entry['id']}: {len(rows)} lines, the {box} box has room for {LINES[box]}"
    if re.search(r"\{item\}(?! )", text) or re.search(r"\{item\}", re.sub(r"(^|\{nl\})\{item\}", "", text)):
        yield f"{entry['id']}: a menu item opens its line and starts with a space, or the mark touches the text"
    for n, parts in enumerate(rows, 1):
        room = WAIT_X if n == len(rows) and waits(text) else widths()[box]
        if ends(parts) > room:
            yield f"{entry['id']}: line {n} is {ends(parts)} px wide, room for {room}: {''.join(s for _, s in parts)!r}"
    tiles = sum(-(-msgfont.pixels(s) // 8) for parts in rows for _, s in parts)
    if tiles > RING:
        yield f"{entry['id']}: {tiles} tiles, the engine has {RING}: the first letters would be overwritten"


def marker(entry):
    box, jp = entry["box"], entry["jp"]
    room = widths().get(box, widths()["puzzle"])
    head = f"[{entry['id']}] "
    used = 0
    rows = jp.removesuffix("{nl}").split("{nl}")
    tail = "{nl}" if jp.endswith("{nl}") else ""
    out = []
    for n, line in enumerate(rows, 1):
        pieces, seen = [], False
        for piece in filter(None, CODE.split(line)):
            if CODE.fullmatch(piece):
                pieces.append(piece)
            elif not seen:
                pieces.append(None)
                seen = True
        limit = WAIT_X if n == len(rows) and waits(jp) else room

        def width(s):
            return ends(lines("".join(s if p is None else p for p in pieces))[0])
        text = ""
        if seen:
            text, head = head or " " * ("{item}" in line), ""
            while width(more := text + FILLER[used % len(FILLER)]) <= limit:
                text = more
                used += 1
        out.append("".join(text if p is None else p for p in pieces))
    return "{nl}".join(out) + tail
