"""The redrawn graphics: one function per screen of the survey (docs/re/graphics.md), text from script/graphics.json.

    apply(rom, blocks) -> (rom with code and frame patches, blocks)      build.py calls it between unpack and pack

tools/art.py puts pictures into tiles, maps and sprites; tools/letters.py draws lettering in the game's own colours.
"""
import functools
import json
import pathlib

import letters
from art import Art, Screen, Tiles

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "script" / "graphics.json"


@functools.cache
def texts():
    return {e["id"]: e["en"] for e in json.loads(SCRIPT.read_text(encoding="utf-8"))["entries"]}


# ---- lettering classes: colour numbers as in the original lettering (sampled from the screens) ----

def heading(s, gap=1):
    """Pink heading with a black outline and a flat drop shadow, 3 tile rows."""
    return letters.style(letters.text(s, "title", gap), 5, outline=1, corner=2, middle=7, shadow=15, drop=(0, 4), wide=1)


def item(s, gap=1, font="title"):
    """Menu line: four steps from top to bottom, light outline. The palette (picked or not) makes the colours."""
    return letters.style(letters.text(s, font, gap), [7] * 3 + [8] * 3 + [9] * 3 + [10], outline=11, corner=6)


def middle(pic, left, right):
    """x that centres a picture between two px positions."""
    return (left + right - len(pic[0])) // 2


HEAD_TOP = 0  # a heading's outline starts at the first row of its 3 tile rows


def head(screen, name, left, right, y, attr=0, sheet=0):
    pic = heading(texts()[name])
    screen.draw(pic, middle(pic, left, right), y * 8 + HEAD_TOP, attr, sheet)


def line(screen, name, x, y, attr, sheet=0):
    screen.draw(item(texts()[name]), x * 8 - 1, y * 8, attr, sheet)


# ---- screens ----

def menu(art):
    """Row 2. Map words get +0900: tiles 100-1FF are the lettering block, 200 and up a second one (no longer used)."""
    sheet = Tiles(art, art.own(0x6FD28, "56.0"))
    s = Screen(art, 0x6FB28, [(0, sheet), (0x100, Tiles(art, 0x715A4))])
    s.erase(7, 3, 18, 21)
    head(s, "menu.head", 56, 200, 3)
    for n, y in enumerate((10, 13, 16, 19, 22)):
        line(s, f"menu.{n}", 11, y, 0x400)
    art.place([s])
    # the highlight: 12 cells from column 11 (was 10 from 12), and ランキング no longer sits in the second block
    for at in (0x2A682, 0x2A697):
        art.patch(at, "a9 0c", "a9 0b")
    for at in (0x2A6AE, 0x2A6C4):
        art.patch(at, "a9 05", "a9 06")
    art.patch(0x2A6BD, "a9 0e", "a9 0d")
    art.patch(0x2A6D3, "a9 12", "a9 11")
    art.patch(0x2A738, "a9 4c", "a9 46")  # the cursor's x


def option(art):
    """Row 3. ステレオ / モノラル: 10x2 tiles each at fixed numbers, written by code ($82:B207)."""
    s = Screen(art, 0x72A1D, [(0, Tiles(art, art.own(0x6FD28, "58.0")))])
    s.erase(6, 5, 20, 3)
    head(s, "option.head", 48, 208, 5)
    art.place([s])
    values = Tiles(art, 0x72AA8)
    for name, first in (("option.stereo", 0x40), ("option.mono", 0x60)):
        pic = letters.blank(80, 16)
        letters.paste(pic, item(texts()[name])[:16], 0, 0)
        values.draw(first, pic)


def level(art):
    """Row 4."""
    s = Screen(art, 0x40B58, [(0, Tiles(art, art.own(0x6FD28, "5A.0")))])
    s.erase(7, 4, 18, 3)
    head(s, "level.head", 56, 200, 4)
    art.place([s])


def ura_who(art):
    """Row 13, players."""
    s = Screen(art, 0x4EFEB, [(0, Tiles(art, art.own(0x6FD28, "29.1")))])
    s.erase(11, 2, 10, 3)
    s.resize(6, 2, 20, 3)
    head(s, "ura.who", 48, 208, 2)
    art.place([s])


def ura_rules(art):
    """Row 13, rules. Values are 16x16 quads: table 51FD2 has 4 tiles for each, code picks 1 (wins) or 3 (timer) of them."""
    sheet = Tiles(art, art.own(0x6FD28, "2B.1"))
    s = Screen(art, 0x51F16, [(0, sheet)])
    s.erase(8, 6, 16, 3)
    s.erase(10, 14, 8, 2)
    s.erase(10, 17, 6, 2)
    s.resize(6, 6, 20, 13)
    head(s, "ura.rules", 48, 208, 6)
    line(s, "ura.wins", 10, 14, 0x800)
    line(s, "ura.time", 10, 17, 0x400)
    quads = 0x51FD2
    digits = set(art.rom[quads:quads + 5 * 4])
    art.place([s], keep=[(sheet, digits)])
    for v in range(4):
        pic = letters.blank(48, 16)
        s = texts()[f"ura.time.{v}"]
        word = item(s, font="narrow" if s == "Normal" else "title")[:16]
        letters.paste(pic, word, middle(word, 0, 48), 0)  # under the number of wins, as the original's three letters
        for q in range(3):
            tiles = [sheet.alloc([row[q * 16 + x:q * 16 + x + 8] for row in pic[y:y + 8]]) for y in (0, 8) for x in (0, 8)]
            at = quads + (5 + v * 3 + q) * 4
            art.patch(at, art.rom[at:at + 4].hex(), bytes(tiles).hex())


def again_and_puzzle(art):
    """Rows 16 and 17. Both menus take their tiles from one block; each gets its own copy. Load's puzzle number is code-
    drawn: tiles 170-179, 17F (heads) and 180-189, 18F."""
    s = Screen(art, 0x5ACD1, [(0, Tiles(art, art.own(0x5ADCB, "37.0")))])
    s.erase(11, 6, 10, 13)
    s.resize(9, 6, 14, 13)
    head(s, "again.head", 72, 184, 6)
    line(s, "again.0", 13, 14, 0x800)
    line(s, "again.1", 13, 17, 0x400)
    art.place([s])

    sheet = Tiles(art, art.own(0x5ADCB, "79.0"))
    s = Screen(art, 0x5E060, [(0, sheet)])
    s.erase(11, 5, 11, 3)
    for n, y in enumerate((12, 15, 18, 21)):
        s.erase(12, y, 8 if n == 1 else 10, 2)
    s.resize(9, 5, 14, 18)
    head(s, "puzzle.head", 72, 184, 5)
    for n, y in enumerate((12, 15, 18, 21)):
        s.draw(item(texts()[f"puzzle.{n}"]), 96, y * 8, 0x400)
    digits = {r + n for r in (0x70, 0x80) for n in (*range(10), 15)}
    art.place([s], keep=[(sheet, digits)])


def puzzle_select(art):
    """Row 18. Code builds each line: 8 label tiles 58-5F / 68-6F, then the number."""
    sheet = Tiles(art, art.own(0x5D202, "77.0"))
    s = Screen(art, 0x5D122, [(0, sheet)])
    s.erase(6, 4, 20, 3)
    head(s, "select.head", 48, 208, 4)
    art.place([s], keep=[(sheet, range(0x30, 0x70))])
    pic = letters.blank(64, 16)
    letters.paste(pic, item(texts()["select.puzzle"])[:16], 0, 0)
    sheet.draw(0x58, pic)


def puzzle_password(art):
    """Row 19: large bevelled lettering."""
    s = Screen(art, 0x5E4EA, [(0, Tiles(art, art.own(0x5E58F, "7B.0")))])
    s.erase(8, 3, 16, 4)
    pic = letters.trim(letters.style(letters.text(texts()["password.head"], "big", 1), letters.bevel(5, 4, 3, 2), outline=1,
                                     shadow=6, drop=(0, 5), wide=1))
    s.draw(pic, middle(pic, 64, 192), 24)
    art.place([s])


# the name entry's keys: 6 rows of 5 + 5 letters ("_" = space, "$" = END); cell numbers in tbl/cells_en.tbl
KEYS = ("ABCDEFGHIJ", "KLMNOPQRST", "UVWXYZ.!?-", "abcdefghij", "klmnopqrst", "uvwxyz&♥_$")
END = 0x38


@functools.cache
def cells():
    """Letter -> number of its 16x16 cell."""
    lines = (ROOT / "tbl" / "cells_en.tbl").read_text(encoding="utf-8").splitlines()
    table = {v: int(k, 16) for k, _, v in (x.partition("=") for x in lines if x and x[0] != "#") if len(v) == 1}
    return {c: n for c, n in table.items() if c not in ("終", " ")} | {"$": END}


def cell_picture(c):
    mask = {"_": lambda: letters.text("_", "narrow"), "$": lambda: letters.text("end", "narrow", 1)}.get(
        c, lambda: letters.text(c, "title"))()
    pic = letters.style(mask, letters.bevel(8, 8, 6, 5), outline=1)
    out = letters.blank(16, 16)
    letters.paste(out, pic[:16], (16 - len(pic[0])) // 2, 0)
    return out


def rank_title(screens, sheet_of):
    """Row 9: the four headings; "Same Game Rankings" sits at one position within its tiles, so they share it."""
    for n, s in enumerate(screens):
        x, y, w, h = s.x, s.y, s.w, s.h
        s.erase(x, y, w, h)
        s.resize(2, 2, 28, 3)
        text = texts()[f"rank.head.{n}"]
        pic = heading(text)
        before = len(pic[0]) - len(heading(text.partition(" ")[2])[0])
        px = middle(pic, 0, 256)
        px += min(range(-4, 4), key=lambda d: ((px + d + before) % 8 != sheet_of, abs(d)))
        s.draw(pic, px, 16, 0)


def ranking(art):
    """Rows 9 to 12. Two screens (name entry, ranking) share the alphabet block 4A0B6 and have a copy each of the headings
    and digits (4B997, 4891E)."""
    # row 11: the alphabet, its keyboard and the keyboard's cell table
    alphabet = Tiles(art, 0x4A0B6)
    for n in range(len(alphabet.tiles)):
        alphabet.put(n, letters.blank(8, 8))
    for c, n in cells().items():
        alphabet.draw(n // 8 * 32 + n % 8 * 2, cell_picture(c))
    entry = Tiles(art, 0x4B997)
    s = Screen(art, 0x4CFB6, [(0x100, entry)])
    s.erase(11, 2, 10, 3)
    s.erase(5, 12, 22, 12)
    table = bytearray()
    for r, keys in enumerate(KEYS):
        for i, c in enumerate(keys):
            n, x, y = cells()[c], 5 + 2 * (i + (i > 4)), 12 + 2 * r
            tile = n // 8 * 32 + n % 8 * 2
            for q in range(4):
                s.words[x + q % 2, y + q // 2] = 0x800 | tile + q % 2 + q // 2 * 16
            table += b"\0" * (i == 5) + bytes([0 if c == "_" else n])
    art.patch(0x2A8B5, art.rom[0x2A8B5:0x2A8B5 + 66].hex(), table.hex())
    art.patch(0x2A873, art.rom[0x2A873:0x2A873 + 66].hex(), (b"\0" * 5 + b"\1" + b"\0" * 5).hex() * 6)
    s.resize(5, 2, 22, 22)
    head(s, "name.head", 40, 216, 2)
    digits = {r + n for r in (0xD0, 0xE0) for n in range(10)}
    art.place([s], keep=[(entry, set(range(0xA0, 0xF0)))])

    # rows 9 and 10: headings and 1st to 5th
    sheet = Tiles(art, 0x4891E)
    heads = [Screen(art, k, [(0x100, sheet)]) for k in (0x4D2A5, 0x4D217, 0x4D335, 0x48875)]
    rank_title(heads, 3)
    numbers = [Screen(art, k, [(0x100, sheet)]) for k in (0x4D87A, 0x4D5E6)]
    for s, x in zip(numbers, (5, 5)):
        for n, word in enumerate(texts()["rank.place"].split()):
            s.erase(x + 2, 10 + 2 * n, 3, 2)
            s.draw(letters.style(letters.text(word[1:], "title", 1), 14, corner=15), (x + 2) * 8, 80 + 16 * n + 3, 0xC00)
    art.place(heads + numbers, keep=[(sheet, digits)])

    # row 12: sprites
    sheet = Tiles(art, 0x4D955)
    sheet.grow(256)
    table, old = 0x1CC5, {n: None for n in (24, 25, 26)}
    for n in old:
        old[n], palette = art.sprites(table, n)
        sheet.release(art.footprint(old[n]))
        old[n] = palette
    pic = letters.style(letters.text(texts()["rank.password"], "title", 1), letters.bevel(4, 5, 3, 2), outline=1)
    art.frame(table, 24, art.cover(sheet, pic, -112, 64), old[24])
    for n, name in ((25, "rank.score"), (26, "rank.left")):
        pic = letters.style(letters.text(texts()[name], "title", 1), letters.bevel(13, 14, 13, 10), outline=1)
        art.frame(table, n, art.cover(sheet, pic, -(len(pic[0]) // 2), -80), old[n])


def button(sheet, first, name, ink, shadow, width=64):
    """A 16 px high button with its text (message font) replaced: what is left of a row without the old text is its plate."""
    pic = [sum((sheet.tiles[first + r // 8 * 16 + c][r % 8] for c in range(8)), []) for r in range(16)]
    for y, row in enumerate(pic):
        rest = [v for v in row if v not in (ink, shadow)]
        plate = max(set(rest), key=rest.count) if rest else 0
        if y in (0, 15):
            continue
        pic[y] = [plate if v in (ink, shadow) else v for v in row]
        if width > 64:
            pic[y] = [plate] * width
    if width > 64:
        pic[0], pic[15] = [pic[0][20]] * width, [pic[15][20]] * width
    text = letters.trim(letters.style(letters.text(texts()[name], "message", 1), ink, shadow=shadow, drop=(1, 1)))
    letters.paste(pic, text, (width - len(text[0])) // 2, min(3, 16 - len(text)))
    return pic


def buttons(art):
    """Rows 5 and 6: sprites whose tiles are repainted where they are; and the pieces heading."""
    sheet = Tiles(art, 0x4246D)
    for name, first in (("level.0", 0x60), ("level.1", 0x68), ("level.2", 0x90), ("level.3", 0xA8)):
        sheet.draw(first, button(sheet, first, name, 4, 15))
    sheet = Tiles(art, 0x432E1)
    sheet.release(sheet.blanks())  # none of them is in a frame (11 to 15)
    pic, title = letters.blank(128, 24), heading(texts()["piece.head"])
    letters.paste(pic, title[:24], (128 - len(title[0])) // 2, 0)
    sheet.draw(0, pic)
    # the wide button: 72 px of text in front of the plate instead of 64 in the middle of it
    pics = [(button(sheet, first, name, 12, 14, 72), first, frames)
            for name, first, frames in (("piece.loose", 0x30, (11, 12, 13)), ("piece.joined", 0x38, (14, 15)))]
    sheet.release(range(0x30, 0x50))
    for pic, first, frames in pics:
        text = art.cover(sheet, pic, -36, 32)
        for n in frames:
            old, palette = art.sprites(0x1CC5, n)
            rest = [s for s in old if not (s[2] == 32 and first <= s[3] < first + 8)]
            art.frame(0x1CC5, n, text + rest, palette)


def banner(art, sheet, table, n, pic, x, y, first=0, spare=()):
    """A frame that is all lettering: its old tiles (and `spare` ones) take the new picture."""
    old, palette = art.sprites(table, n)
    sheet.release(art.footprint(old, first))
    sheet.release(spare)
    art.frame(table, n, art.cover(sheet, pic, x, y, 0, first), palette)


def round_end(art):
    """Rows 7 and 8: もうとれません over the board, パーフェクト on an arc over the globe."""
    sheet = Tiles(art, 0x47472)
    sheet.grow(256)
    pic = letters.trim(letters.style(letters.text(texts()["end.none"], "round", 1), letters.bevel(5, 3, 6, 7), outline=2))
    banner(art, sheet, 0x1CC5, 22, pic, -(len(pic[0]) // 2) + 1, -76, 0x100)

    flat = letters.pad(letters.text("*", "arch"), 1, 1, 1, 8)
    pic = letters.style(flat, letters.bevel(6, 6, 6, 6))
    pic = [row[:] for row in pic]
    h, w = len(pic), len(pic[0])
    out = letters.blank(w, h)
    for y in range(h):
        for x in range(w):
            if pic[y][x]:
                up, left = not pic[y - 1][x], not pic[y][x - 1]
                out[y][x] = 1 if up and left else 3 if left and not pic[y - 1][x - 1] and pic[y - 1][x] else 6
            elif any(y >= k and pic[y - k][x] for k in range(1, 8)):
                out[y][x] = 4
    out = letters.trim(out)
    banner(art, Tiles(art, 0x461A8), 0x1CC5, 18, out, -(len(out[0]) // 2) + 4, -112)


def com_plates(art):
    """Row 14: COM with its strength on a green plate; new lettering lies over a blank lower half of the plate."""
    sheet = Tiles(art, 0x4F108)
    sheet.grow(256)
    table = 0x378A
    frames, area = {}, set()
    for n in (2, 3, 4):
        old, palette = art.sprites(table, n)
        text = [s for s in old if 16 <= s[1] < 48 and s[2] >= 16]
        frames[n] = [s for s in old if s not in text], palette
        area |= art.footprint(text)
    for n in frames:
        area -= art.footprint(frames[n][0])
    sheet.release(area)
    lower = sheet.alloc16([[10] * 16] * 13 + [[9] * 16, [8] * 16, [7] * 16])
    for n, name in ((2, "ura.com.0"), (3, "ura.com.1"), (4, "ura.com.2")):
        rest, palette = frames[n]
        pic = letters.trim(letters.style(letters.text(texts()[name], "title", 1), letters.bevel(4, 4, 4, 4), shadow=5,
                                         drop=(1, 1)))
        plate = [(8, 16, 16, lower), (8, 32, 16, lower)]
        art.frame(table, n, art.cover(sheet, pic, 32 - len(pic[0]) // 2, 15) + rest + plate, palette)


def small(name, ink, shadow, fill=0, w=0, h=0, top=0, left=0):
    """Small text in the message font with a 1 px shadow; with `w` and `h` on a plate of colour `fill`."""
    pic = letters.style(letters.text(texts()[name], "message", 1), ink, shadow=shadow, drop=(1, 1))
    x, _, width, _ = letters.box(pic)
    pic = [row[x:x + width] for row in pic]
    if not w:
        return pic
    out = [[fill] * w for _ in range(h)]
    for j, row in enumerate(pic):
        for i, v in enumerate(row, left):
            if v and 0 <= j + top < h and i < w:
                out[j + top][i] = v
    return out


def pause(art):
    """Row 15: frames 0 to 15 of table 1621: 3 lines, 2 lines, 3 lines with パスワード, two for each cursor position."""
    sheet, first, table = Tiles(art, 0x52056), 0x60, 0x1621
    layouts = [(range(0, 6), (("pause.again", -56), ("pause.next", -40), ("pause.quit", -24))),
               (range(6, 10), (("pause.again", -48), ("pause.quit", -32))),
               (range(10, 16), (("pause.again", -56), ("pause.quit", -40), ("pause.password", -24)))]
    frames = {n: art.sprites(table, n) for numbers, _ in layouts for n in numbers}
    for old, _ in frames.values():
        sheet.release(art.footprint([s for s in old if s[3] != 0x60], first))
    sheet.release(sheet.blanks())
    for numbers, lines in layouts:
        for n in numbers:
            old, palette = frames[n]
            new = [s for s in old if s[3] == 0x60]  # the cursor
            for name, y in lines:
                attr = next(s[0] for s in old if s[2] == y and s[3] != 0x60) & ~9
                pic = small(name, 1, 2)
                if len(pic[0]) % 8 == 1:  # the last column has only shadow: not worth two of the 40 tiles
                    pic = [row[:-1] for row in pic]
                new += art.cover(sheet, pic, -8, y + 1, attr, first, least=5)
            art.frame(table, n, new, palette)

    # row 23: the password under the pause menu
    sheet = Tiles(art, 0x65D75)
    sheet.release(sheet.blanks())
    pic = letters.trim(letters.style(letters.text(texts()["pause.code"], "title", 1), letters.bevel(5, 4, 4, 2), outline=1))
    banner(art, sheet, table, 16, pic, -(len(pic[0]) // 2), -8, first)


def board(art):
    """Row 20: labels of 4x2 tiles at fixed numbers; the map has 問題, code writes the others."""
    sheet = Tiles(art, 0x8A289)
    sheet.draw(0x6A, small("board.puzzle", 1, 2, 9, 32, 16, 2))
    for name, first in (("board.left", 0x01), ("board.link", 0x05), ("board.score", 0x09)):
        sheet.draw(first, small(name, 3, 2, 11, 32, 16, 2, 3))


def cards(art):
    """Rows 21 and 22: the captions of the つめがめ cards, a colour set for each ten; パーフェクト in rainbow rows."""
    sheet, table = Tiles(art, 0x61133), 0x2F61
    captions = ((12, "card.10", 3, 2, 1), (13, "card.20", 9, 8, 7), (14, "card.30", 6, 5, 4), (15, "card.40", 12, 11, 10))
    for n, *_ in captions:
        sheet.release(art.footprint(art.sprites(table, n)[0]))
    for n, name, light, core, dark in captions:
        pic = letters.trim(letters.style(letters.text(texts()[name], "title", 1), letters.bevel(core, light, core, dark),
                                         outline=14, shadow=15, drop=(0, 2)))
        art.frame(table, n, art.cover(sheet, pic, -(len(pic[0]) // 2), -72), art.sprites(table, n)[1])

    sheet = Tiles(art, 0x62926)
    sheet.grow(256)
    mask = letters.text(texts()["card.perfect"], "huge", 1)
    top = letters.box(mask)[1]
    rows = [2] * top + [2 + min(12, y * 13 // 28) for y in range(len(mask))]
    pic = letters.trim(letters.style(mask, rows, outline=1, shadow=15, drop=(0, 6), wide=1))
    banner(art, sheet, table, 17, pic, -(len(pic[0]) // 2), -88)


def errors(art):
    """Rows 24 to 26: 2bpp text on a blue screen, two tile rows a line. Nothing else is in VRAM: room for 512 tiles."""
    sheet = Tiles(art, 0x67A66, bpp=2)
    sheet.grow(512)
    screens = []
    for key, name, rows in ((0x68158, "err.rom", (9, 13, 17)), (0x68336, "err.memory", (9, 13, 17)),
                            (0x682B3, "err.controller", (12, 15))):
        s = Screen(art, key, [(0, sheet)])
        s.erase(s.x, s.y, s.w, s.h)
        s.resize(3, rows[0], 26, rows[-1] + 2 - rows[0])
        lines = [letters.style(letters.text(t, "message", 1), 3) for t in texts()[name].split("\n")]
        left = middle(max(lines, key=lambda p: len(p[0])), 0, 256)
        for y, pic in zip(rows, lines):
            s.draw(pic, left, y * 8)
        screens.append(s)
    art.place(screens)


def title(art):
    """Row 1: the two red boxes beside the logo 鮫亀 (which stays, decision D5). 8bpp, 768 tiles in three blocks."""
    red, soft, white = 0x51, 0x53, 0x5D
    sheets = [Tiles(art, k, bpp=8) for k in (0x68C66, 0x6ABAA, 0x6CE41)]
    s = Screen(art, 0x68552, [(256 * k, sheet) for k, sheet in enumerate(sheets)])
    s.words[6, 19] = s.words[6, 19] & 0xFC00 | 0x1EB  # was 236: the shade of two skin pixels; frees the last tile we need
    count = {}
    for word in s.words.values():
        count[word & 0x3FF] = count.get(word & 0x3FF, 0) + 1
    for k, sheet in enumerate(sheets):
        sheet.release({n for n in range(256) if 256 * k + n not in count and 256 * k + n > 0})  # 4 doubles of others
    for name, x, y in (("title.same", 104, 16), ("title.game", 130, 46)):  # each box: 25 px of red, 30 high
        word = texts()[name]
        rows = [letters.trim(letters.text(word[i:i + 2], "title", 1)) for i in (0, 2)]
        mask = letters.blank(25, 30)
        for i, m in enumerate(rows):
            letters.paste(mask, m, (25 - len(m[0])) // 2, 1 + (y == 16) + 13 * i)
        pic = letters.style(mask, white, outline=red, corner=soft)
        pic = [row[1:26] for row in pic[1:31]]
        cells = {}
        for j in range(30):
            for i in range(25):
                cx, cy = (x + i) // 8, (y + j) // 8
                if (cx, cy) not in cells:
                    n = s.words[cx, cy] & 0x3FF
                    cells[cx, cy] = [row[:] for row in sheets[n // 256].tiles[n % 256]]
                cells[cx, cy][(y + j) % 8][(x + i) % 8] = pic[j][i] or red
        for cell, tile in cells.items():
            n = s.words[cell] & 0x3FF
            if count[n] == 1:
                sheets[n // 256].put(n % 256, tile)
            elif sheets[n // 256].tiles[n % 256] != tile:
                count[n] -= 1
                k, sheet = next((k, t) for k, t in enumerate(sheets) if t.free)
                s.words[cell] = s.words[cell] & 0xFC00 | 256 * k + sheet.alloc(tile)


# ---- wallpapers: big letters over a pattern of SAME GAME / URA GAME / TSUME GAME ----

BLUE, YELLOW, GREEN, ORANGE = (10, 8, 7, 9), (14, 12, 11, 13), (10, 8, 7, 9), (14, 12, 11, 6)  # core, low rows, ring, edge
PLAIN = (4, 5, 15)  # the pattern's own colours

# tile block, maps, repeat of the pattern (width in px; what each 32 px further down adds), {text: [(x, y, colours)]} with
# the top left corner of each old 32x32 or 30x30 letter; a map cell with a palette is a window, not wallpaper
WALLS = (
    (0x4022C, (0x40000, 0x4090D, 0x4D3DE, 0x4D640, 0x6F87E, 0x7280A), 88, 0, {
        "wall.same": [(x, y, ORANGE) for x, y in ((32, 8), (160, 8), (64, 104), (192, 104), (32, 168), (160, 168))],
        "wall.game": [(x, y, GREEN) for x, y in ((96, 24), (224, 24), (0, 88), (128, 88), (96, 184), (224, 184))]}),
    (0x5053A, (0x50151, 0x55E16, 0x5A972, 0x4EC7F, 0x51BDF), 88, 64, {
        "wall.u": [(227, -14, BLUE), (67, 2, BLUE), (227, 50, BLUE), (99, 82, YELLOW), (131, 162, BLUE), (3, 194, YELLOW),
                   (227, 242, BLUE)],
        # the first one 16 px left of ら: its A filled the gap of the round heading, "1 WIN A MATCH"
        "wall.ra": [(83, 17, YELLOW), (131, 97, BLUE), (3, 129, YELLOW), (163, 177, YELLOW), (35, 209, BLUE)],
        "wall.ga": [(129, 1, BLUE), (1, 33, YELLOW), (161, 81, YELLOW), (33, 113, BLUE), (193, 161, BLUE), (65, 193, YELLOW)],
        "wall.me": [(162, 18, YELLOW), (34, 50, BLUE), (194, 98, BLUE), (66, 130, YELLOW), (226, 178, YELLOW),
                    (98, 210, BLUE)]}),
    (0x5BAC5, (0x60D3B, 0x5CD93, 0x5DCFE, 0x5E144), 96, 0, {
        "wall.tsu": [(64, 3, BLUE), (224, 51, BLUE), (96, 83, YELLOW), (128, 163, BLUE), (0, 195, YELLOW), (192, 227, YELLOW)],
        "wall.ga2": [(129, 1, BLUE), (1, 33, YELLOW), (161, 81, YELLOW), (33, 113, BLUE), (193, 161, BLUE), (65, 193, YELLOW)],
        "wall.me2": [(226, -14, BLUE), (98, 18, YELLOW), (162, 18, YELLOW), (34, 50, BLUE), (194, 98, BLUE), (2, 130, YELLOW),
                     (66, 130, YELLOW), (226, 178, YELLOW), (162, 178, YELLOW), (34, 210, BLUE), (98, 210, BLUE),
                     (226, 242, BLUE)]}),
)


def wall_letters(text, colours):
    """One or two lines of letters with a dark ring and a 2 px light edge."""
    core, low, ring, edge = colours
    lines = text.split("\n")
    font = "round" if len(lines) == 1 and len(text) < 3 else "title"
    masks = [letters.trim(letters.text(t, font, 1)) for t in lines]
    w = max(len(m[0]) for m in masks) + 6
    out = letters.blank(w, sum(map(len, masks)) + 2 * (len(masks) - 1) + 6)
    y = 3
    for m in masks:
        for j, row in enumerate(m):
            for i, v in enumerate(row, (w - len(m[0])) // 2):
                if v:
                    out[y + j][i] = low if j * 2 >= len(m) else core
        y += len(m) + 2
    mask = [[int(v > 0) for v in row] for row in out]
    for colour, near in ((ring, letters.NEAR4), (edge, letters.NEAR8), (edge, letters.NEAR4)):
        grown = letters.grow(mask, near)
        for a, b, c in zip(out, mask, grown):
            a[:] = [colour if g and not m else v for v, m, g in zip(a, b, c)]
        mask = grown
    return out


def snap(at, size):
    """The place nearest to `at`, 3 px away at most, where `size` px cover the fewest tiles: a letter's tiles lose the
    pattern around it, so one px over an edge would blank a whole row of SAME GAME."""
    return min(range(at - 3, at + 4), key=lambda a: ((a + size - 1) // 8 - a // 8, abs(a - at)))


def wallpaper(art, block, maps, width, shift, stamps):
    """Rows 27 to 29. The maps of a wallpaper agree on the picture of each cell; windows cover other parts of it in each."""
    sheet = Tiles(art, block)
    screens = [Screen(art, k, [(0, sheet)]) for k in maps]
    old = [[-1] * 256 for _ in range(256)]
    used, elsewhere = {}, set()
    for s in screens:
        for (cx, cy), word in s.words.items():
            if word & 0x1C00:
                elsewhere.add(word & 0x3FF)
    for s in screens:
        for (cx, cy), word in s.words.items():
            n = word & 0x3FF
            if word & 0x1C00 or n in elsewhere:
                continue
            used.setdefault((cx, cy), []).append((s, n))
            if len(used[cx, cy]) == 1:
                for y, row in enumerate(sheet.tiles[n]):
                    old[cy * 8 + y][cx * 8:cx * 8 + 8] = row
    # the pattern without letters: what most of its repeats show
    votes = {}
    for y in range(256):
        for x in range(256):
            if old[y][x] in PLAIN:
                votes.setdefault((y % 32, (x - shift * (y // 32)) % width), []).append(old[y][x])
    pattern = {k: max(set(v), key=v.count) for k, v in votes.items()}
    new = [[pattern[y % 32, (x - shift * (y // 32)) % width] for x in range(256)] for y in range(256)]
    touched = {(cx, cy) for cy in range(32) for cx in range(32)
               if any(v not in PLAIN for row in old[cy * 8:cy * 8 + 8] for v in row[cx * 8:cx * 8 + 8])}
    for name, spots in stamps.items():
        for x, y, colours in spots:
            pic = wall_letters(texts()[name], colours)
            px, py = snap(x + 15 - len(pic[0]) // 2, len(pic[0])), snap(y + 15 - len(pic) // 2, len(pic))
            ink = [(px + i, py + j, v) for j, row in enumerate(pic) for i, v in enumerate(row)
                   if v and 0 <= px + i < 256 and 0 <= py + j < 256]
            # no pattern in the letters' own tiles: like this the same letters elsewhere can share them (256 is the limit)
            for cx, cy in {(a // 8, b // 8) for a, b, _ in ink}:
                touched.add((cx, cy))
                for row in new[cy * 8:cy * 8 + 8]:
                    row[cx * 8:cx * 8 + 8] = [v if v not in PLAIN else PLAIN[-1] for v in row[cx * 8:cx * 8 + 8]]
            for a, b, v in ink:
                new[b][a] = v
    keep = elsewhere | {n for cell, users in used.items() if cell not in touched for _, n in users}
    sheet.release({n for users in used.values() for _, n in users} - keep)
    for n in sorted(keep):
        sheet.made.setdefault(tuple(map(tuple, sheet.tiles[n])), n)
    for cx, cy in sorted(touched):
        if (cx, cy) in used:
            n = sheet.alloc([row[cx * 8:cx * 8 + 8] for row in new[cy * 8:cy * 8 + 8]])
            for s, _ in used[cx, cy]:
                s.words[cx, cy] = s.words[cx, cy] & 0x2000 | n


def wallpapers(art):
    for wall in WALLS:
        wallpaper(art, *wall)


ALL = (menu, option, level, ura_who, ura_rules, again_and_puzzle, puzzle_select, puzzle_password, ranking, buttons, round_end, com_plates, pause, board, cards,
       errors, title, wallpapers)


def apply(rom, blocks, only=ALL):
    art = Art(rom, blocks)
    for part in only:
        part(art)
    blocks = art.finish()
    return art.write(rom), blocks
