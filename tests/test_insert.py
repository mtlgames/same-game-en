"""The finished build against the original ROM: each step writes only where docs/re/writes.tsv lets it, and everything
the game reaches through a pointer (blocks, frames, strings, names, staff roll) reads back as what was put in."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
sys.path.append(str(ROOT / "tools"))

import blocks  # noqa: E402
import build  # noqa: E402
import dump_text  # noqa: E402
import frames  # noqa: E402
import gametext  # noqa: E402
import rebuild  # noqa: E402
import romdiff  # noqa: E402

pytestmark = pytest.mark.skipif(not blocks.ROM.is_file(), reason="needs the ROM dump in rom/")
WRITERS = ("text", "gfx", "engine", "pack")
FRAME_AREA = (0x00AAD, 0x062EF)


def listed():
    """{writer: [range]} from docs/re/writes.tsv."""
    out = {w: [] for w in WRITERS}
    for line in (ROOT / "docs/re/writes.tsv").read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        writer, span, what = line.split("\t")
        lo, _, hi = span.partition("-")
        assert what, line
        out[writer].append(range(int(lo, 16), int(hi or lo, 16) + 1))
    return out


def frame_entries(spans):
    """Table entries of sprite frames among the ranges of gfx."""
    return [o for r in spans if FRAME_AREA[0] <= r.start < FRAME_AREA[1] for o in range(r.start, r.stop, 2)]


@pytest.fixture(scope="module")
def rom():
    return blocks.ROM.read_bytes()


@pytest.fixture(scope="module")
def result(rom):
    return build.steps(rom)


@pytest.fixture(scope="module")
def image(result):
    return result[0]["pack"]


@pytest.fixture(scope="module")
def original(rom):
    return rebuild.unpack(rom)[0]


@pytest.fixture(scope="module")
def allowed(rom, original):
    out = listed()
    for o, b in original.items():
        out["pack"] += [range(o, o + b.room), *(range(at, at + 1) for ref in b.refs for at in ref)]
    olds = [frames.word(rom, o) for o in frame_entries(out["gfx"])]
    out["gfx"] += [range(p, p + 2 + 4 * rom[p]) for p in sorted(set(olds))]
    return out


def test_each_step_writes_only_in_its_ranges(rom, result, allowed):
    before = rom
    for writer in WRITERS:
        after = result[0][writer]
        errors, changed = romdiff.check(before, after, allowed[writer], [])
        assert not errors, f"{writer}: {errors[:5]}"
        assert changed, f"{writer} changed nothing"
        before = after


def test_no_two_steps_share_a_byte(allowed):
    owner = {}
    for writer in WRITERS:
        for r in allowed[writer]:
            for o in r:
                assert owner.setdefault(o, writer) == writer, f"{o:05X}: {owner[o]} and {writer}"


def test_free_space_is_unused_in_the_original(rom):
    free = [r for spans in listed().values() for r in spans if len(r) > 0x100 and set(rom[r.start:r.stop]) == {0xFF}]
    for a, b in rebuild.FREE:
        assert range(a, b) in free, f"{a:05X}-{b:05X}"


def test_every_block_pointer_leads_to_its_block(result, image, original):
    survey = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8")
    was = {ref: (o, b) for o, b in original.items() for ref in b.refs}
    seen = set()
    for b in result[1].values():
        for ref in b.refs:
            at = int.from_bytes(bytes(image[k] for k in ref), "little") & 0x3FFFFF
            read = blocks.map_block if b.kind == "map" else blocks.tile_block
            assert read(image, at)[0] == b.data and image[at:at + len(b.head)] == b.head, f"pointer {ref[0]:05X}"
            o, old = was[ref]
            if (b.head, b.data) != (old.head, old.data):
                assert f"{o:05X}" in survey, f"block {o:05X} changed, but graphics.md has no row for it"
            seen.add(ref)
    assert seen == set(was)


def test_only_listed_sprite_frames_changed(rom, image):
    """Every other frame keeps its pointer and its sprites, also where a new frame took an old one's place."""
    redrawn = set(frame_entries(listed()["gfx"]))
    end = lambda p: p + 2 + 4 * rom[p]
    entries = set()
    for o in range(*FRAME_AREA):
        table = frames.table(rom, o)
        # a real table ends where its first frame starts, and its frames lie back to back
        if not table or not set(table) <= {o + 2 * len(table), *map(end, table)}:
            continue
        for n, p in enumerate(table):
            entries.add(o + 2 * n)
            if o + 2 * n not in redrawn:
                assert frames.word(image, o + 2 * n) == p, f"{o:05X}/{n}"
                assert image[p:end(p)] == rom[p:end(p)], f"frame {o:05X}/{n} at {p:05X}"
    assert redrawn < entries  # so no table the build edits escapes the comparison


def test_messages_read_back_in_english(image):
    script = gametext.load("messages")
    table = gametext.table("en")
    for e in script:
        g, i = map(int, e["id"].split("."))
        p = 0x30000 + dump_text.word(image, 0x30000 + dump_text.word(image, dump_text.GROUPS + 2 * g) + 2 * i)
        assert table.decode(image, p, image.index(0, p) - p)[0] == e["en"], e["id"]


def test_names_and_staff_read_back_in_english(image):
    cells = gametext.table("cells_en")
    for i, e in enumerate(gametext.load("ranking")):
        o = gametext.RANKING + i * (4 + gametext.CELLS)
        name = image[o + 4:o + 4 + gametext.CELLS]
        assert int.from_bytes(image[o:o + 4], "little") == e["score"]
        assert name == cells.encode(e["en"]).ljust(gametext.CELLS, b"\0"), e["id"]
    lines = [(e["id"], e["jp"]) for e, _ in gametext.read_staff(image)[0]]
    assert lines == [(e["id"], e["en"] or e["jp"]) for e in gametext.load("staff")]


def test_no_japanese_in_the_english():
    kana_kanji = re.compile("[\u3040-\u30ff\u3400-\u9fff\uff00-\uffef]")
    for name in (*gametext.SOURCES, "graphics"):
        for e in gametext.load(name):
            assert e["en"] or e.get("kept"), e["id"]
            assert not kana_kanji.search(e["en"]), e["id"]
