"""English message text without the emulator: font, layout, marker, lint, and where the engine patch writes.

tools/marker_check.py compares the same layout with the running game.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "tools"))

import blocks  # noqa: E402
import build  # noqa: E402
import engine  # noqa: E402
import gametext  # noqa: E402
import layout  # noqa: E402
import marker_check  # noqa: E402
import msgfont  # noqa: E402

needs_rom = pytest.mark.skipif(not blocks.ROM.is_file(), reason="needs the ROM dump in rom/")


def entry(text, box="puzzle"):
    return {"id": "0.00", "box": box, "jp": "あ{stay}{nl}", "en": text}


def problems(text, box="puzzle"):
    return list(layout.problems(entry(text, box), text))


def test_table_and_font_agree():
    table = gametext.table("en")
    for c in [" ", *msgfont.glyphs()]:
        assert table.encode(c) == bytes((msgfont.code(c),))


def test_no_glyph_touches_its_neighbour():
    cells, widths = msgfont.pack()
    for n, w in enumerate(widths):
        ink = 0
        for row in cells[n * 16:n * 16 + 16]:
            ink |= row
        assert not ink & 0xFF >> max(w - 1, 0), chr(msgfont.FIRST + n)


@pytest.mark.parametrize("text, want", [
    ("ab{nl}c{stay}{nl}", [[(0, "ab")], [(0, "c")]]),
    ("{instant}Go?{nl}{item} Yes{nl}{item} No{menu}{stay}{nl}", [[(0, "Go?")], [(1, " Yes")], [(1, " No")]]),
    # a new colour starts a tile: "No " ends right at tile 2, two digits are 12 px and take tiles 2-3
    ("No {pal4}{num2}{pal0}!{stay}{nl}", [[(0, "No "), (2, "{num2}"), (4, "!")]]),
])
def test_layout(text, want):
    assert layout.lines(text) == want


def test_markers_fill_their_boxes():
    for e in gametext.load("messages"):
        text = layout.marker(e)
        assert f"[{e['id']}]" in text
        assert list(layout.problems(e, text)) == []
        assert [c for c in layout.CODE.findall(text)] == [c for c in layout.CODE.findall(e["jp"])]


@pytest.mark.parametrize("text, box, message", [
    ("This line is much too long for it{stay}{nl}", "puzzle", "px wide, room for 72"),
    ("Tsume Game!{nl}", "puzzle", "room for 60"),  # 64 px: it touched the button mark (phase 8)
    ("Tsume Game!{stay}{nl}", "puzzle", None),
    ("a{nl}b{nl}c{nl}d{nl}e{stay}{nl}", "puzzle", "5 lines"),
    ("Sure?{nl}{item}Yes{menu}{stay}{nl}", "editor", "starts with a space"),
    ("{nl}".join(["mmmmmmmm"] * 7) + "{stay}{nl}", "editor", None),
    ("{nl}".join(["mmmmmmmmm"] * 7) + "{stay}{nl}", "editor", None),
])
def test_lint(text, box, message):
    found = problems(text, box)
    assert (any(message in p for p in found) if message else found == [])


def test_the_torture_build_shows_every_character():
    script = marker_check.torture_script()["messages"]
    shown = set("".join(gametext.message(e) for e in script))
    assert set(msgfont.glyphs()) - {"{", "}"} <= shown
    assert [p for e in script for p in layout.problems(e, e["en"])] == []


def test_comparison_sees_one_wrong_pixel():
    ink, _ = marker_check.expected("I{stay}{nl}")
    dump = bytearray(2 + 0x1000)
    dump[2:4] = (0x100).to_bytes(2, "little")   # cell 0,0 shows slot 0
    dump[2 + 64:2 + 66] = (0x101).to_bytes(2, "little")
    for x, y in ink:
        dump[2 + 0x800 + y * 2] |= 0x80 >> x
    assert marker_check.drawn(dump)[0] == ink
    dump[2 + 0x800] ^= 1
    assert marker_check.drawn(dump)[0] != ink


@needs_rom
def test_patch_stays_in_its_places():
    rom = blocks.ROM.read_bytes()
    out = engine.apply(rom)  # raises on a write outside engine.SPANS
    assert out[0x19D49] == 0x4C and out[0x19C9F] == 0x20
    a, b = engine.CODE
    assert set(rom[a:b]) == {0xFF} and out[b - 1] == 0xFF


@needs_rom
def test_strings_without_english_show_their_marker():
    script = {name: gametext.load(name) for name in gametext.SOURCES}
    script["messages"][0]["en"] = "Hi{stay}{nl}"
    script["messages"][1]["en"] = ""
    strings = gametext.messages(script["messages"])
    assert strings[0][0] == b"Hi\x0b\x01" and strings[0][1].startswith(b"[0.01] The")
    assert build.marker_script()["messages"][0]["en"] == ""
