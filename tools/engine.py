"""The engine changes for English text: message font (msgfont.py) and the asar patch asm/vwf.asm.

    import engine; rom = engine.apply(rom)     # bytes -> bytes; only the places in SPANS change
"""
import pathlib
import subprocess
import tempfile

import msgfont

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASAR = ROOT / "tools" / "asar" / "asar.exe"
PATCH = ROOT / "asm" / "vwf.asm"

CODE = (0x1F5A0, 0x1FA00)  # new code; rebuild.FREE starts behind it
SPANS = (CODE, (msgfont.AT, msgfont.END), (0x19C9F, 0x19CA2), (0x19D49, 0x19D4C), (0x19DBB, 0x19DBC),
         (0x19DC3, 0x19DC4), (0x19DCB, 0x19DCC), (0x19F4B, 0x19F4C), (0x19F4F, 0x19F50), (0x19F77, 0x19F78))


class EngineError(RuntimeError):
    pass


def apply(rom):
    if not ASAR.is_file():
        raise EngineError(f"{ASAR.relative_to(ROOT)} is missing: AGENTS.md, Setup, has the command")
    out = bytearray(rom)
    msgfont.write(out)
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp) / "work.sfc"
        work.write_bytes(out)
        r = subprocess.run([str(ASAR), "--fix-checksum=off", str(PATCH), str(work)], capture_output=True, text=True)
        if r.returncode or "warning" in (r.stdout + r.stderr).lower():
            raise EngineError(f"asar: {r.stdout}{r.stderr}")
        done = work.read_bytes()
    stray = [i for i in range(len(rom)) if done[i] != rom[i] and not any(a <= i < b for a, b in SPANS)]
    if len(done) != len(rom) or stray:
        raise EngineError(f"the patch writes outside its places: {[f'{i:05X}' for i in stray[:4]]}, {len(done)} bytes")
    return done
