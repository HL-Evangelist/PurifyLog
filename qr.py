"""QR Code encoder (ISO/IEC 18004) for tube labels: byte mode, error-correction level M, versions 1-10.

Standard library only. A persistent ID (36 characters) fits version 3 (29 x 29 modules).
Follows the structure of Project Nayuki's reference implementation (MIT licence).
"""
from __future__ import annotations

from functools import lru_cache

# Level M (15% of codewords recoverable), indexed by version
_ECC_PER_BLOCK = (None, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26)
_BLOCKS = (None, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5)
_FORMAT_ECL_M = 0  # format-information bits for level M
MAX_VERSION = 10
PENALTY_N1, PENALTY_N2, PENALTY_N3, PENALTY_N4 = 3, 3, 40, 10


def _raw_modules(ver: int) -> int:
    result = (16 * ver + 128) * ver + 64
    if ver >= 2:
        n = ver // 7 + 2
        result -= (25 * n - 10) * n - 55
        if ver >= 7:
            result -= 36
    return result


def data_capacity(ver: int) -> int:
    """Data codewords (bytes) available at level M."""
    return _raw_modules(ver) // 8 - _ECC_PER_BLOCK[ver] * _BLOCKS[ver]


# ---------------------------------------------------------------- Reed-Solomon over GF(2^8), polynomial 0x11D
_EXP, _LOG = [0] * 512, [0] * 256
_v = 1
for _i in range(255):
    _EXP[_i] = _v
    _LOG[_v] = _i
    _v <<= 1
    if _v & 0x100:
        _v ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _gf_mul(x: int, y: int) -> int:
    return 0 if x == 0 or y == 0 else _EXP[_LOG[x] + _LOG[y]]


@lru_cache(maxsize=None)
def _rs_divisor(degree: int) -> list[int]:
    result = [0] * (degree - 1) + [1]
    root = 1
    for _ in range(degree):
        for j in range(degree):
            result[j] = _gf_mul(result[j], root)
            if j + 1 < degree:
                result[j] ^= result[j + 1]
        root = _gf_mul(root, 0x02)
    return result


def _rs_remainder(data: list[int], divisor: list[int]) -> list[int]:
    result = [0] * len(divisor)
    for b in data:
        factor = b ^ result.pop(0)
        result.append(0)
        for i, coef in enumerate(divisor):
            result[i] ^= _gf_mul(coef, factor)
    return result


# ---------------------------------------------------------------- encoding
def _version_for(length: int) -> int:
    for ver in range(1, MAX_VERSION + 1):
        count_bits = 8 if ver <= 9 else 16
        if 4 + count_bits + 8 * length <= data_capacity(ver) * 8:
            return ver
    raise ValueError(f"Text too long for a label QR code ({length} bytes; at most {data_capacity(MAX_VERSION) - 3}).")


def _data_codewords(payload: bytes, ver: int) -> list[int]:
    bits: list[int] = []
    put = lambda value, n: bits.extend((value >> i) & 1 for i in range(n - 1, -1, -1))
    put(0b0100, 4)                                  # byte mode
    put(len(payload), 8 if ver <= 9 else 16)        # character count
    for b in payload:
        put(b, 8)
    capacity = data_capacity(ver) * 8
    put(0, min(4, capacity - len(bits)))            # terminator
    put(0, (-len(bits)) % 8)                        # byte align
    out = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    pad = 0xEC
    while len(out) < data_capacity(ver):
        out.append(pad)
        pad ^= 0xEC ^ 0x11
    return out


def _with_ecc(data: list[int], ver: int) -> list[int]:
    nblocks, ecc_len = _BLOCKS[ver], _ECC_PER_BLOCK[ver]
    raw = _raw_modules(ver) // 8
    n_short = nblocks - raw % nblocks
    short_len = raw // nblocks
    divisor = _rs_divisor(ecc_len)
    blocks, k = [], 0
    for i in range(nblocks):
        chunk = data[k:k + short_len - ecc_len + (0 if i < n_short else 1)]
        k += len(chunk)
        ecc = _rs_remainder(chunk, divisor)
        if i < n_short:
            chunk = chunk + [0]                     # placeholder, skipped when interleaving
        blocks.append(chunk + ecc)
    out = []
    for i in range(len(blocks[0])):
        for j, block in enumerate(blocks):
            if i != short_len - ecc_len or j >= n_short:
                out.append(block[i])
    return out


class _Grid:
    def __init__(self, ver: int):
        self.ver, self.size = ver, ver * 4 + 17
        self.dark = [[False] * self.size for _ in range(self.size)]
        self.fixed = [[False] * self.size for _ in range(self.size)]

    def set_fixed(self, x: int, y: int, dark: bool) -> None:
        self.dark[y][x] = dark
        self.fixed[y][x] = True

    def alignment_positions(self) -> list[int]:
        if self.ver == 1:
            return []
        n = self.ver // 7 + 2
        step = (self.ver * 4 + n * 2 + 1) // (n * 2 - 2) * 2
        return [6] + [self.size - 7 - i * step for i in reversed(range(n - 1))]

    def draw_function_patterns(self) -> None:
        s = self.size
        for i in range(s):
            self.set_fixed(6, i, i % 2 == 0)
            self.set_fixed(i, 6, i % 2 == 0)
        for cx, cy in ((3, 3), (s - 4, 3), (3, s - 4)):
            for dy in range(-4, 5):
                for dx in range(-4, 5):
                    x, y = cx + dx, cy + dy
                    if 0 <= x < s and 0 <= y < s:
                        self.set_fixed(x, y, max(abs(dx), abs(dy)) not in (2, 4))
        pos = self.alignment_positions()
        last = len(pos) - 1
        for i, ax in enumerate(pos):
            for j, ay in enumerate(pos):
                if (i, j) in ((0, 0), (0, last), (last, 0)):
                    continue
                for dy in range(-2, 3):
                    for dx in range(-2, 3):
                        self.set_fixed(ax + dx, ay + dy, max(abs(dx), abs(dy)) != 1)
        self.draw_format(0)
        if self.ver >= 7:
            rem = self.ver
            for _ in range(12):
                rem = (rem << 1) ^ ((rem >> 11) * 0x1F25)
            bits = self.ver << 12 | rem
            for i in range(18):
                bit = (bits >> i) & 1 == 1
                a, b = s - 11 + i % 3, i // 3
                self.set_fixed(a, b, bit)
                self.set_fixed(b, a, bit)

    def draw_format(self, mask: int) -> None:
        s = self.size
        data = _FORMAT_ECL_M << 3 | mask
        rem = data
        for _ in range(10):
            rem = (rem << 1) ^ ((rem >> 9) * 0x537)
        bits = (data << 10 | rem) ^ 0x5412
        bit = lambda i: (bits >> i) & 1 == 1
        for i in range(6):
            self.set_fixed(8, i, bit(i))
        self.set_fixed(8, 7, bit(6))
        self.set_fixed(8, 8, bit(7))
        self.set_fixed(7, 8, bit(8))
        for i in range(9, 15):
            self.set_fixed(14 - i, 8, bit(i))
        for i in range(8):
            self.set_fixed(s - 1 - i, 8, bit(i))
        for i in range(8, 15):
            self.set_fixed(8, s - 15 + i, bit(i))
        self.set_fixed(8, s - 8, True)               # always-dark module

    def draw_codewords(self, codewords: list[int]) -> None:
        s, i, total = self.size, 0, len(codewords) * 8
        right = s - 1
        while right >= 1:
            if right == 6:
                right = 5
            upward = ((right + 1) & 2) == 0
            for vert in range(s):
                y = s - 1 - vert if upward else vert
                for j in range(2):
                    x = right - j
                    if not self.fixed[y][x] and i < total:
                        self.dark[y][x] = (codewords[i >> 3] >> (7 - (i & 7))) & 1 == 1
                        i += 1
            right -= 2

    def apply_mask(self, mask: int) -> None:
        g = self.dark
        for x, y in _mask_cells(self.ver, mask):
            g[y][x] = not g[y][x]

    def penalty(self) -> int:
        s, g, score = self.size, self.dark, 0
        lines = [row for row in g] + [[g[y][x] for y in range(s)] for x in range(s)]
        finder_a = [True, False, True, True, True, False, True, False, False, False, False]
        finder_b = finder_a[::-1]
        for line in lines:
            run, prev = 0, None
            for v in line:
                if v == prev:
                    run += 1
                else:
                    if run >= 5:
                        score += PENALTY_N1 + run - 5
                    run, prev = 1, v
            if run >= 5:
                score += PENALTY_N1 + run - 5
            for k in range(len(line) - 10):
                window = line[k:k + 11]
                if window == finder_a or window == finder_b:
                    score += PENALTY_N3
        for y in range(s - 1):
            for x in range(s - 1):
                if g[y][x] == g[y][x + 1] == g[y + 1][x] == g[y + 1][x + 1]:
                    score += PENALTY_N2
        dark = sum(sum(row) for row in g)
        total = s * s
        k = (abs(dark * 20 - total * 10) + total - 1) // total - 1
        return score + k * PENALTY_N4


_MASKS = (
    lambda x, y: (x + y) % 2 == 0,
    lambda x, y: y % 2 == 0,
    lambda x, y: x % 3 == 0,
    lambda x, y: (x + y) % 3 == 0,
    lambda x, y: (x // 3 + y // 2) % 2 == 0,
    lambda x, y: x * y % 2 + x * y % 3 == 0,
    lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
    lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0,
)


@lru_cache(maxsize=None)
def _mask_cells(ver: int, mask: int) -> tuple:
    """Data modules flipped by a mask (depends only on the version)."""
    grid = _Grid(ver)
    grid.draw_function_patterns()
    f = _MASKS[mask]
    return tuple((x, y) for y in range(grid.size) for x in range(grid.size) if not grid.fixed[y][x] and f(x, y))


def encode(text: str, mask: int | None = None) -> list[list[bool]]:
    """Return the module matrix (True = dark), without the quiet zone."""
    payload = text.encode("utf-8")
    ver = _version_for(len(payload))
    codewords = _with_ecc(_data_codewords(payload, ver), ver)
    grid = _Grid(ver)
    grid.draw_function_patterns()
    grid.draw_codewords(codewords)
    if mask is None:
        best = None
        for m in range(8):
            grid.apply_mask(m)
            grid.draw_format(m)
            p = grid.penalty()
            if best is None or p < best[0]:
                best = (p, m)
            grid.apply_mask(m)                      # XOR again to undo
        mask = best[1]
    grid.apply_mask(mask)
    grid.draw_format(mask)
    return grid.dark


def svg(text: str, quiet: int = 4, size: str = "100%") -> str:
    """Self-contained SVG; one path, crisp edges, scales to any label size."""
    m = encode(text)
    n = len(m) + 2 * quiet
    path = "".join(f"M{x + quiet} {y + quiet}h1v1h-1z" for y, row in enumerate(m) for x, v in enumerate(row) if v)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}" width="{size}" height="{size}" '
            f'shape-rendering="crispEdges" role="img" aria-label="QR code"><rect width="{n}" height="{n}" fill="#fff"/>'
            f'<path d="{path}" fill="#000"/></svg>')
