"""Endless Emerald: reading NCER cell banks, to redraw a sprite whole and split it back into its tiles."""
import struct

SHAPES = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64), (1, 0): (16, 8), (1, 1): (32, 8),
          (1, 2): (32, 16), (1, 3): (64, 32), (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def cells(path):
    """The cells of an NCER file, each a list of OAMs (x, y, w, h, tile in 64-byte units)."""
    d = open(path, "rb").read()
    assert d[:4] == b"RECN"
    o = struct.unpack_from("<H", d, 12)[0]
    assert d[o:o + 4] == b"KBEC"
    n, attr = struct.unpack_from("<HH", d, o + 8)
    offset = struct.unpack_from("<I", d, o + 12)[0]
    base = o + 8 + offset
    size = 16 if attr & 1 else 8
    oam_base = base + n * size
    result = []
    for i in range(n):
        count, _, oam_offset = struct.unpack_from("<HHI", d, base + i * size)
        oams = []
        for j in range(count):
            a0, a1, a2 = struct.unpack_from("<HHH", d, oam_base + oam_offset + j * 6)
            y = a0 & 0xff
            y = y - 256 if y >= 128 else y
            x = a1 & 0x1ff
            x = x - 512 if x >= 256 else x
            w, h = SHAPES[(a0 >> 14, a1 >> 14)]
            oams.append(dict(x=x, y=y, w=w, h=h, tile=a2 & 0x3ff))
        result.append(oams)
    return result


def tile_map(path, png_width, cell=0):
    """Pairs ((x, y) in the assembled cell, (x, y) in the PNG) for each 8x8 tile, for 1D mapping in 64-byte units."""
    oams = cells(path)[cell]
    min_x = min(o["x"] for o in oams)
    min_y = min(o["y"] for o in oams)
    per_row = png_width // 8
    pairs = []
    for o in oams:
        first = o["tile"] * 2
        for ty in range(o["h"] // 8):
            for tx in range(o["w"] // 8):
                t = first + ty * (o["w"] // 8) + tx
                pairs.append(((o["x"] - min_x + tx * 8, o["y"] - min_y + ty * 8), ((t % per_row) * 8, (t // per_row) * 8)))
    return pairs
