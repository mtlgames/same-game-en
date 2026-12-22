"""Put redrawn pictures back into the game: tile blocks, tilemaps and sprite frames (tools/gfx.py says what to draw).

    art = Art(rom, blocks)            blocks as rebuild.unpack gives them
    key = art.own(0x6FD28, "56.0")    a copy of a shared block for one resource record (record id . index, map.md)
    sheet = Tiles(art, key)           its tiles; `release` marks tiles whose old picture is gone, `alloc` reuses them
    screen = Screen(art, map key, [(first tile number, sheet)])
    screen.erase(x, y, w, h); screen.draw(picture, px, py, attr); art.place([screens], keep)
    art.frame(table, n, sheet, ...)   a sprite frame built anew from a picture
    art.patch(offset, old, new)       a few bytes of code or data
    art.blocks, art.write(rom)        the results, for rebuild.pack

Every step checks what it replaces: tiles still in use are never overwritten, a picture that doesn't fit is an error.
"""
from dataclasses import replace

import assets
import frames

FRAMES = (0x062F0, 0x07000)  # free space of bank $C0 for new sprite frames (not in rebuild.FREE)
NEW = 0x1000000              # keys of block copies: beyond the ROM, so rebuild.pack always finds them a place


class ArtError(ValueError):
    pass


def decode(data, n, bpp):
    o = n * bpp * 8
    out = []
    for y in range(8):
        planes = [data[o + 16 * (k // 2) + y * 2 + k % 2] for k in range(bpp)]
        out.append([sum((p >> (7 - x) & 1) << k for k, p in enumerate(planes)) for x in range(8)])
    return out


def encode(rows, bpp):
    out = bytearray(bpp * 8)
    for y, row in enumerate(rows):
        for x, v in enumerate(row):
            if v >> bpp:
                raise ArtError(f"colour {v} in a {bpp}bpp tile")
            for k in range(bpp):
                out[16 * (k // 2) + y * 2 + k % 2] |= (v >> k & 1) << (7 - x)
    return bytes(out)


def cut(pic, x, y, w=8, h=8):
    return [[pic[j][i] if 0 <= j < len(pic) and 0 <= i < len(pic[0]) else 0 for i in range(x, x + w)]
            for j in range(y, y + h)]


def clear(rows):
    return not any(map(any, rows))


class Tiles:
    def __init__(self, art, key, bpp=4):
        self.art, self.key, self.bpp = art, key, bpp
        data = art.blocks[key].data
        self.tiles = [decode(data, n, bpp) for n in range(len(data) // (bpp * 8))]
        self.free = set()
        self.made = {}  # picture -> tile number, of the tiles drawn here
        art.sheets.append(self)

    def grow(self, count):
        """Blank tiles up to `count` in all."""
        self.free |= set(range(len(self.tiles), count))
        self.tiles += [[[0] * 8 for _ in range(8)] for _ in range(count - len(self.tiles))]

    def release(self, numbers):
        numbers = set(numbers)
        self.free |= {n for n in numbers if 0 <= n < len(self.tiles)}

    def blanks(self):
        return {n for n, t in enumerate(self.tiles) if clear(t)}

    def put(self, n, rows):
        self.tiles[n] = [list(r) for r in rows]
        self.free.discard(n)

    def alloc(self, rows):
        name = tuple(map(tuple, rows))
        if name not in self.made:
            if not self.free:
                raise ArtError(f"no free tile left in block {self.key:X}")
            # singles first, so that 16x16 sprites still find four free tiles in a square
            square = {n + q for n in self.free if self.square(n) for q in (0, 1, 16, 17)}
            n = min(self.free - square or self.free)
            self.put(n, rows)
            self.made[name] = n
        return self.made[name]

    def square(self, n):
        return n % 16 != 15 and {n, n + 1, n + 16, n + 17} <= self.free

    def alloc16(self, rows):
        """A 16x16 sprite: tiles n, n+1, n+16, n+17."""
        name = tuple(map(tuple, rows))
        if name not in self.made:
            spot = next((n for n in sorted(self.free) if self.square(n)), None)
            if spot is None:
                raise ArtError(f"no free 16x16 sprite left in block {self.key:X}")
            for q, n in enumerate((spot, spot + 1, spot + 16, spot + 17)):
                self.put(n, cut(rows, q % 2 * 8, q // 2 * 8))
            self.made[name] = spot
        return self.made[name]

    def draw(self, first, pic, row=16):
        """A picture into tiles at fixed numbers: `first` is its top left tile, `row` tiles further down is the next row."""
        for y in range(-(-len(pic) // 8)):
            for x in range(-(-len(pic[0]) // 8)):
                self.put(first + y * row + x, cut(pic, x * 8, y * 8))

    def data(self):
        return b"".join(encode(t, self.bpp) for t in self.tiles)


class Screen:
    """A tilemap block. Positions are those of the screen, in tiles for the map and in px for pictures."""

    def __init__(self, art, key, sheets, empty=0):
        self.art, self.key, self.sheets, self.empty = art, key, sheets, empty
        b = art.blocks[key]
        self.x, self.y, self.w, self.h = b.head
        self.words = {(self.x + i % self.w, self.y + i // self.w): b.data[i * 2] | b.data[i * 2 + 1] << 8
                      for i in range(self.w * self.h)}
        self.ink = {}  # cell -> (attr, sheet index, 8x8 picture)
        art.screens.append(self)

    def resize(self, x, y, w, h):
        self.words = {(i, j): self.words.get((i, j), self.empty) for j in range(y, y + h) for i in range(x, x + w)}
        self.x, self.y, self.w, self.h = x, y, w, h

    def erase(self, x, y, w, h):
        for j in range(y, y + h):
            for i in range(x, x + w):
                if (i, j) in self.words:
                    self.words[i, j] = self.empty

    def draw(self, pic, px, py, attr=0, sheet=0):
        """`attr`: the word's bits above the tile number (palette 0400 0800 ..., priority 2000)."""
        for cy in range(py // 8, (py + len(pic) + 7) // 8):
            for cx in range(px // 8, (px + len(pic[0]) + 7) // 8):
                rows = cut(pic, cx * 8 - px, cy * 8 - py)
                if clear(rows):
                    continue
                if (cx, cy) not in self.words:
                    raise ArtError(f"map {self.key:X}: picture reaches cell {cx},{cy} outside the map")
                if (cx, cy) in self.ink:
                    a, s, old = self.ink[cx, cy]
                    if (a, s) != (attr, sheet):
                        raise ArtError(f"map {self.key:X}: cell {cx},{cy} is wanted in two palettes")
                    rows = [[n or o for n, o in zip(r, q)] for r, q in zip(rows, old)]
                elif self.words[cx, cy] != self.empty:
                    raise ArtError(f"map {self.key:X}: cell {cx},{cy} still shows tile {self.words[cx, cy]:04X}")
                self.ink[cx, cy] = attr, sheet, rows

    def tiles_used(self, k):
        first, sheet = self.sheets[k]
        return {(w & 0x3FF) - first for w in self.words.values() if first <= w & 0x3FF < first + len(sheet.tiles)}

    def settle(self):
        for (x, y), (attr, k, rows) in sorted(self.ink.items(), key=lambda t: (t[0][1], t[0][0])):
            first, sheet = self.sheets[k]
            self.words[x, y] = attr | first + sheet.alloc(rows)
        self.ink = {}

    def data(self):
        return b"".join(self.words[self.x + i % self.w, self.y + i // self.w].to_bytes(2, "little")
                        for i in range(self.w * self.h))


class Art:
    def __init__(self, rom, blocks):
        self.rom, self.blocks = rom, dict(blocks)
        self.sheets, self.screens, self.patches = [], [], []
        self.new, self.room, self.written = NEW, [list(FRAMES)], {}
        self.site = {f"{i:02X}.{k}": o + 2 + 3 * k for o, i, body in assets.records(rom) for k in range(len(body) // 3)}

    def own(self, block, *records):
        """The key of a copy of `block` that only these records use (the block itself when no other pointer is left)."""
        b = self.blocks[block]
        sites = {self.site[r] for r in records}
        mine = tuple(r for r in b.refs if r[0] in sites)
        if len(mine) != len(sites):
            raise ArtError(f"block {block:05X}: not every record of {records} points at it")
        rest = tuple(r for r in b.refs if r[0] not in sites)
        if not rest:
            return block
        self.blocks[block] = replace(b, refs=rest)
        self.new += 1
        self.blocks[self.new] = replace(b, refs=mine, room=0)
        return self.new

    def patch(self, at, old, new):
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        if self.rom[at:at + len(old)] != old or len(old) != len(new):
            raise ArtError(f"patch at {at:05X}: the ROM has {self.rom[at:at + len(old)].hex(' ')}, not {old.hex(' ')}")
        self.patches.append((at, new))

    def place(self, screens, keep=()):
        """Give the drawn cells their tiles. `keep`: [(sheet, tile numbers)] that code draws or other maps need."""
        kept = {id(s): set(n) for s, n in keep}
        for sheet in {id(s): s for scr in screens for _, s in scr.sheets}.values():
            used = kept.get(id(sheet), set())
            for scr in screens:
                for k, (_, s) in enumerate(scr.sheets):
                    if s is sheet:
                        used = used | scr.tiles_used(k)
            sheet.release(set(range(len(sheet.tiles))) - used - set(sheet.made.values()))
        for scr in screens:
            scr.settle()

    # ---- sprites ----

    def sprites(self, table, n):
        """[(attr, x, y, tile)] with signed positions; attr without the sign bits; and the frame's palette offset."""
        p = frames.word(self.rom, table + 2 * n)
        out = []
        for a, x, y, t in frames.sprites(self.rom, p):
            out.append((a & ~0x30, x - (256 if a & 0x10 else 0), y - (256 if a & 0x20 else 0), t))
        return out, self.rom[p + 1]

    def footprint(self, sprites, first=0):
        """Tile numbers of the sprites in a block loaded at OBJ tile `first`."""
        out = set()
        for a, _, _, t in sprites:
            n = (a & 1) << 8 | t
            out |= {n - first + q for q in ((0, 1, 16, 17) if a & 8 else (0,))}
        return out

    def cover(self, sheet, pic, x, y, attr=0, first=0, least=3):
        """New sprites that show `pic` with its top left at x, y (relative to the object). A 16x16 sprite where at least
        `least` of its four tiles have ink (5: only 8x8 ones)."""
        big, small = [], []
        h, w = len(pic), len(pic[0])
        left = next(i for i in range(w) if any(row[i] for row in pic))
        for j in range(0, h, 16):
            strip = cut(pic, 0, j, w, 16)
            if clear(strip):
                continue
            i = left
            while i < w:
                if not any(row[i] for row in strip):  # start each sprite at ink: fewer sprites, more equal ones
                    i += 1
                    continue
                part = cut(strip, i, 0, 16, 16)
                quads = [q for q in range(4) if not clear(cut(part, q % 2 * 8, q // 2 * 8))]
                if len(quads) >= least:
                    big.append((i, j, part))
                else:  # two 8x8 sprites save two tiles
                    small += [(i + q % 2 * 8, j + q // 2 * 8, cut(part, q % 2 * 8, q // 2 * 8)) for q in quads]
                i += 16
        out = []
        for i, j, part in big:
            n = first + sheet.alloc16(part)
            out.append((attr | 8 | n >> 8, x + i, y + j, n & 0xFF))
        for i, j, part in small:
            n = first + sheet.alloc(part)
            out.append((attr | n >> 8, x + i, y + j, n & 0xFF))
        return out

    def frame(self, table, n, sprites, palette):
        """Write a frame to free space and point entry `n` of `table` at it."""
        if not 0 < len(sprites) <= 128:
            raise ArtError(f"frame {table:05X}/{n}: {len(sprites)} sprites")
        out = bytearray((len(sprites), palette))
        for a, x, y, t in sprites:
            if not (-256 <= x < 256 and -256 <= y < 256):
                raise ArtError(f"frame {table:05X}/{n}: sprite at {x},{y}")
            out += bytes((a | (0x10 if x < 0 else 0) | (0x20 if y < 0 else 0), x & 0xFF, y & 0xFF, t))
        old = frames.word(self.rom, table + 2 * n)
        words = [frames.word(self.rom, o) for o in range(0xAA0, FRAMES[0] - 1)]
        if words.count(old) == 1:  # no other entry shows the old frame: its place is free now
            self.room.append([old, old + 2 + 4 * self.rom[old]])
        out = bytes(out)
        if out not in self.written:
            spot = min((r for r in self.room if r[1] - r[0] >= len(out)), key=lambda r: r[1] - r[0], default=None)
            if spot is None:
                raise ArtError("no room left for sprite frames")
            self.written[out] = spot[0]
            self.patches.append((spot[0], out))
            spot[0] += len(out)
        at = self.written[out]
        self.patches.append((table + 2 * n, (at & 0xFFFF).to_bytes(2, "little")))

    # ---- results ----

    def finish(self):
        for s in self.screens:
            self.blocks[s.key] = replace(self.blocks[s.key], head=bytes((s.x, s.y, s.w, s.h)), data=s.data())
        for t in self.sheets:
            self.blocks[t.key] = replace(self.blocks[t.key], data=t.data())
        return self.blocks

    def write(self, rom):
        rom = bytearray(rom)
        for at, data in self.patches:
            rom[at:at + len(data)] = data
        return bytes(rom)
