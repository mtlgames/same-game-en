"""Disassemble all code reachable from the vectors, the mode table and every task start, tracking M/X; compact listings.

    python -X utf8 tools/trace_dis.py [--seed 81ABCD:mx ...]     write work/re/dis/all.txt
    python -X utf8 tools/trace_dis.py --show 82A44D 82A540 ...   listing of address ranges, several instructions a line

A seed is address:flags, flags holding m and/or x for 8-bit widths (default mx). Jump tables of JMP/JSR (abs,x) are read
until an entry leaves $8000-$FFFF or runs into the first code address of the table. Lines are sorted by address; "----"
marks a gap: data, or code reached some other way (pass it as a --seed). Addresses are the FastROM banks $80-$82.
In --show, TASK=addr stands for LDA #lo STA $AE LDA #hi STA $AF [LDA #bank STA $B0] (?? = the bank already in $B0).
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
from dis65816 import OPS, SIZE, disasm  # noqa: E402

ROM = ROOT / "rom" / "Same Game (Japan).sfc"
OUT = ROOT / "work/re/dis/all.txt"
END = {"RTS", "RTL", "RTI", "BRA", "BRL", "STP", "BRK", "JMP", "JML"}
MODE_TABLE, MODES = 0xA77C, 22  # 24-bit entries, one per value of $43 (docs/re/modes.md)
CODE = 0x30000
TASK_START = re.compile(rb"\xA9(.)\x85\xAE\xA9(.)\x85\xAF(?:\xA9(.)\x85\xB0)?", re.S)
RESUME = re.compile(rb"\xA9(.)\x9D\x5C\x13\xA9(.)\x9D\x9C\x13(?:\xA9(.)\x9D\xDC\x13)?", re.S)
NAMES = {"80DD76": "YIELD", "80DE29": "CALLTASK", "80DD8A": "ENDTASK", "80DD71": "WAIT", "80D7DC": "fadein",
         "80D7C2": "fadeout", "80826D": "screen_off", "80825B": "screen_on", "80B10F": "sound"}


def off(a):
    return a & 0x3FFFFF


def is_code_bank(a):
    return (a >> 16) & 0x7F in (0, 1, 2) and a & 0xFFFF >= 0x8000


def task_seeds(rom):
    """Mode entries, every task start and every resume address written into the task table."""
    seeds = {int.from_bytes(rom[MODE_TABLE + i * 3:MODE_TABLE + i * 3 + 3], "little") for i in range(MODES)}
    for pattern in (TASK_START, RESUME):
        for m in pattern.finditer(rom[:CODE]):
            bank = m[3][0] if m[3] else (m.start() >> 16) | 0x80
            seeds.add(m[1][0] | m[2][0] << 8 | bank << 16)
    return sorted(seeds)


def table(rom, bank, addr):
    out, limit = [], 0x10000
    while addr < limit:
        v = int.from_bytes(rom[off(bank | addr):off(bank | addr) + 2], "little")
        if v < 0x8000:
            break
        out.append(bank | v)
        if v > addr:
            limit = min(limit, v)
        addr += 2
    return out


def trace(rom, seeds):
    seen, todo, lines = {}, list(seeds), {}
    while todo:
        addr, m8, x8 = todo.pop()
        saved = []
        while is_code_bank(addr):
            addr |= 0x800000
            if addr in seen:
                break
            seen[addr] = (m8, x8)
            text = disasm(rom, addr, 1, "hirom", m8, x8)[0]
            o = off(addr)
            mn, mode = OPS[rom[o]]
            if mode in ("immM", "immX"):
                size = 2 if (m8 if mode == "immM" else x8) else 3
            else:
                size = SIZE.get(mode, 2)
            val = int.from_bytes(rom[o + 1:o + size], "little")
            bank, nxt = addr & 0xFF0000, addr + size
            flags = ("m" if m8 else "M") + ("x" if x8 else "X")
            lines[addr] = text.split("  ; M/X")[0] + f"   {flags}"
            if mn == "REP":
                m8, x8 = m8 and not val & 0x20, x8 and not val & 0x10
            elif mn == "SEP":
                m8, x8 = m8 or bool(val & 0x20), x8 or bool(val & 0x10)
            elif mn == "XCE":
                m8 = x8 = True
            elif mn == "PHP":
                saved.append((m8, x8))
            elif mn == "PLP" and saved:
                m8, x8 = saved.pop()
            if mode == "rel":
                todo.append((bank | (nxt + (val ^ 0x80) - 0x80) & 0xFFFF, m8, x8))
            elif mode == "rell":
                todo.append((bank | (nxt + (val ^ 0x8000) - 0x8000) & 0xFFFF, m8, x8))
            elif mn in ("JSR", "JMP") and mode == "abs":
                todo.append((bank | val, m8, x8))
            elif mn in ("JSL", "JML") and mode == "long":
                todo.append((val, m8, x8))
            elif mode == "iabsx" and val >= 0x8000:
                todo += [(a, m8, x8) for a in table(rom, bank, val)]
            if mn in END:
                break
            addr = nxt
    return lines


def size_of(line):
    return len(bytes.fromhex(line[17:29].replace(" ", "")))


def show(ranges):
    lines = [ln for ln in OUT.read_text(encoding="utf-8").splitlines() if not ln.startswith("----")]
    for lo, hi in zip(ranges[::2], ranges[1::2]):
        items, prev = [], None
        for ln in lines:
            k = int(ln[:2] + ln[3:7], 16)
            if not lo <= k <= hi:
                continue
            if prev and prev != k:
                items.append((None, f"## gap {k - prev}"))
            t = re.sub(r" +[mM][xX]$", "", ln[30:]).split("  ; ->")[0].strip()
            items.append((k, re.sub(r"JSL \$(\w{6})", lambda m: NAMES.get(m[1], m[0]), t)))
            prev = k + size_of(ln)
        text, i = [], 0
        while i < len(items):
            w = [t for _, t in items[i:i + 6]]
            if len(w) >= 4 and w[1] == "STA $AE" and w[3] == "STA $AF" and w[0][:5] == w[2][:5] == "LDA #":
                bank = w[4][6:] if len(w) == 6 and w[5] == "STA $B0" else None
                target = f"{bank or '??'}{w[2][6:]}{w[0][6:]}"
                text.append(f"{items[i][0] & 0xFFFF:04X} TASK={NAMES.get(target, target)}")
                i += 6 if bank else 4
                continue
            k, t = items[i]
            text.append(t if k is None else f"{k & 0xFFFF:04X} {t}")
            i += 1
        print(f"== {lo:06X}")
        for j in range(0, len(text), 6):
            print(" | ".join(text[j:j + 6]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", action="append", default=[])
    ap.add_argument("--show", nargs="+", metavar="START END", type=lambda s: int(s, 16))
    a = ap.parse_args()
    if a.show and OUT.is_file():
        return show(a.show)
    rom = ROM.read_bytes()
    seeds = [(s, True, True) for s in [0x808000, 0x8080A8, 0x808124, *task_seeds(rom)]]
    for s in a.seed:
        addr, sep, fl = s.partition(":")
        fl = fl if sep else "mx"
        seeds.append((int(addr, 16) | 0x800000, "m" in fl, "x" in fl))
    lines = trace(rom, seeds)
    out, prev = [], None
    for addr in sorted(lines):
        if prev is not None and addr > prev:
            out.append(f"---- gap {prev:06X}-{addr - 1:06X} ({addr - prev} bytes)")
        out.append(lines[addr])
        prev = max(prev or 0, addr + size_of(lines[addr]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(lines)} instructions -> {OUT}")
    if a.show:
        show(a.show)


if __name__ == "__main__":
    main()
