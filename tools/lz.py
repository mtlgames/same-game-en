"""Same Game's LZSS codec (decoder in the game: init $80:A5BA, next byte $80:A5E3).

Format: flag byte (MSB first, 1 = literal byte, 0 = match). A match is one byte, the absolute position in a 256-byte
window, then a length nibble: two matches share one byte (low nibble first, read when the first of the pair needs it).
Length = nibble + 2. The window starts zero-filled with the write position at $EF.

compress() repeats the choices of the developers' packer, so an unedited block packs to the bytes in the ROM (every
block does: tests/test_identity.py). See `Window` for what decides between equally long matches.
"""
import functools

SIZE = 256       # window
LOOK = 17        # longest match
MIN = 2          # shortest match
START = SIZE - LOOK


class LzError(ValueError):
    pass


def decompress(data, pos, size):
    """Return (bytes, end offset). Raises LzError when the stream runs off the end of data."""
    out = bytearray()
    win = bytearray(SIZE)
    w = START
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
            for _ in range(n + MIN):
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


class Window:
    """The packer's window: a binary search tree over the strings that start at each window position.

    A search returns the first longest match on its way down, so the tree's shape decides between equal matches. The
    original packer keeps one tree for the whole window (Okumura's LZSS.C has one per first byte), replaces a deleted
    node that has two children by its predecessor, and lets a string that equals an older one take over its node.
    """
    NIL = SIZE
    ROOT = SIZE + 1

    def __init__(self):
        self.buf = bytearray(SIZE + LOOK - 1)  # the first LOOK-1 bytes are repeated at the end
        self.left = [self.NIL] * (SIZE + 2)
        self.right = [self.NIL] * (SIZE + 2)
        self.up = [self.NIL] * (SIZE + 2)

    def put(self, pos, byte):
        self.buf[pos] = byte
        if pos < LOOK - 1:
            self.buf[pos + SIZE] = byte

    def _replace(self, old, new):
        """Hang `new` where `old` hangs."""
        parent = self.up[old]
        self.up[new] = parent
        if self.right[parent] == old:
            self.right[parent] = new
        else:
            self.left[parent] = new
        self.up[old] = self.NIL

    def insert(self, r, limit):
        """Add the string at r; return (position, length) of the longest match, comparing `limit` bytes at most."""
        buf, nil = self.buf, self.NIL
        self.left[r] = self.right[r] = nil
        best = length = 0
        side, p = self.right, self.ROOT
        while side[p] != nil:
            p = side[p]
            i = 0
            while i < limit and buf[r + i] == buf[p + i]:
                i += 1
            if i > length:
                best, length = p, i
            if i == limit:
                for link in (self.left, self.right):
                    link[r] = link[p]
                    self.up[link[p]] = r
                self._replace(p, r)
                return best, length
            side = self.right if buf[r + i] > buf[p + i] else self.left
        side[p] = r
        self.up[r] = p
        return best, length

    def delete(self, p):
        left, right, up, nil = self.left, self.right, self.up, self.NIL
        if up[p] == nil:
            return
        if right[p] == nil:
            q = left[p]
        elif left[p] == nil:
            q = right[p]
        else:
            q = left[p]
            if right[q] != nil:
                while right[q] != nil:
                    q = right[q]
                right[up[q]] = left[q]
                up[left[q]] = up[q]
                left[q] = left[p]
                up[left[p]] = q
            right[q] = right[p]
            up[right[p]] = q
        self._replace(p, q)


def tokens(data):
    """The packer's choices: a byte value for a literal, (position, length) for a match."""
    win = Window()
    s, r = 0, START
    ahead = min(LOOK, len(data))
    for i in range(ahead):
        win.put(START + i, data[i])
    pos = ahead
    if not ahead:
        return
    for i in range(1, LOOK + 1):
        win.insert(r - i, ahead)
    best, length = win.insert(r, ahead)
    while ahead:
        if length < MIN:
            length = 1
            yield win.buf[r]
        else:
            yield best, length
        for _ in range(length):
            win.delete(s)
            if pos < len(data):
                win.put(s, data[pos])
                pos += 1
            else:
                ahead -= 1
            s = s + 1 & 0xFF
            r = r + 1 & 0xFF
            if ahead:
                best, length = win.insert(r, ahead)


@functools.lru_cache(maxsize=1024)  # one run packs the same unedited blocks several times
def compress(data):
    """Pack `data` (bytes)."""
    out = bytearray()
    flags_at = pair_at = None
    bit = 0
    for t in tokens(data):
        if not bit:
            flags_at, bit = len(out), 0x80
            out.append(0)
        if isinstance(t, int):
            out[flags_at] |= bit
            out.append(t)
        else:
            out.append(t[0])
            n = t[1] - MIN
            if pair_at is None:
                pair_at = len(out)
                out.append(n)
            else:
                out[pair_at] |= n << 4
                pair_at = None
        bit >>= 1
    return bytes(out)
