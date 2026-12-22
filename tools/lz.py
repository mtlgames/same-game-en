"""Same Game's LZSS codec (decoder in the game: init $80:A5BA, next byte $80:A5E3).

Format: flag byte (MSB first, 1 = literal byte, 0 = match). A match is one byte, the absolute position in a 256-byte
window, then a length nibble: two matches share one byte (low nibble first, read when the first of the pair needs it).
Length = nibble + 2. The window starts zero-filled with the write position at $EF.
"""


class LzError(ValueError):
    pass


def decompress(data, pos, size):
    """Return (bytes, end offset). Raises LzError when the stream runs off the end of data."""
    out = bytearray()
    win = bytearray(256)
    w = 0xEF
    flags = nflags = 0
    pair = None  # the high nibble waiting for the next match
    try:
        while len(out) < size:
            if not nflags:
                flags, nflags = data[pos], 8
                pos += 1
            bit = flags & 0x80
            flags = flags << 1 & 0xFF
            nflags -= 1
            b = data[pos]
            pos += 1
            if bit:
                win[w] = b
                w = w + 1 & 0xFF
                out.append(b)
                continue
            if pair is None:
                n = data[pos]
                pos += 1
                pair, n = n >> 4, n & 0x0F
            else:
                n, pair = pair, None
            for _ in range(n + 2):
                v = win[b]
                b = b + 1 & 0xFF
                win[w] = v
                w = w + 1 & 0xFF
                out.append(v)
    except IndexError:
        raise LzError("stream runs past the end of the data") from None
    if len(out) != size:
        raise LzError(f"last match overruns the block: {len(out)} bytes, wanted {size}")
    return bytes(out), pos
