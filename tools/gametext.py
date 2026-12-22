"""The game's text as files: script/*.json holds the Japanese and the English, build.py puts the English in the ROM.

    python -X utf8 tools/gametext.py          check against the original ROM; exit 1 on any problem:
                                              every string decodes to its `jp` and encodes back to the same bytes, the
                                              text areas have no unexplained or doubly used byte, writing the Japanese
                                              back gives the original ROM, and nothing outside the areas looks like text
    python -X utf8 tools/gametext.py dump     write script/ from the ROM; fields it doesn't know (en, max, notes) are kept

Files (each an object with "entries"; docs/re/text.md has the formats):
  messages.json  the message engine's 50 strings. id = group.index, `ptr` = file offset of its pointer. Codes are {names}
                 from tbl/jp.tbl; the 00 that ends a string is left out. `box` = the window it is drawn in.
  staff.json     staff roll. id = s<page>.<line>, position in tiles; `color` 0 = heading, 1 = name. A-Z 0-9 space ©
  ranking.json   default ranking names, up to 4 cells (tbl/cells.tbl), with the score of the row

An entry without English keeps its Japanese, except in messages.json: the English font has no kana, so such a string shows
its marker, "[id] The quick brown fox..." (layout.py, which also says what fits).
"""
import argparse
import json
import pathlib
import re
import sys

import blocks
import dump_text
import layout
import rebuild
from tbl import Table

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "script"

STAFF_LIST, STAFF_PAGES, STAFF_END = 0x2CBD6, 28, 0x2D0C6  # page pointers, 0000, pages
STAFF_LAST = (0x29082, 0x29086, 0x2908A)  # the last page's address: LDA #lo, #mid, #bank
STAFF_MORE = (0x2E030, 0x2E400)           # free space in the same bank for pages that outgrow it (not in rebuild.FREE)
STAFF_TEXT = re.compile(r"[A-Z0-9 ©]+")   # what $82:929C draws; anything else comes out blank

RANKING = 0x2B32D
RANKING_TABLES = ["points_easy", "points_normal", "points_hard", "points_maniac",
                  "left_easy", "left_normal", "left_hard", "left_maniac"]
CELLS = 4

NEVER_SHOWN = {"0.21", "0.22", *(f"0.{i}" for i in range(26, 32)), "1.08", "1.09"}

# Text-like runs that are not game text: compared by code, or developer leftovers. Never translate.
NOT_TEXT = {
    0x082FC: "SameGameByHudson", 0x0AC17: "SAME GAME DATA", 0x0AC4A: "SameGame UraGame TsumeGame Data",
    0x0ABF7: "さめがめＲＯＭ！", 0x0AC07: "さめがめデータ！",
    0x0D5B7: "Same Game By HUDSON SOFT ver 1.0", 0x0D934: "START OF MULTI5 BIOS",
    0x0D9EF: "MODIFIED FROM SHVC MULTI5 BIOS", 0x0DA9E: "MODIFIED FROM SHVC MULTI5 CONNECT CHECK",
    0x0FFC0: "Same Game Tsume Game", 0x1AE05: "tsumegame stage data", 0x2856C: "DUMP ADDRESS", 0x28579: "STEP ADDRESS", 0x28586: "NOW  ADDRESS",
    0x28986: "ADRS", 0x289C8: "[     CODE     ]", 0x2CAEA: "alskdjfhgzmxncbv",
}
# Number tables whose bytes happen to be letters: sprite frame pointers, a byte list after an RTL, curves, and the name
# entry's keyboard and voiced cells (docs/re/text.md).
NOT_TEXT_TABLES = ((0x04506, 0x0453A), (0x0E319, 0x0E323), (0x0E6B0, 0x0E800), (0x2A8B5, 0x2A99B))


class TextError(ValueError):
    pass


def table(name):
    return Table.load(ROOT / "tbl" / f"{name}.tbl")


# ---- reading the ROM: [(id, fields, encoded bytes)] and the bytes each entry accounts for ----

def box(name):
    group, index = name.split(".")
    if name in NEVER_SHOWN:
        return "never_shown"
    return {"1": "editor", "2": "demo"}.get(group) or ("goal" if int(index) < 12 else "puzzle")


def read_messages(d):
    t = table("jp")
    used = list(range(dump_text.GROUPS, dump_text.GROUPS + 2 * dump_text.NGROUPS))
    out = []
    for g, i, slot, p in dump_text.pointers(d):
        end = d.index(0, p)
        used += [slot, slot + 1, *range(p, end + 1)]
        name = f"{g}.{i:02d}"
        out.append(({"id": name, "ptr": f"{slot:05X}", "box": box(name), "jp": t.decode(d, p, end - p)[0]}, d[p:end]))
    return out, used


def staff_pointers(d):
    pages = [0x20000 + dump_text.word(d, STAFF_LIST + 2 * n) for n in range(STAFF_PAGES)]
    if dump_text.word(d, STAFF_LIST + 2 * STAFF_PAGES):
        raise TextError("the staff roll has another page count")
    lo, mid, bank = (d[o] for o in STAFF_LAST)
    return pages + [(bank << 16 | mid << 8 | lo) & 0x3FFFFF]


def read_staff(d):
    used = list(range(STAFF_LIST, STAFF_LIST + 2 * STAFF_PAGES + 2))
    out = []
    for n, p in enumerate(staff_pointers(d), 1):
        line = 0
        while d[p] != 0xFF:
            line += 1
            end = d.index(0, p + 3)
            out.append(({"id": f"s{n:02d}.{line}", "color": d[p], "x": d[p + 1], "y": d[p + 2],
                         "jp": d[p + 3:end].decode("ascii").replace("@", "©")}, d[p:end + 1]))
            used += range(p, end + 1)
            p = end + 1
        used.append(p)
    return out, used


def read_ranking(d):
    t = table("cells")
    out = []
    for i in range(5 * len(RANKING_TABLES)):
        o = RANKING + i * (4 + CELLS)
        record = d[o:o + 4 + CELLS]
        out.append(({"id": f"{RANKING_TABLES[i // 5]}.{i % 5 + 1}", "score": int.from_bytes(record[:4], "little"),
                     "jp": t.decode(record, 4, CELLS)[0].rstrip("　")}, record))
    return out, list(range(RANKING, RANKING + len(out) * (4 + CELLS)))


# file name -> (reader, the bytes it must cover)
SOURCES = {
    "messages": (read_messages, dump_text.AREA),
    "staff": (read_staff, (STAFF_LIST, STAFF_END)),
    "ranking": (read_ranking, (RANKING, RANKING + 5 * len(RANKING_TABLES) * (4 + CELLS))),
}


# ---- script entry -> bytes ----

def text(entry, lang):
    """(text, language): `lang` if it is filled in, else the Japanese."""
    return (entry[lang], lang) if entry.get(lang) else (entry["jp"], "jp")


def message(entry):
    """The text of an English build: a string without English shows its marker, as the font has no kana left."""
    return entry.get("en") or layout.marker(entry)


def encode_message(entry, lang="en"):
    return table(lang).encode(entry["jp"] if lang == "jp" else message(entry))


def encode_staff(entry, lang="en"):
    s, _ = text(entry, lang)
    if not STAFF_TEXT.fullmatch(s):
        raise TextError(f"{entry['id']}: the staff roll font has only A-Z, 0-9, space and ©: {s!r}")
    # every line of the original is centred on the screen; one of another length is centred anew
    x = entry["x"] if len(s) == len(entry["jp"]) else max((32 - len(s)) // 2, 0)
    if x + len(s) > 32:
        raise TextError(f"{entry['id']}: past the right edge of the screen: {s!r}")
    return bytes((entry["color"], x, entry["y"])) + s.replace("©", "@").encode("ascii") + b"\0"


def encode_ranking(entry, lang="en"):
    s, lang = text(entry, lang)
    cells = table("cells" if lang == "jp" else f"cells_{lang}").encode(s)
    if len(cells) > CELLS:
        raise TextError(f"{entry['id']}: {len(cells)} cells, the ranking has room for {CELLS}: {s!r}")
    return entry["score"].to_bytes(4, "little") + cells.ljust(CELLS, b"\0")


ENCODERS = {"messages": encode_message, "staff": encode_staff, "ranking": encode_ranking}


# ---- script -> ROM ----

def load(name):
    return json.loads((SCRIPT / f"{name}.json").read_text(encoding="utf-8"))["entries"]


def messages(entries, lang="en"):
    """[group][index] -> bytes, as rebuild.pack takes them."""
    out = [[] for _ in range(dump_text.NGROUPS)]
    for e in entries:
        group, index = map(int, e["id"].split("."))
        if index != len(out[group]):
            raise TextError(f"messages.json: {e['id']} is out of order")
        out[group].append(encode_message(e, lang))
    return out


def write_staff(rom, entries, lang="en"):
    """Pages in order, with every pointer; a page that no longer fits in the area goes to STAFF_MORE."""
    pages = [b""] * (STAFF_PAGES + 1)
    for e in entries:
        pages[int(e["id"][1:].split(".")[0]) - 1] += encode_staff(e, lang)
    first = STAFF_LIST + 2 * STAFF_PAGES + 2
    rom[STAFF_LIST:STAFF_END] = b"\xff" * (STAFF_END - STAFF_LIST)
    room = [[first, STAFF_END], list(STAFF_MORE)]
    at = []
    for n, page in enumerate(pages, 1):
        if not page:
            raise TextError(f"staff.json: page {n} has no line")
        page += b"\xff"
        spot = next((r for r in room if r[1] - r[0] >= len(page)), None)
        if spot is None:
            raise TextError("the staff roll is too long for its two areas")
        at.append(spot[0])
        rom[spot[0]:spot[0] + len(page)] = page
        spot[0] += len(page)
    for n, p in enumerate([*at[:-1], 0]):
        rom[STAFF_LIST + 2 * n:STAFF_LIST + 2 * n + 2] = (p & 0xFFFF).to_bytes(2, "little")
    for o, byte in zip(STAFF_LAST, (0x800000 | at[-1]).to_bytes(3, "little")):  # both areas are in bank $82
        rom[o] = byte


def write_ranking(rom, entries, lang="en"):
    data = b"".join(encode_ranking(e, lang) for e in entries)
    if len(data) != 5 * len(RANKING_TABLES) * (4 + CELLS):
        raise TextError("ranking.json: another number of rows")
    rom[RANKING:RANKING + len(data)] = data


def apply(d, lang="en", script=None):
    """(ROM with staff roll and ranking names written, message strings for rebuild.pack). `script` as in problems()."""
    script = script or {name: load(name) for name in SOURCES}
    rom = bytearray(d)
    write_staff(rom, script["staff"], lang)
    write_ranking(rom, script["ranking"], lang)
    return bytes(rom), messages(script["messages"], lang)


# ---- commands ----

def dump(d):
    SCRIPT.mkdir(exist_ok=True)
    for name, (read, _) in SOURCES.items():
        path = SCRIPT / f"{name}.json"
        old = {e["id"]: e for e in load(name)} if path.is_file() else {}
        entries = [{"en": "", **old.get(e["id"], {}), **e} for e, _ in read(d)[0]]
        entries = [{**{k: v for k, v in e.items() if k != "en"}, "en": e["en"]} for e in entries]
        path.write_text(json.dumps({"entries": entries}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8",
                        newline="\n")
        print(f"{path.relative_to(ROOT)}: {len(entries)} entries")


def fill(path):
    """Set `en` from a TSV of `id<TAB>English` lines (ids of any script file; the rest of the entry stays)."""
    rows = dict(x.split("\t") for x in pathlib.Path(path).read_text(encoding="utf-8").splitlines() if x.strip())
    for name in SOURCES:
        entries = load(name)
        for e in entries:
            e["en"] = rows.pop(e["id"], e["en"])
        (SCRIPT / f"{name}.json").write_text(json.dumps({"entries": entries}, ensure_ascii=False, indent=1) + "\n",
                                             encoding="utf-8", newline="\n")
    if rows:
        raise SystemExit(f"no such ids: {', '.join(rows)}")


def stray(d):
    """Runs outside the text areas that read as ASCII or Shift-JIS text and are not in NOT_TEXT."""
    found, _ = blocks.inventory(d)
    skip = [span for _, span in SOURCES.values()] + [(o, b[1]) for o, b in found.items()] + [(0x3E000, 0x3EB70)]
    skip += NOT_TEXT_TABLES
    skip += [(o, o + len(s.encode("cp932"))) for o, s in NOT_TEXT.items()]
    for o, s in NOT_TEXT.items():
        if d[o:o + len(s.encode("cp932"))] != s.encode("cp932"):
            yield f"NOT_TEXT {o:05X} is not {s!r}"
    ascii_run = rb"[A-Za-z]{4,}[ -~]{4,}"
    sjis_run = rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]){3,}"
    pieces = [(0, d[:0x40000], True)] + [(o, b[2], False) for o, b in found.items()]
    for base, data, in_rom in pieces:
        for m in re.finditer(ascii_run + b"|" + sjis_run if in_rom else sjis_run, data):
            if in_rom and any(a < m.end() and m.start() < b for a, b in skip):
                continue
            units = m[0] if m[0][0] < 0x80 else [m[0][i:i + 2] for i in range(0, len(m[0]), 2)]
            if len(set(units)) < 4:
                continue  # a repeated tile pattern
            yield f"looks like text: {base + m.start() if in_rom else base:05X} {m[0][:40]!r}"


def problems(d, script=None):
    """`script`: {file name: entries}, else script/."""
    script = script or {name: load(name) for name in SOURCES}
    for name, (read, area) in SOURCES.items():
        rows, used = read(d)
        missing = set(range(*area)) - set(used)
        if missing or len(used) != len(set(used)) or set(used) - set(range(*area)):
            yield (f"{name}: {len(missing)} bytes not covered {[f'{a:05X}' for a in sorted(missing)[:4]]}, "
                   f"{len(used) - len(set(used))} covered twice, {len(set(used) - set(range(*area)))} outside the area")
        ours = {e["id"]: e for e in script[name]}
        if [e["id"] for e in script[name]] != [e["id"] for e, _ in rows]:
            yield f"{name}: script/{name}.json has other ids than the ROM, or another order"
            continue
        for e, raw in rows:
            mine = ours[e["id"]]
            if changed := [k for k, v in e.items() if mine.get(k) != v]:
                yield f"{name} {e['id']}: {', '.join(changed)} differ from the ROM"
            elif ENCODERS[name](mine, "jp") != raw:
                yield f"{name} {e['id']}: {mine['jp']!r} does not encode back to its bytes"
            if "[" in e["jp"]:
                yield f"{name} {e['id']}: unknown code in {e['jp']!r}"
    yield from stray(d)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", choices=["check", "dump", "fill"], default="check")
    ap.add_argument("tsv", nargs="?", help="fill: lines of id<TAB>English")
    a = ap.parse_args()
    if a.command == "fill":
        fill(a.tsv)
        return 0
    d = blocks.ROM.read_bytes()
    if a.command == "dump":
        dump(d)
        return 0
    bad = list(problems(d))
    if not bad:
        base, strings = apply(d, "jp")
        if rebuild.pack(base, rebuild.unpack(d)[0], strings)[0] != d:
            bad.append("the Japanese written back does not give the original ROM")
    for line in bad:
        print(line)
    counts = ", ".join(f"{len(load(name))} {name}" for name in SOURCES)
    print("text check:", f"{len(bad)} problems" if bad else f"OK: {counts}; roundtrip and coverage complete")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
