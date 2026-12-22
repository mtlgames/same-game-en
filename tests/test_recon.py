"""The LZ decoder, the block inventory and the RE notes agree with the ROM."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import blocks  # noqa: E402
import lz  # noqa: E402
import recon_check  # noqa: E402

needs_rom = pytest.mark.skipif(not blocks.ROM.is_file(), reason="needs the ROM dump in rom/")


def test_lz_literals_and_paired_matches():
    # flags 1100 0000: literals 41 42, then two matches sharing the length byte 10 (low nibble first: 2 and 3 bytes)
    stream = bytes([0xC0, 0x41, 0x42, 0xEF, 0x10, 0xEF])
    assert lz.decompress(stream, 0, 7) == (b"ABABABA", 6)


def test_lz_window_starts_zeroed():
    assert lz.decompress(bytes([0x00, 0x00, 0x02]), 0, 4) == (bytes(4), 3)


def test_lz_rejects_truncated_stream():
    with pytest.raises(lz.LzError):
        lz.decompress(bytes([0xFF, 0x41]), 0, 4)


@needs_rom
def test_blocks_sit_back_to_back():
    d = blocks.ROM.read_bytes()
    blk, _ = blocks.inventory(d)
    assert blk[0x40][1] == 0x663 and 0x663 in blk
    assert blk[0x67A66][1] == 0x68158 and 0x68158 in blk  # the 2bpp error screens


@needs_rom
def test_notes_match_the_rom():
    assert list(recon_check.problems()) == []
