"""script/ against the original ROM, and English going back in: longer text moves with its pointers, bad text is refused."""
import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import blocks  # noqa: E402
import dump_text  # noqa: E402
import gametext  # noqa: E402
import rebuild  # noqa: E402

pytestmark = pytest.mark.skipif(not blocks.ROM.is_file(), reason="needs the ROM dump in rom/")


@pytest.fixture(scope="module")
def rom():
    return blocks.ROM.read_bytes()


@pytest.fixture
def script():
    return {name: copy.deepcopy(gametext.load(name)) for name in gametext.SOURCES}


def test_script_matches_the_rom(rom):
    assert list(gametext.problems(rom)) == []


def test_japanese_written_back_gives_the_original_rom(rom):
    base, strings = gametext.apply(rom, "jp")
    assert base == rom and strings == rebuild.unpack(rom)[1]


@pytest.mark.parametrize("name, field, value, message", [
    ("messages", "jp", "ぜんぶ", "jp differ"), ("staff", "x", 0, "x differ"), ("ranking", "score", 1, "score differ")])
def test_changed_japanese_is_reported(rom, script, name, field, value, message):
    script[name][0][field] = value
    assert any(message in p for p in gametext.problems(rom, script))


def test_missing_entry_is_reported(rom, script):
    del script["messages"][7]
    assert any("other ids" in p for p in gametext.problems(rom, script))


def test_text_outside_the_known_areas_is_reported(rom):
    d = bytearray(rom)
    d[0x2F000:0x2F010] = "さめがめです！".encode("cp932").ljust(16, b"\0")
    assert any("2F000" in p for p in gametext.stray(bytes(d)))


def test_a_byte_no_pointer_reaches_is_reported(rom):
    d = bytearray(rom)
    slot = dump_text.pointers(rom)[5][2]
    d[slot:slot + 2] = d[slot - 2:slot]  # string 0.05 is now unreachable
    assert any("not covered" in p for p in gametext.problems(bytes(d)))


def test_longer_staff_roll_keeps_every_page(rom, script):
    for e in script["staff"]:
        e["en"] = e["jp"].replace("EXECTIVE", "EXECUTIVE").ljust(32 - e["x"], "X")
    out = bytearray(rom)
    gametext.write_staff(out, script["staff"])
    entries, _ = gametext.read_staff(bytes(out))
    assert [e["jp"] for e, _ in entries] == [e["en"] for e in script["staff"]]
    a, b = gametext.STAFF_MORE
    assert set(rom[a:b]) == {0xFF} and all(b <= f[0] or a >= f[1] for f in rebuild.FREE)
    areas = [(gametext.STAFF_LIST, gametext.STAFF_END), (a, b), *((o, o + 1) for o in gametext.STAFF_LAST)]
    assert all(any(x <= i < y for x, y in areas) for i in range(len(rom)) if out[i] != rom[i])


def test_staff_lines_are_centred_like_the_originals(script):
    def centre(line):  # [colour][x][y] text 00, cells of 8 px
        return line[1] * 8 + (len(line) - 4) * 4
    for e in script["staff"]:
        jp, en = gametext.encode_staff(e, "jp"), gametext.encode_staff(e)
        assert abs(centre(jp) - 128) <= 4, e["id"]  # an odd number of 8 px letters can't be nearer
        assert abs(centre(en) - 128) <= 4 * (len(en) % 2 == 1), e["id"]


def test_english_name_is_padded_to_four_cells(rom, script):
    record = gametext.encode_ranking({**script["ranking"][0], "jp": "あ"}, "jp")
    assert record == bytes((250, 0, 0, 0, 1, 0, 0, 0))


@pytest.mark.parametrize("name, field, value", [
    ("staff", "en", "Lowercase"), ("staff", "en", "X" * 33), ("ranking", "en", "Fiver")])
def test_text_the_game_cannot_draw_is_refused(script, name, field, value):
    entry = {**script[name][0], field: value}
    with pytest.raises(gametext.TextError):
        gametext.ENCODERS[name](entry)
