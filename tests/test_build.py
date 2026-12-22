"""The build starts from the supported dump and gives a ROM with a valid HiROM header and checksum."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

import build  # noqa: E402
import gametext  # noqa: E402  (tools/, on the path through build)

pytestmark = pytest.mark.skipif(not build.SRC.is_file(), reason="needs the ROM dump in rom/")


@pytest.fixture(scope="module")
def image(tmp_path_factory):
    return build.build(tmp_path_factory.mktemp("build") / "out.sfc").read_bytes()


def test_header(image):
    assert image[0xFFC0:0xFFD5] == b"Same Game Tsume Game "
    assert image[0xFFD5] == 0x31  # HiROM, FastROM


def test_string_table_gives_the_address_of_every_message(image):
    script = {e["id"]: e["en"] for e in gametext.load("messages")}
    rows = dict(ln.split("\t") for ln in build.string_table(image).splitlines())
    assert rows.keys() == script.keys()
    for key, address in rows.items():
        o = int(address, 16) & 0x3FFFFF
        assert gametext.table("en").decode(image, o, image.index(0, o) - o)[0] == script[key], key


def test_checksum(image):
    complement, checksum = (int.from_bytes(image[o:o + 2], "little") for o in (0xFFDC, 0xFFDE))
    assert checksum ^ complement == 0xFFFF
    assert sum(image) & 0xFFFF == checksum
