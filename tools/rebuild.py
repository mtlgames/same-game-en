"""Unpack the ROM into LZ blocks and message strings, and pack them back with every pointer rewritten.

    python -X utf8 tools/rebuild.py               identity check: no edits must give the original ROM; exit 1 if not
    python -X utf8 tools/rebuild.py --moved DIR   two test ROMs that together move every block to free space, with moved
                                                  strings and noise in the old places and the unused free space
                                                  (tools/debug/moved.py compares them with the original on screen)

pack() wipes the blocks, the text area and every pointer to them first, so a byte the packers forget can't slip through
from the original. A block that outgrows its place moves to FREE; strings may grow up to TEXT_END.
"""
import argparse
import pathlib
import random
import re
import sys
from dataclasses import dataclass, replace

import blocks
import bps
import dump_text
import lz

CODE = ((0x8000, 0xEB05), (0x18000, 0x1F59A), (0x28000, 0x2E02E))  # code and tables: the only places with pointers
# Runs of 0xFF (docs/re/map.md). C3:7CDF-BFFF is left for the strings, whose pointers are 16-bit, and 2E030-2E400 for
# staff roll pages (gametext.STAFF_MORE), 1F5A0-1FA00 for the engine patch (engine.CODE), 062F0-07000 for sprite frames
# (art.FRAMES).
FREE = ((0x07000, 0x08000), (0x0EB10, 0x0FFA0), (0x10000, 0x18000), (0x1FA00, 0x28000), (0x2E400, 0x37800),
        (0x3F060, 0x40000), (0x731B0, 0x80000), (0x9E1B0, 0xA0000), (0xF6A60, 0x100000))
TEXT = dump_text.AREA
TEXT_END = 0x3C000
ORDER = (2, 1, None, 0)  # the text area: each group's pointer table and strings, None = the table of groups


class PackError(ValueError):
    pass


@dataclass(frozen=True)
class Block:
    kind: str      # tiles or map
    head: bytes    # maps: x, y, width, height; tiles: empty (the word count follows from the data)
    data: bytes
    room: int      # packed size in the original ROM
    refs: tuple    # pointers to it, each as the offsets of its low, middle and bank byte

    def packed(self):
        n = len(self.data)
        if self.kind == "tiles":
            if n % 32 or not n:
                raise PackError(f"{n} bytes are not whole tiles")
            return (n // 2).to_bytes(2, "little") + lz.compress(self.data)
        if n != self.head[2] * self.head[3] * 2:
            raise PackError(f"{n} bytes for a map of {self.head[2]}x{self.head[3]}")
        return self.head + lz.compress(self.data)


def address(o):
    return (0xC00000 | o).to_bytes(3, "little")


def references(d, offsets):
    """{block offset: pointers to it}: 24-bit addresses in code and tables, and LDA #lo / #mid / #bank triples."""
    out = {o: [] for o in offsets}
    find = re.compile(b"|".join(re.escape(address(o)) for o in offsets), re.S)
    for a, b in CODE:
        for m in find.finditer(d, a, b):
            out[int.from_bytes(m[0], "little") & 0x3FFFFF].append((m.start(), m.start() + 1, m.start() + 2))
        for m in blocks.IMMEDIATE.finditer(d, a, b):
            o = int.from_bytes(m[1] + m[2] + m[3], "little") & 0x3FFFFF
            if o in out:
                out[o].append((m.start(1), m.start(2), m.start(3)))
    return out


def unpack(d):
    """({offset: Block}, [group][index] -> string bytes without the final 00)"""
    found, _ = blocks.inventory(d)
    refs = references(d, sorted(found))
    out = {}
    for o, (kind, end, data) in sorted(found.items()):
        if not refs[o]:
            raise PackError(f"no pointer to block {o:05X}")
        out[o] = Block(kind, d[o:o + 4] if kind == "map" else b"", data, end - o, tuple(refs[o]))
    strings = [[] for _ in range(dump_text.NGROUPS)]
    for g, _, _, p in dump_text.pointers(d):
        strings[g].append(d[p:d.index(0, p)])
    return out, strings


def pack_text(strings, gap=0):
    """The text area. `gap`: unused bytes after each string (test ROMs)."""
    before = sum(2 * len(strings[g]) + sum(len(s) + 1 + gap for s in strings[g]) for g in ORDER[:ORDER.index(None)])
    # The code reads the table of groups at a fixed address: groups that no longer fit before it go to the end.
    order = ORDER if TEXT[0] + before <= dump_text.GROUPS else (None, 0, 2, 1)
    out = bytearray()
    base = TEXT[0] & 0xFFFF
    tables = {}
    for g in order:
        if g is None:
            out += bytes(dump_text.GROUPS - TEXT[0] - len(out) + 2 * len(strings))
            continue
        table = tables[g] = len(out)
        out += bytes(2 * len(strings[g]))
        for i, s in enumerate(strings[g]):
            if 0 in s:
                raise PackError(f"string {g}.{i:02d} has a 00 inside")
            out[table + i * 2:table + i * 2 + 2] = (base + len(out)).to_bytes(2, "little")
            out += s + b"\0" + b"\xa0" * gap
    at = dump_text.GROUPS - TEXT[0]
    for g, table in tables.items():
        out[at + g * 2:at + g * 2 + 2] = (base + table).to_bytes(2, "little")
    if TEXT[0] + len(out) > TEXT_END:
        raise PackError(f"strings end at {TEXT[0] + len(out):05X}, past {TEXT_END:05X}")
    return bytes(out)


def pack(d, blks, strings, move=(), noise=False):
    """(ROM, {block: new offset} of the blocks that moved).

    For test ROMs, `move`: blocks to move even when they fit; `noise`: random bytes in unused places, strings with gaps
    between them, and moved blocks keep the low byte of their address. The decoder takes a little longer at each
    256-byte boundary, and a load that ends a frame later deals another random board.
    """
    rom = bytearray(d)
    fill = random.Random(1).randbytes if noise else lambda n: b"\xff" * n
    for o, b in blks.items():
        rom[o:o + b.room] = fill(b.room)
        for ref in b.refs:
            for at in ref:
                rom[at] = 0xFF
    rom[TEXT[0]:TEXT[1]] = b"\xff" * (TEXT[1] - TEXT[0])

    packed = {o: b.packed() for o, b in blks.items()}
    free = [list(r) for r in FREE]
    if noise:
        for a, b in FREE:
            rom[a:b] = fill(b - a)
    place = {}
    for o in sorted(packed, key=lambda o: (-len(packed[o]), o)):
        n = len(packed[o])
        if o not in move and n <= blks[o].room:
            place[o] = o
            continue
        skip = (lambda s: (o - s[0]) % 256) if noise else (lambda s: 0)
        slot = next((s for s in free if s[1] - s[0] - skip(s) >= n), None)
        if slot is None:
            if n > blks[o].room:
                raise PackError(f"no free space for block {o:05X} ({n} bytes)")
            place[o] = o
            continue
        place[o] = slot[0] + skip(slot)
        slot[0] = place[o] + n
    for o, at in place.items():
        rom[at:at + len(packed[o])] = packed[o]
        for ref in blks[o].refs:
            for k, byte in zip(ref, address(at)):
                rom[k] = byte

    text = pack_text(strings, gap=12 if noise else 0)
    rom[TEXT[0]:TEXT[0] + len(text)] = text
    out = bps.snes_checksum(rom)[0]
    return out, {o: at for o, at in place.items() if o != at}


def edited(blks, o, data):
    """The blocks with new data for block `o`."""
    return {**blks, o: replace(blks[o], data=bytes(data))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--moved", metavar="DIR")
    a = ap.parse_args()
    d = blocks.ROM.read_bytes()
    blks, strings = unpack(d)
    if a.moved:
        out = pathlib.Path(a.moved)
        out.mkdir(parents=True, exist_ok=True)
        rest = set(blks)
        for n in (1, 2):
            rom, moved = pack(d, blks, strings, move=rest, noise=True)
            (out / f"moved{n}.sfc").write_bytes(rom)
            rest -= set(moved)
            print(f"{out / f'moved{n}.sfc'}: {len(moved)} of {len(blks)} blocks moved")
        if rest:
            print("moved in neither:", *("%05X" % o for o in sorted(rest)))
        return 1 if rest else 0
    rom, moved = pack(d, blks, strings)
    diff = [i for i in range(len(d)) if rom[i] != d[i]] if rom != d else []
    print(f"{len(blks)} LZ blocks, {sum(len(b.refs) for b in blks.values())} pointers, "
          f"{sum(map(len, strings))} strings repacked: "
          + (f"{len(diff)} bytes differ, first at {diff[0]:05X}; moved {len(moved)}" if diff else "identical to the ROM"))
    return 1 if diff else 0


if __name__ == "__main__":
    sys.exit(main())
