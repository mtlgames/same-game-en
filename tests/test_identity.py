"""Unpack and repack: no edits give the original ROM; edits that outgrow their place move with their pointers."""
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import blocks  # noqa: E402
import dump_text  # noqa: E402
import lz  # noqa: E402
import rebuild  # noqa: E402

needs_rom = pytest.mark.skipif(not blocks.ROM.is_file(), reason="needs the ROM dump in rom/")
MENU = 0x6FD28


@pytest.fixture(scope="module")
def rom():
    return blocks.ROM.read_bytes()


@pytest.fixture(scope="module")
def parts(rom):
    return rebuild.unpack(rom)


@pytest.mark.parametrize("data", [
    b"", b"\0", b"\0" * 17, b"\0" * 1000, b"ab" * 300, bytes(range(256)) * 3, random.Random(1).randbytes(3000),
    bytes(random.Random(2).choices(range(4), k=3000))], ids=lambda d: f"{len(d)}-{d[:2].hex()}")
def test_compress_roundtrip(data):
    packed = lz.compress(data)
    assert lz.decompress(packed, 0, len(data)) == (data, len(packed))


@needs_rom
def test_no_edits_give_the_original_rom(rom, parts):
    blks, strings = parts
    assert len(blks) == 125 and [len(g) for g in strings] == [32, 14, 4]
    out, moved = rebuild.pack(rom, blks, strings)
    assert moved == {} and out == rom


@needs_rom
def test_block_that_outgrows_its_place_moves(rom, parts):
    blks, strings = parts
    data = random.Random(3).randbytes(len(blks[MENU].data))
    out, moved = rebuild.pack(rom, rebuild.edited(blks, MENU, data), strings)
    assert list(moved) == [MENU] and len(blks[MENU].refs) == 5
    assert set(rom[moved[MENU]:moved[MENU] + 100]) == {0xFF}
    for ref in blks[MENU].refs:
        at = int.from_bytes(bytes(out[k] for k in ref), "little") & 0x3FFFFF
        assert blocks.tile_block(out, at)[0] == data
    assert sum(out) & 0xFFFF == int.from_bytes(out[0xFFDE:0xFFE0], "little")


@needs_rom
@pytest.mark.parametrize("pad", [1, 100])
def test_longer_strings_keep_their_pointers(rom, parts, pad):
    blks, strings = parts
    long = [[s + b"\xa0" * pad for s in g] for g in strings]
    out, _ = rebuild.pack(rom, blks, long)
    # the tables' lengths are known here: with moved groups the game's own data no longer shows where one ends
    for g, group in enumerate(long):
        table = 0x30000 + dump_text.word(out, dump_text.GROUPS + g * 2)
        for i, s in enumerate(group):
            p = 0x30000 + dump_text.word(out, table + i * 2)
            assert out[p:p + len(s) + 1] == s + b"\0"


@needs_rom
def test_bad_edits_are_refused(rom, parts):
    blks, strings = parts
    with pytest.raises(rebuild.PackError, match="whole tiles"):
        rebuild.pack(rom, rebuild.edited(blks, MENU, bytes(33)), strings)
    with pytest.raises(rebuild.PackError, match="has a 00"):
        rebuild.pack(rom, blks, [[b"a\0b"], *strings[1:]])
    with pytest.raises(rebuild.PackError, match="strings end at"):
        rebuild.pack(rom, blks, [[b"\xa0" * 0x4800], *strings[1:]])
