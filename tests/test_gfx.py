"""Redrawn graphics text: every survey row has English, all of it is drawn, and art.py never spoils other pictures."""
import json
import random
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import art  # noqa: E402
import blocks  # noqa: E402
import gfx  # noqa: E402
import letters  # noqa: E402
import rebuild  # noqa: E402

ENTRIES = json.loads((ROOT / "script/graphics.json").read_text(encoding="utf-8"))["entries"]
OWN_SHEETS = {"end.perfect": "arch", "name.keys": "title"}  # drawn from a sheet of its own, not letter by letter

needs_rom = pytest.mark.skipif(not blocks.ROM.is_file(), reason="needs the ROM dump in rom/")


@pytest.fixture(scope="module")
def rom():
    return blocks.ROM.read_bytes()


@pytest.fixture
def paper(rom):
    return art.Art(rom, rebuild.unpack(rom)[0])


def test_every_survey_row_has_english_or_a_reason():
    survey = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8")
    rows = {int(n) for n in re.findall(r"^\| (\d+) \|", survey, re.M)}
    assert rows == set(range(1, 30)) == {e["row"] for e in ENTRIES}
    assert [e["id"] for e in ENTRIES if not e["en"].strip() and not e.get("kept")] == []


@needs_rom
def test_every_english_text_is_drawn(rom, monkeypatch):
    used, real = set(), gfx.texts()

    class Texts(dict):
        def __getitem__(self, key):
            used.add(key)
            return super().__getitem__(key)

    monkeypatch.setattr(gfx, "texts", lambda: Texts(real))
    before = rebuild.unpack(rom)[0]
    out, after = gfx.apply(rom, dict(before))
    assert {e["id"] for e in ENTRIES if e["en"]} - used == set(OWN_SHEETS)
    # new sprite frames stay in their free space, which the packer doesn't use
    a, b = art.FRAMES
    assert set(rom[a:b]) == {0xFF} and all(b <= x or a >= y for x, y in rebuild.FREE)
    assert len(out) == len(rom)


@needs_rom
def test_timer_labels_follow_the_timer_lengths(rom):
    """The game picks label and length by the same value ($18F4); the lengths are at $81:C909."""
    lengths = rom[0x1C909:0x1C90D]
    order = sorted(range(3), key=lambda v: lengths[v]) + [3]
    assert lengths[3] == 0  # no timer
    entries = {e["id"]: (e["jp"], e["en"]) for e in ENTRIES}
    assert [entries[f"ura.time.{v}"] for v in order] == [
        ("はやい", "Fast"), ("ふつう", "Normal"), ("おそい", "Slow"), ("OFF", "Off")]


@pytest.mark.parametrize("bpp", [2, 4, 8])
def test_tile_roundtrip(bpp):
    data = random.Random(bpp).randbytes(bpp * 8 * 3)
    assert b"".join(art.encode(art.decode(data, n, bpp), bpp) for n in range(3)) == data


def test_a_colour_the_tile_cannot_hold_is_refused():
    with pytest.raises(art.ArtError):
        art.encode([[4] * 8] * 8, 2)


@needs_rom
def test_tiles_in_use_are_never_given_away(paper):
    sheet = art.Tiles(paper, 0x6FD28)
    with pytest.raises(art.ArtError):
        sheet.alloc([[1] * 8 for _ in range(8)])


@needs_rom
def test_a_patch_checks_the_bytes_it_replaces(rom, paper):
    with pytest.raises(art.ArtError):
        paper.patch(0x8000, f"{rom[0x8000] ^ 0xFF:02X}", "00")


@pytest.mark.parametrize("font", ["title", "narrow", "big", "huge", "round", "message"])
def test_unknown_letters_are_refused(font):
    with pytest.raises(letters.LetterError):
        letters.text("あ", font)


def test_ink_outside_the_picture_is_refused():
    with pytest.raises(letters.LetterError):
        letters.paste(letters.blank(4, 4), [[1]], 4, 0)
