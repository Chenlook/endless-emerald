#!/usr/bin/env python3
"""Endless Emerald: the recreated outdoor textures (Hoenn's towns and routes), painted in code after Emerald's.

Emerald's colors (sampled from pokeemerald's tiles) with the DS's density (32 texels a tile), soft shading and no
random noise: every repeating texture is periodic, so that it tiles without a seam, and every pattern is placed by a
fixed layout. Each function returns a Canvas (kit3d.py).
"""
import math

import numpy as np

from kit3d import Canvas, hexc, shade

OUTLINE = hexc("2c3a30")
GRASS = hexc("74c6a2")
GRASS_LIGHT = hexc("a6dcc4")
GRASS_DARK = hexc("4cae86")
PATH = hexc("a8dcc6")
PATH_SPECK = hexc("d6f0a8")
PATH_EDGE = hexc("3aa476")
LEAF_DARK = hexc("2e6a26")
LEAF = hexc("3f9036")
LEAF_MID = hexc("6cb850")
LEAF_LIGHT = hexc("a6e478")
LEAF_SHINE = hexc("d4ffa8")
TRUNK = hexc("7a5a3e")

# Tufts of the grass: (x, y, kind), in a 32x32 tile; the same in every tile, so the ground repeats evenly
TUFTS = [(3, 4, 0), (19, 2, 1), (11, 11, 0), (26, 12, 1), (5, 20, 1), (17, 19, 0), (28, 25, 0), (9, 28, 1),
         (23, 30, 1), (14, 6, 2), (30, 5, 2), (1, 13, 2), (21, 24, 2), (7, 2, 2)]


def blur(c, sigma, wrap=True):
    """Softens a canvas (a gaussian blur, done in Fourier space, so that a repeating texture stays seamless when
    wrap is True); transparent texels keep their alpha."""
    a = c.a
    if not wrap:
        pad = int(sigma * 3) + 1
        a = np.pad(a, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    h, w = a.shape[:2]
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None, :]
    kernel = np.exp(-2 * (math.pi * sigma) ** 2 * (fx * fx + fy * fy))
    out = a.copy()
    for ch in range(3):
        out[..., ch] = np.real(np.fft.ifft2(np.fft.fft2(a[..., ch]) * kernel))
    if not wrap:
        out = out[pad:-pad, pad:-pad]
    c.a[..., :3] = np.clip(out[..., :3], 0, 255)
    return c


def soften(c, amount=0.6, sigma=0.8, wrap=True):
    """Lowers a texture's contrast toward its mean color (amount 1 keeps it) and softens it: the DS's painted look
    instead of hard pixel art."""
    mean = c.a[..., :3][c.a[..., 3] > 0].mean(axis=0)
    c.a[..., :3] = mean + (c.a[..., :3] - mean) * amount
    return blur(c, sigma, wrap)


def wrap_px(c, x, y, color):
    c.px(x % c.w, y % c.h, color)


def grass(size=32):
    """Emerald's teal grass, painted soft as Black 2's: a gentle wash of lighter and darker patches (a few long
    waves, periodic) and small tufts of three blades, a little lighter than the ground, laid out evenly, all blurred,
    so that a field reads calm from the camera's distance."""
    c = Canvas(size, size, GRASS)
    ys, xs = np.mgrid[0:size, 0:size] / size * 2 * math.pi
    wash = 0.5 * np.sin(xs + 0.7 * np.sin(ys)) + 0.5 * np.sin(2 * ys + xs + 1.3)
    c.a[..., :3] = np.array(GRASS) + wash[..., None] * (np.array(GRASS_LIGHT) - np.array(GRASS)) * 0.18
    for x, y, kind in TUFTS:
        if kind == 2:
            continue
        light = shade(GRASS_LIGHT, 0.97 if kind else 1.0)
        for dx, dy in ((0, 0), (0, -1), (2, 0), (2, -1), (1, -1), (1, -2), (1, -3)):
            wrap_px(c, x + dx, y + dy, light)
        for dx in range(3):
            wrap_px(c, x + dx, y + 1, shade(GRASS, 0.95))
    return soften(c, 0.75, 0.7)


def path(size=32):
    """Emerald's path: a pale mint ground with soft light specks, blurred."""
    c = Canvas(size, size, PATH)
    for x, y, kind in TUFTS:
        wrap_px(c, x + 2, y + 3, PATH_SPECK if kind != 2 else shade(PATH, 0.95))
        if kind == 0:
            wrap_px(c, x + 3, y + 3, shade(PATH_SPECK, 0.97))
    return soften(c, 0.7, 0.8)


def path_transitions(tile=32):
    """The 16 ground pieces where grass and path meet, for the dual grid (each piece spans four tiles' centers; bit 1
    is its north-west corner's tile being path, 2 north-east, 4 south-west, 8 south-east), in a 4x4 grid. The border
    is rounded (the bilinear field of the corners), lightly waved with a period of a tile so that pieces join, and
    drawn as Emerald draws it: a dotted dark green line on the grass side, a light rim on the path side, each a texel
    or two wide (the distance to the border, from the field's gradient)."""
    g, p = grass(tile), path(tile)
    c = Canvas(tile * 4, tile * 4, GRASS)
    half = tile // 2

    def field(corners, u, v):
        value = (corners[0] * (1 - u) * (1 - v) + corners[1] * u * (1 - v) + corners[2] * (1 - u) * v
                 + corners[3] * u * v)
        return value + 0.06 * math.sin(2 * math.pi * (2 * u + 0.25)) * math.sin(2 * math.pi * (2 * v + 0.6))

    for bits in range(16):
        corners = [(bits >> i) & 1 for i in range(4)]
        ox, oy = (bits % 4) * tile, (bits // 4) * tile
        for y in range(tile):
            for x in range(tile):
                u, v = (x + 0.5) / tile, (y + 0.5) / tile
                value = field(corners, u, v) - 0.5
                e = 0.5 / tile
                gu = (field(corners, u + e, v) - field(corners, u - e, v)) / 2
                gv = (field(corners, u, v + e) - field(corners, u, v - e)) / 2
                distance = value / max(1e-6, math.hypot(gu, gv))  # in texels, positive on the path side
                tx, ty = (x + half) % tile, (y + half) % tile
                if bits in (0, 15):
                    distance = 99 if bits == 15 else -99
                if distance >= 0:
                    color = p.a[ty, tx, :3] if distance >= 1.5 else shade(PATH, 1.07)
                elif distance >= -2.5:
                    # A soft shaded border on the grass side, darkest at the edge
                    t = (distance + 2.5) / 2.5
                    color = np.array(g.a[ty, tx, :3]) * (1 - 0.16 * t)
                else:
                    color = g.a[ty, tx, :3]
                c.a[oy + y, ox + x, :3] = color
    # Softened piece by piece (not across pieces, which are atlas cells)
    for bits in range(16):
        ox, oy = (bits % 4) * tile, (bits // 4) * tile
        piece = Canvas(tile, tile)
        piece.a = c.a[oy:oy + tile, ox:ox + tile].copy()
        blur(piece, 0.6, wrap=True)
        c.a[oy:oy + tile, ox:ox + tile] = piece.a
    return c


def leaf_clump(c, cx, cy, r, light=1.0):
    """A round clump of leaves lit from the top left: a dark rim, then small leaf scales in rows (each a lit arc over
    a shaded one), lighter toward the clump's lit side, as Emerald's trees are drawn."""
    ys, xs = np.mgrid[0:c.h, 0:c.w]
    dx, dy = (xs + 0.5 - cx) / r, (ys + 0.5 - cy) / r
    d = dx * dx + dy * dy
    rim = d <= (1 + 1.2 / r) ** 2
    c.a[rim, :3] = shade(LEAF_DARK, 0.85 * light)
    c.a[rim, 3] = 255
    inside = d <= 1
    # Light: 1 at the top left, 0 at the bottom right
    lit = np.clip(0.55 - 0.45 * (dx * 0.6 + dy * 0.8) - 0.25 * d, 0, 1)
    # Leaf scales: 6x5 texel cells, every other row shifted by 3; each scale is a rounded leaf, its top lit, a dark
    # arc under it where the next leaf overlaps
    row = np.floor((ys - cy) / 5)
    lx = (xs - cx + 3 * (row % 2)) % 6 - 2.5
    ly = (ys - cy) % 5 - 1.5
    e = (lx / 3.2) ** 2 + (ly / 2.6) ** 2
    tones = [shade(LEAF_DARK, light), shade(LEAF, light), shade(LEAF_MID, light), shade(LEAF_LIGHT, light),
             LEAF_SHINE]
    level = lit * 3.0 + 0.4 + np.where(e > 0.85, -1.3, np.where((ly < -0.4) & (e < 0.5), 0.7, 0))
    level = np.clip(np.round(level), 0, 4).astype(int)
    level = np.where((level == 4) & (lit < 0.7), 3, level)
    for index, tone in enumerate(tones):
        mask = inside & (level == index)
        c.a[mask, :3] = tone


def tree(w=64, h=128):
    """Emerald's round tree, two tiles wide (the texture's width), standing at the bottom of the texture, drawn taller
    than Emerald's for the 3D view: a trunk that shows under the canopy, and a canopy of leaf clumps a little narrower
    than the two tiles, so that neighbouring trees part and a forest doesn't read as one wall. Transparent around."""
    c = Canvas(w, h, (0, 0, 0), 0)
    base = h - 3
    trunk = 18
    c.rect(27, base - trunk, 10, trunk, TRUNK)
    c.rect(27, base - trunk, 3, trunk, shade(TRUNK, 1.25))
    c.rect(34, base - trunk, 3, trunk, shade(TRUNK, 0.7))
    c.rect(25, base - 2, 14, 2, shade(TRUNK, 0.75))
    c.rect(23, base, 18, 2, shade(TRUNK, 0.55))
    c.rect(31, base - 16, 1, 6, shade(TRUNK, 0.7))
    top = base - 90
    clumps = [(32, top + 14, 13, 1.06), (19, top + 24, 12, 1.0), (45, top + 24, 12, 0.97),
              (32, top + 33, 14, 1.02), (14, top + 41, 10, 0.94), (50, top + 41, 10, 0.9),
              (23, top + 49, 12, 0.9), (41, top + 49, 12, 0.88), (32, top + 55, 12, 0.85)]
    for cx, cy, r, light in clumps:
        leaf_clump(c, cx, cy, r, light)
    c.rect(28, top + 67, 8, 2, shade(TRUNK, 0.5))
    soften(c, 0.85, 0.0)
    return c


def tall_grass(size=32):
    """Emerald's tall grass: rosettes of long pointed leaves, dark with lit midribs, in two staggered rows,
    transparent around (one tile, repeating along a row)."""
    c = Canvas(size, size, (0, 0, 0), 0)
    for row, (y0, light) in enumerate(((17, 0.9), (31, 1.0))):
        for i in range(2):
            x0 = i * 16 + (8 if row == 0 else 0) + 8
            for angle, length in ((-70, 12), (-40, 14), (-110, 14), (-15, 10), (-165, 10), (-90, 15)):
                t = math.radians(angle)
                for step in range(length):
                    f = step / length
                    width = max(0.0, 2.6 * math.sin(math.pi * min(1.0, f * 1.15)))
                    px, py = x0 + math.cos(t) * step, y0 + math.sin(t) * step
                    nx, ny = -math.sin(t), math.cos(t)
                    for k in np.arange(-width, width + 0.01, 0.5):
                        qx, qy = int(round(px + nx * k)) % size, int(round(py + ny * k))
                        if 0 <= qy < size:
                            color = shade(LEAF, light) if k < -0.4 else shade(LEAF_DARK, light)
                            if abs(k) < 0.4:
                                color = shade(LEAF_MID if f > 0.2 else LEAF, light)
                            c.px(qx, qy, color)
                tip = (int(round(x0 + math.cos(t) * length)) % size, int(round(y0 + math.sin(t) * length)))
                c.px(*tip, shade(LEAF_LIGHT, light))
    return c


def flowers(size=32):
    """Emerald's red flowers: a low bush of leaves with three pink-red blossoms (yellow hearts), transparent around."""
    c = Canvas(size, size, (0, 0, 0), 0)
    for cx, cy, r in ((9, 22, 7), (23, 22, 7), (16, 25, 7)):
        c.ellipse(cx, cy, r + 1, r - 1, LEAF_DARK)
        c.ellipse(cx, cy - 1, r, r - 2, LEAF)
        c.ellipse(cx - 2, cy - 3, r * 0.5, r * 0.35, LEAF_MID)
    for cx, cy in ((9, 15), (23, 15), (16, 19)):
        c.ellipse(cx, cy, 5, 4.5, hexc("a8283c"))
        c.ellipse(cx, cy, 4.2, 3.8, hexc("e8506a"))
        c.ellipse(cx - 1, cy - 1, 2.4, 2, hexc("ffb0b8"))
        c.ellipse(cx, cy, 1.4, 1.4, hexc("f8d860"))
    return c


def ledge(w=32, h=32):
    """Emerald's ledge: a ridge of rounded brown rocks, seen from the front and above, transparent above it (one tile,
    repeating along the ridge). The rocks are lit on top, shaded under, with dark gaps between them."""
    c = Canvas(w, h, (0, 0, 0), 0)
    rock, dark, light = hexc("8e6260"), hexc("553840"), hexc("c49c92")
    for row, (y0, size, shift) in enumerate(((14, 7, 0), (22, 8, 4))):
        for i in range(-1, w // 8 + 1):
            cx = (i * 8 + shift + 4)
            for dx in (0, w, -w):
                x = cx + dx
                c.ellipse(x, y0 + 2, size * 0.75, size * 0.7, dark)
                c.ellipse(x, y0 + 1, size * 0.66, size * 0.6, shade(rock, 0.94 if row else 1.0))
                c.ellipse(x - 1, y0 - 1, size * 0.4, size * 0.3, shade(rock, 1.15))
                c.ellipse(x - 2, y0 - 2, size * 0.16, size * 0.12, light)
    c.rect(0, h - 2, w, 2, dark)
    return c


def shadow(size=32):
    """A tree's or a building's shadow on the grass: a darker grass ellipse with a dithered rim."""
    c = Canvas(size, size, (0, 0, 0), 0)
    ys, xs = np.mgrid[0:size, 0:size]
    d = ((xs + 0.5 - size / 2) / (size / 2)) ** 2 + ((ys + 0.5 - size / 2) / (size / 2.6)) ** 2
    inner = d <= 0.7
    rim = (d > 0.7) & (d <= 1) & ((xs + ys) % 2 == 0)
    for mask in (inner, rim):
        c.a[mask, :3] = shade(GRASS, 0.78)
        c.a[mask, 3] = 255
    return c


def door_mat(size=32):
    """The worn sandy spot in front of a door (Emerald's), soft-edged."""
    c = Canvas(size, size, (0, 0, 0), 0)
    sand = hexc("ecdc98")
    ys, xs = np.mgrid[0:size, 0:size]
    d = ((xs + 0.5 - 16) / 13) ** 2 + ((ys + 0.5 - 16) / 10) ** 2
    for limit, color in ((1.0, shade(sand, 0.92)), (0.75, sand), (0.3, shade(sand, 1.06))):
        mask = d <= limit
        if limit == 1.0:
            mask &= (d <= 0.85) | ((xs + ys) % 2 == 0)
        c.a[mask, :3] = color
        c.a[mask, 3] = 255
    return c


# ---------------------------------------------------------------- buildings

def roof_tiles(base="e8884a", size=32):
    """Emerald's clay roof tiles (the houses' orange roofs): rows of rounded tiles, each lit on its top and shaded
    under its lip, the rows offset by half a tile, 8 texels a row (repeating every 32 texels both ways)."""
    base = hexc(base)
    c = Canvas(size, size, base)
    for row in range(size // 8):
        y = row * 8
        shift = 4 if row % 2 else 0
        c.rect(0, y, size, 8, base)
        c.hline(0, y, size, shade(base, 1.18))
        c.hline(0, y + 1, size, shade(base, 1.08))
        c.hline(0, y + 6, size, shade(base, 0.86))
        c.hline(0, y + 7, size, shade(base, 0.62))
        for x in range(0, size, 8):
            sx = (x + shift) % size
            c.vline(sx, y + 1, 6, shade(base, 0.78))
            c.vline((sx + 1) % size, y + 1, 5, shade(base, 1.12))
            c.px((sx + 4) % size, y + 3, shade(base, 1.22))
    return c


def roof_ribs(base="a8b46a", size=32):
    """The lab's ribbed metal roof (olive in Emerald): panels 8 texels wide with a raised rib, joints every 16
    texels down the slope (repeating every 32 texels)."""
    base = hexc(base)
    c = Canvas(size, size, base)
    for x in range(0, size, 8):
        c.vline(x, 0, size, shade(base, 1.2))
        c.vline(x + 1, 0, size, shade(base, 1.08))
        c.vline(x + 6, 0, size, shade(base, 0.9))
        c.vline(x + 7, 0, size, shade(base, 0.72))
    for y in (0, 16):
        c.hline(0, y + 14, size, shade(base, 0.8))
        c.hline(0, y + 15, size, shade(base, 0.68))
    return c


def plaster(w, h, base="f2ead0", band="d8c898", band_height=0):
    """A plastered wall, soft, with a darker band along the bottom (band_height texels) and a shaded foot."""
    base = hexc(base)
    c = Canvas(w, h, base)
    c.vgradient(0, 0, w, h, shade(base, 0.96), shade(base, 1.02))
    for i in range(0, w, 16):
        for j in range(3, h - band_height, 9):
            c.px((i + j * 5) % w, j, shade(base, 0.95))
    if band_height:
        c.rect(0, h - band_height, w, band_height, hexc(band))
        c.hline(0, h - band_height, w, shade(hexc(band), 1.1))
    c.hline(0, h - 2, w, shade(base, 0.7))
    c.hline(0, h - 1, w, shade(base, 0.55))
    c.hline(0, 0, w, shade(base, 0.62))
    c.hline(0, 1, w, shade(base, 0.8))
    return c


def pillar(c, x, y, w, h, base="c89850"):
    base = hexc(base)
    c.rect(x, y, w, h, base)
    c.vline(x, y, h, OUTLINE)
    c.vline(x + w - 1, y, h, OUTLINE)
    c.vline(x + 1, y, h, shade(base, 1.25))
    c.vline(x + w - 2, y, h, shade(base, 0.72))
    c.rect(x, y, w, 3, shade(base, 0.8))


def window_glass(c, x, y, w, h, frame="8a8c98", glass="5cb0e0", mullions=1):
    """A window: a frame, a sill, blue glass with a light sky reflection and mullions."""
    frame, glass = hexc(frame), hexc(glass)
    c.rect(x - 1, y - 1, w + 2, h + 2, OUTLINE)
    c.rect(x, y, w, h, frame)
    c.vgradient(x + 2, y + 2, w - 4, h - 4, shade(glass, 1.15), shade(glass, 0.85))
    for i in range(0, w - 4, 3):
        c.px(x + 3 + i, y + 2 + (i // 2) % (h - 5), shade(glass, 1.4))
    for m in range(1, mullions + 1):
        mx = x + m * w // (mullions + 1)
        c.vline(mx, y + 1, h - 2, frame)
    c.hline(x + 2, y + h // 2, w - 4, shade(frame, 0.9))
    c.rect(x - 2, y + h, w + 4, 2, shade(frame, 1.15))
    c.hline(x - 2, y + h + 2, w + 4, OUTLINE)


def wooden_door(c, x, y, w, h, base="b47c40"):
    """Emerald's house door: vertical boards in a dark frame, a small window row at the top, a brass knob."""
    base = hexc(base)
    c.rect(x - 1, y - 1, w + 2, h + 1, OUTLINE)
    c.rect(x, y, w, h, base)
    for i in range(x + 3, x + w - 1, 4):
        c.vline(i, y + 2, h - 3, shade(base, 0.8))
        c.vline(i + 1, y + 2, h - 3, shade(base, 1.12))
    c.rect(x + 2, y + 2, w - 4, 5, shade(base, 0.7))
    for i in range(x + 3, x + w - 3, 4):
        c.rect(i, y + 3, 2, 3, hexc("e8d8a8"))
    c.rect(x + w - 5, y + h // 2 + 2, 2, 2, hexc("f8d860"))
    c.hline(x, y + h - 1, w, shade(base, 0.6))


def house_front(door_index, tiles=5, h=60):
    """The front of the player's (and the rival's) house: cream plaster over a beige band, wooden pillars at the
    corners and around the door (the door_index-th tile), a window over the other side."""
    w = tiles * 32
    c = plaster(w, h, band_height=14)
    door_x = door_index * 32 + 5
    wooden_door(c, door_x, h - 44, 22, 44)
    pillar(c, 0, 0, 6, h)
    pillar(c, w - 6, 0, 6, h)
    pillar(c, door_x - 6, 0, 5, h)
    pillar(c, door_x + 23, 0, 5, h)
    # The window in the middle of the wider side
    if door_index >= tiles // 2:
        wx = (door_x - 6) // 2 - 20
    else:
        wx = (door_x + 28 + w) // 2 - 20
    window_glass(c, wx, 16, 40, 18)
    return c


def lab_front(door_index, tiles=7, h=60):
    """Professor Birch's lab: light stone walls with block joints, a green band under the roof, two green-framed
    windows on the left, grey columns around the green glass door and at the corners, a stone base."""
    w = tiles * 32
    stone = hexc("e6e8d0")
    c = Canvas(w, h, stone)
    for row, y in enumerate(range(8, h - 6, 6)):
        c.hline(0, y, w, shade(stone, 0.9))
        for x in range((row % 2) * 8, w, 16):
            c.vline(x, y + 1, 5, shade(stone, 0.9))
            c.px(x + 1, y + 1, shade(stone, 1.06))
    c.rect(0, 0, w, 8, hexc("78b848"))
    c.hline(0, 0, w, OUTLINE)
    c.hline(0, 1, w, shade(hexc("78b848"), 1.2))
    c.hline(0, 7, w, shade(hexc("78b848"), 0.65))
    c.rect(0, h - 6, w, 6, hexc("b8bca8"))
    c.hline(0, h - 6, w, shade(hexc("b8bca8"), 1.15))
    c.hline(0, h - 1, w, OUTLINE)
    for i in range(2):
        window_glass(c, 26 + i * 34, 16, 28, 18, frame="58a040", glass="58b8d0")
    door_x = door_index * 32 + 4
    c.rect(door_x - 1, h - 46, 26, 46, OUTLINE)
    c.rect(door_x, h - 45, 24, 45, hexc("70b858"))
    c.vgradient(door_x + 3, h - 42, 18, 38, hexc("a8e088"), hexc("5ca048"))
    c.rect(door_x + 15, h - 38, 3, 26, hexc("e0f8d0"))
    for x in (0, w - 8, door_x - 9, door_x + 27):
        metal = hexc("a0a4b0")
        c.rect(x, 8, 8, h - 14, metal)
        c.vline(x, 8, h - 14, OUTLINE)
        c.vline(x + 7, 8, h - 14, OUTLINE)
        c.vline(x + 1, 8, h - 14, shade(metal, 1.3))
        c.vline(x + 6, 8, h - 14, shade(metal, 0.7))
    return c


def fascia(w=64, h=8):
    """The white band under the upper roof of the houses."""
    c = Canvas(w, h, hexc("f4f0e4"))
    c.hline(0, 0, w, shade(hexc("f4f0e4"), 0.7))
    c.hline(0, h - 1, w, shade(hexc("f4f0e4"), 0.6))
    for x in range(0, w, 16):
        c.vline(x, 1, h - 2, shade(hexc("f4f0e4"), 0.85))
    return c


def vent_side(w=64, h=16):
    """The lab's round roof vent, its side: grey metal with a lit band."""
    metal = hexc("a8acb8")
    c = Canvas(w, h, metal)
    c.vgradient(0, 0, w, h, shade(metal, 1.15), shade(metal, 0.8))
    c.hline(0, 0, w, shade(metal, 1.3))
    c.hline(0, h - 1, w, OUTLINE)
    for x in range(0, w, 8):
        c.vline(x, 1, h - 2, shade(metal, 0.85))
    return c


def vent_top(size=32):
    """The vent's top: a grey ring around a dark opening."""
    c = Canvas(size, size, hexc("a8acb8"))
    c.ellipse(16, 16, 16, 16, hexc("c8ccd8"))
    c.ellipse(16, 16, 11, 11, hexc("8a8e98"))
    c.ellipse(16, 17, 8, 8, hexc("5a5e68"))
    c.ellipse(13, 11, 4, 3, hexc("e8ecf4"))
    return c


def sign_face(w=32, h=24, frame="4870c0"):
    """Emerald's town sign: a white board in a blue frame with lines of text."""
    c = Canvas(w, h, hexc(frame))
    c.frame(0, 0, w, h, OUTLINE)
    c.rect(2, 2, w - 4, h - 4, hexc("f8f8f0"))
    c.hline(2, 2, w - 4, hexc("ffffff"))
    for i, y in enumerate((6, 10, 14, 18)):
        c.hline(5, y, w - 10 - (i % 2) * 6, hexc(frame) if i == 0 else hexc("8890a8"))
    return c


def metal(w=16, h=16, base="9098a8"):
    base = hexc(base)
    c = Canvas(w, h, base)
    c.vline(0, 0, h, shade(base, 1.25))
    c.vline(w - 1, 0, h, shade(base, 0.7))
    return c


LETTERS = {  # 3x5 pixel letters for the buildings' signs
    "P": ["111", "101", "111", "100", "100"], ".": ["000", "000", "000", "000", "010"],
    "C": ["111", "100", "100", "100", "111"], "M": ["101", "111", "111", "101", "101"],
    "A": ["010", "101", "111", "101", "101"], "R": ["110", "101", "110", "101", "101"],
    "T": ["111", "010", "010", "010", "010"],
}


def text(c, x, y, word, color, scale=2):
    for letter in word:
        for row, bits in enumerate(LETTERS[letter]):
            for col, bit in enumerate(bits):
                if bit == "1":
                    c.rect(x + col * scale, y + row * scale, scale, scale, color)
        x += 4 * scale


def service_front(door_index, word, color, tiles=4, h=60):
    """The Pokémon Center's or the Mart's front: white panels over a pale blue base, a colored band under the roof,
    glass sliding doors (two leaves) on the door's tile, a sign with the building's name beside them."""
    w = tiles * 32
    color = hexc(color)
    white = hexc("f4f6fa")
    c = Canvas(w, h, white)
    c.vgradient(0, 0, w, h, shade(white, 1.0), shade(white, 0.95))
    c.rect(0, 0, w, 9, color)
    c.hline(0, 0, w, OUTLINE)
    c.hline(0, 1, w, shade(color, 1.25))
    c.hline(0, 8, w, shade(color, 0.6))
    base = hexc("a8c4e8")
    c.rect(0, h - 10, w, 10, base)
    c.hline(0, h - 10, w, shade(base, 1.2))
    c.hline(0, h - 1, w, OUTLINE)
    for x in range(0, w, 32):
        c.vline(x, 9, h - 19, shade(white, 0.85))
    # The doors: two glass leaves in a grey frame
    door_x = door_index * 32 + 2
    frame = hexc("8890a0")
    c.rect(door_x - 1, h - 42, 30, 42, OUTLINE)
    c.rect(door_x, h - 41, 28, 41, frame)
    for leaf in (0, 14):
        c.vgradient(door_x + 2 + leaf, h - 39, 11, 38, hexc("a8dcf8"), hexc("4890d0"))
        c.vline(door_x + 4 + leaf, h - 37, 20, hexc("e0f4ff"))
    # The sign
    sign_w = len(word) * 8 + 4
    sign_x = (door_index + 1) * 32 + 6 if door_index + 1 < tiles else 4
    c.rect(sign_x - 1, 14, sign_w + 2, 16, OUTLINE)
    c.rect(sign_x, 15, sign_w, 14, hexc("fcfcfc"))
    text(c, sign_x + 3, 17, word, color, 2)
    return c


def emblem(size=32, color="e05050"):
    """The emblem on the front of the Pokémon Center and the Mart (v0.18, drawn as Emerald's): a pale disc with a
    dark rim, a ring of the building's color cut left and right by a white band, a white ring inside it, a disc of
    the color in the middle with a white center, a shine on the upper left."""
    c = Canvas(size, size, (0, 0, 0), 0)
    color = hexc(color)
    dark = hexc("4a4e62")
    ys, xs = np.mgrid[0:size, 0:size] + 0.5
    r = np.hypot(xs - 16, ys - 16)
    band = np.abs(ys - 16) < 1.6

    def paint_where(mask, value):
        c.a[mask, :3] = value
        c.a[mask, 3] = 255

    paint_where(r <= 15.9, dark)
    paint_where(r <= 14.5, hexc("dfe3ec"))
    paint_where((r <= 14.5) & (ys < 16) & (xs + ys < 26), hexc("f4f6fa"))
    paint_where((r <= 12.2) & (r > 8.0), color)
    paint_where((r <= 12.2) & (r > 8.0) & (ys > 17), shade(color, 0.85))
    paint_where((r <= 12.2) & (r > 8.0) & (xs + ys < 22), shade(color, 1.18))
    paint_where((r <= 12.2) & (r > 7.2) & band, hexc("f4f6fa"))
    paint_where((r <= 8.0) & (r > 4.8), hexc("f8f8fc"))
    paint_where((r <= 4.8), color)
    paint_where((r <= 2.0), hexc("ffffff"))
    paint_where((r > 12.2) & (r <= 13.0), shade(hexc("dfe3ec"), 0.85))
    return c


def truck_logo(size=32):
    """The logo on the side of the moving truck (Emerald's: a Poké Ball drawn in lighter blue lines on the cargo
    box): a ring, the band across it and the button, pale indigo with a soft shadow line under each stroke."""
    c = Canvas(size, size, (0, 0, 0), 0)
    light, dark = hexc("a8b4f0"), hexc("3a427e")
    ys, xs = np.mgrid[0:size, 0:size] + 0.5
    r = np.hypot(xs - size / 2, ys - size / 2)
    band = (np.abs(ys - size / 2) < 1.4) & (r < 14.5)

    def paint_where(mask, value):
        c.a[mask, :3] = value
        c.a[mask, 3] = 255

    paint_where(((r <= 15) & (r > 12.6)) | band | ((r <= 5.4) & (r > 3.4)), dark)
    paint_where(((r <= 14.4) & (r > 13.0)) | (band & (ys < size / 2 + 0.6)) | ((r <= 4.8) & (r > 3.8)), light)
    return c


def pc_sign(word="P.C", color="e2584e", w=40, h=20):
    """Emerald's big sign beside the Pokémon Center's doors (v0.18): a white panel with a grey frame, the word in
    large bold letters of the building's color, a row of small dashes under it."""
    color = hexc(color)
    c = Canvas(w, h, hexc("8890a4"))
    c.rect(1, 1, w - 2, h - 2, hexc("fcfcfe"))
    c.hline(1, h - 2, w - 2, hexc("dde0ea"))
    scale = 3  # one texel for one screen pixel: the sign is 28 units wide
    width = len(word) * 4 * scale - scale
    x0, y0 = (w - width) // 2, 2
    # Bold: each letter drawn twice, one texel apart, the second darker as a shadow
    text(c, x0 + 1, y0 + 1, word, shade(color, 0.7), scale)
    text(c, x0, y0, word, color, scale)
    for k in range(4):
        c.rect(5 + k * 8, h - 3, 5, 1, color)
    return c
# ---------------------------------------------------------------- Endless Emerald v0.14: the DS-quality ground and trees

TURF = [hexc("3f9466"), hexc("56aa72"), hexc("70be7e"), hexc("8ecf88"), hexc("b4e29c")]
SAND = hexc("e2cf98")
SAND_DARK = hexc("c8b07a")
SAND_LIGHT = hexc("f0e2b4")
CANOPY = [hexc("1f4a2a"), hexc("2a6634"), hexc("348238"), hexc("4c9c40"), hexc("70b850"), hexc("9cd068"),
          hexc("c8e88c")]
BARK = [hexc("4a3428"), hexc("6a4c36"), hexc("8a6646"), hexc("a8845e")]


def turf_clumps(c, period_x, period_y, step_x=16, step_y=8, height=10, wrap=True, mask=None):
    """Black 2's turf: rows of blade clumps, drawn from the back row to the front one so that each row overlaps the
    one behind it; each clump is a fan of pointed blades, lit at the tips and darker at the foot. The rows are
    staggered and the clumps' sizes follow a fixed pattern, so the texture repeats without a seam."""
    sizes = [1.0, 0.8, 0.92, 0.7, 0.86, 1.0, 0.76, 0.9]
    rows = period_y // step_y
    cols = period_x // step_x
    # The first row again at the end, only where it wraps past the top: it stands in front of the last row there
    for r, wrapped_only in [(r, False) for r in range(rows)] + [(0, True)]:
        cy = r * step_y + 3
        for k in range(cols):
            cx = k * step_x + (step_x // 2 if r % 2 else 0) + (r * 3) % 3
            s = sizes[(k * 3 + r * 5) % len(sizes)]
            h = height * s
            half = step_x * 0.7
            for dx in range(-int(half) - 1, int(half) + 2):
                # The blades' tips: a saw edge, a point every 3 texels, higher in the middle of the clump
                f = abs(dx) / (half + 1)
                if f >= 1:
                    continue
                tip = h * (1 - f * f) * (0.55 + 0.45 * abs(math.cos(math.pi * dx / 3)))
                top = cy - tip
                for y in range(int(math.floor(top)), cy + 2):
                    t = (y - top) / max(1.0, cy + 2 - top)  # 0 at the tip, 1 at the foot
                    level = 4 - t * 3.2 - (0.6 if dx > 0 else 0) - (0.4 if f > 0.75 else 0)
                    level = int(np.clip(round(level), 0, 4))
                    x, yy = cx + dx, y
                    if wrapped_only and y >= 0:
                        continue
                    if wrap:
                        x, yy = x % c.w, yy % c.h
                    elif not (0 <= x < c.w and 0 <= yy < c.h):
                        continue
                    if mask is not None and not mask(x, yy):
                        continue
                    c.a[yy, x, :3] = TURF[level]
                    c.a[yy, x, 3] = 255


def grass(size=64):
    """Hoenn's grass at Black 2's quality: a turf of overlapping blade clumps in five soft greens (Emerald's fresh
    teal-green, a little warmer), over a gentle wash, repeating every two tiles."""
    c = Canvas(size, size, TURF[1])
    turf_clumps(c, size, size)
    c = soften(c, 0.78, 0.45)
    ys, xs = np.mgrid[0:size, 0:size] / size * 2 * math.pi
    wash = 0.5 * np.sin(xs + 0.8 * np.sin(ys)) + 0.5 * np.sin(ys - xs * 1 + 1.1)
    c.a[..., :3] *= (1 + 0.035 * wash)[..., None]
    return c


def sand(size=32):
    """The paths: warm, light, trodden earth, softly mottled, with a few small pebbles (lit on top, a shadow under);
    one tile a repeat, so that the path's edges (a tile each) join it."""
    c = Canvas(size, size, SAND)
    ys, xs = np.mgrid[0:size, 0:size] / size * 2 * math.pi
    mottle = (np.sin(2 * xs + np.sin(ys)) + np.sin(3 * ys + 0.7 * np.sin(2 * xs) + 0.4)
              + 0.6 * np.sin(4 * (xs + ys) + 1.3))
    c.a[..., :3] = SAND + mottle[..., None] * (SAND_LIGHT - SAND) * 0.16
    for x, y, s in ((5, 7, 1), (21, 4, 0), (13, 18, 1), (27, 22, 0), (7, 27, 0), (19, 12, 0)):
        c.rect(x, y + 1, 2 + s, 1, SAND_DARK)
        c.rect(x, y, 2 + s, 1, SAND_LIGHT)
        c.px(x - 1, y + 1, shade(SAND, 0.95))
    return soften(c, 0.9, 0.5)


def path_edges(tile=32):
    """The path's 16 edge pieces for the dual grid (bit 1: the piece's north-west tile is path, 2 north-east,
    4 south-west, 8 south-east), drawn over the grass: the earth where the field of the corners says path, transparent
    elsewhere (the grass shows through), and along the border a fringe of the turf's blades leaning over the earth,
    with a soft dark rim on the earth under it, as Black 2's paths (michi01a) are edged."""
    earth = sand(tile)
    c = Canvas(tile * 4, tile * 4, (0, 0, 0), 0)

    def field(corners, u, v):
        value = (corners[0] * (1 - u) * (1 - v) + corners[1] * u * (1 - v) + corners[2] * (1 - u) * v
                 + corners[3] * u * v)
        return value + 0.05 * math.sin(2 * math.pi * (2 * u + 0.25)) * math.sin(2 * math.pi * (2 * v + 0.6))

    for bits in range(1, 16):
        corners = [(bits >> i) & 1 for i in range(4)]
        ox, oy = (bits % 4) * tile, (bits // 4) * tile
        piece = Canvas(tile, tile, (0, 0, 0), 0)
        dist = np.full((tile, tile), 99.0)
        for y in range(tile):
            for x in range(tile):
                u, v = (x + 0.5) / tile, (y + 0.5) / tile
                if bits == 15:
                    d = 99
                else:
                    e = 0.5 / tile
                    gu = (field(corners, u + e, v) - field(corners, u - e, v)) / 2
                    gv = (field(corners, u, v + e) - field(corners, u, v - e)) / 2
                    d = (field(corners, u, v) - 0.5) / max(1e-6, math.hypot(gu, gv)) / 2
                dist[y, x] = d
                if d >= 0:
                    tx, ty = (x + tile // 2) % tile, (y + tile // 2) % tile
                    color = earth.a[ty, tx, :3]
                    piece.a[y, x, :3] = color
                    piece.a[y, x, 3] = 255
        if bits != 15:
            # The fringe: blade tips over the border, two to four texels into the earth, a shadow on the earth under
            # them
            for y in range(tile):
                for x in range(tile):
                    d = dist[y, x]
                    jag = 0.5 + 0.5 * math.sin(x * 1.05 + y * 0.35) * math.sin(y * 1.05 - x * 0.3 + 1)
                    edge = 1.6 + 2.2 * jag
                    if -1.5 <= d < edge:
                        level = 2 if d < edge - 1.6 else 3 if d < edge - 0.7 else 4
                        piece.a[y, x, :3] = TURF[level]
                        piece.a[y, x, 3] = 255
                    elif edge <= d < edge + 1:
                        piece.a[y, x, :3] = piece.a[y, x, :3] * 0.9
        c.paste(piece, ox, oy)
    return c


def leaf_mass(c, puffs, light_dir=(-0.45, -0.75, 0.5), outline=True):
    """A tree's crown as Black 2 paints it: puffs (cx, cy, r) are spheres; each texel takes the nearest surface, lit
    by light_dir (from the top left, toward the camera) in seven greens, with a faint leaf pattern, a darker tone where
    a puff passes under another, and a soft dark edge on the shadowed side."""
    h, w = c.h, c.w
    ys, xs = np.mgrid[0:h, 0:w] + 0.5
    best = np.full((h, w), -1e9)
    nx = np.zeros((h, w)); ny = np.zeros((h, w)); nz = np.zeros((h, w)); owner = np.full((h, w), -1)
    for i, (cx, cy, r) in enumerate(puffs):
        dx, dy = (xs - cx) / r, (ys - cy) / r
        d2 = dx * dx + dy * dy
        inside = d2 < 1
        z = np.sqrt(np.clip(1 - d2, 0, 1)) * r * 0.4 + cy * 0.6  # lower puffs are nearer the camera
        take = inside & (z > best)
        best[take] = z[take]
        nx[take], ny[take], nz[take] = dx[take], dy[take], np.sqrt(np.clip(1 - d2[take], 0, 1))
        owner[take] = i
    cover = owner >= 0
    L = np.array(light_dir) / np.linalg.norm(light_dir)
    lam = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    # A leaf pattern: small scales, lit on their upper edge
    bump = np.sin(xs * 1.3 + 2 * np.sin(ys * 0.9)) * np.sin(ys * 1.1 + xs * 0.4 + 1.7 * np.sin(xs * 0.7))
    level = 0.5 + lam * 5.3 + bump * 0.55
    # Shadow where a puff dips under its neighbor (near the edge of the owning puff)
    # Each puff casts a shadow on the puffs it overlaps below it: the texels a little under another puff's edge
    shadowed = np.zeros((h, w), dtype=bool)
    for k in (2, 3, 4):
        above = np.full((h, w), -1)
        above[k:, :] = owner[:-k, :]
        shadowed |= (above >= 0) & (above != owner) & (owner >= 0) & (np.array([p[1] for p in puffs])[np.clip(above, 0, None)] < np.array([p[1] for p in puffs])[np.clip(owner, 0, None)])
    level -= np.where(shadowed, 1.6, 0)
    level = np.clip(np.round(level), 0, 6).astype(int)
    for index, tone in enumerate(CANOPY):
        m = cover & (level == index)
        c.a[m, :3] = tone
        c.a[m, 3] = 255
    if outline:
        # A soft outline: the silhouette's lower and right edge in the darkest green
        sil = cover.copy()
        for dy, dx in ((1, 0), (0, 1)):
            shifted = np.zeros_like(sil)
            shifted[:h - dy, :w - dx] = sil[dy:, dx:]
            ring = sil & ~shifted
            c.a[ring, :3] = CANOPY[0]
    return cover


def tree_pair(w=64, h=128):
    """Two variants of Hoenn's round tree side by side (each 64 texels: two tiles), standing at the bottom of the
    texture: a short trunk with roots, and a crown of three tiers of puffs, narrower than its two tiles so that trees
    part, painted with Black 2's smooth light (leaf_mass). A row of trees alternates the two."""
    c = Canvas(w * 2, h, (0, 0, 0), 0)
    for variant in range(2):
        t = Canvas(w, h, (0, 0, 0), 0)
        base = h - 2
        # Trunk and roots
        trunk_top = base - 26
        for y in range(trunk_top, base):
            spread = 0 if y < base - 5 else (y - (base - 5)) * 1.2
            x0, x1 = 28 - spread, 36 + spread
            for x in range(int(x0), int(math.ceil(x1))):
                f = (x - x0) / max(1, x1 - x0)
                tone = 3 if f < 0.25 else 2 if f < 0.6 else 1
                t.px(x, y, BARK[tone])
        t.rect(31, trunk_top + 6, 1, 8, BARK[0])
        t.rect(34, trunk_top + 14, 1, 5, BARK[1])
        top = base - 104
        if variant == 0:
            puffs = [(32, top + 22, 15),
                     (19, top + 36, 13), (32, top + 38, 14), (45, top + 36, 13),
                     (13, top + 54, 12), (25, top + 57, 13), (39, top + 57, 13), (51, top + 54, 12),
                     (21, top + 70, 11), (32, top + 72, 12), (43, top + 70, 11)]
        else:
            puffs = [(30, top + 24, 14), (40, top + 28, 11),
                     (18, top + 40, 12), (31, top + 41, 14), (46, top + 39, 13),
                     (12, top + 57, 11), (24, top + 59, 13), (38, top + 58, 13), (52, top + 56, 11),
                     (22, top + 72, 11), (34, top + 73, 12), (45, top + 71, 10)]
        leaf_mass(t, puffs)
        c.paste(t, variant * w, 0)
    return c


def shadow(size=32):
    """A soft ground shadow (an ellipse, drawn translucent by its material)."""
    c = Canvas(size, size, (0, 0, 0), 0)
    ys, xs = np.mgrid[0:size, 0:size]
    d = ((xs + 0.5 - size / 2) / (size / 2)) ** 2 + ((ys + 0.5 - size / 2) / (size / 2)) ** 2
    m = d <= 1
    c.a[m, :3] = hexc("1c4038")
    c.a[m, 3] = 255
    return c


# ---------------------------------------------------------------- Endless Emerald v0.14: the buildings' materials
# Tileable materials (32 texels for 16 units, one repeat), drawn on the buildings' 3D parts, and atlas pieces for
# doors and windows. Soft, periodic, lit from the top left.

def plaster_tile(base="f0e6c8", size=32):
    """Smooth trowelled plaster: a calm wash of two lighter and darker tones (periodic), no specks."""
    base = hexc(base)
    c = Canvas(size, size, base)
    ys, xs = np.mgrid[0:size, 0:size] / size * 2 * math.pi
    wash = np.sin(xs + 0.6 * np.sin(2 * ys)) * 0.5 + np.sin(2 * ys - xs + 0.9) * 0.5
    c.a[..., :3] = base * (1 + 0.025 * wash)[..., None]
    return blur(c, 0.6)


def wood_tile(base="c08850", size=32, vertical=True):
    """Painted wood: boards 8 texels wide with a soft grain, a light edge and a dark joint."""
    base = hexc(base)
    c = Canvas(size, size, base)
    ys, xs = np.mgrid[0:size, 0:size]
    a, b = (xs, ys) if vertical else (ys, xs)
    grain = np.sin(a * 0.9 + 1.5 * np.sin(b / size * 2 * math.pi * 2 + a)) * 0.5
    c.a[..., :3] = base * (1 + 0.05 * grain)[..., None]
    for k in range(0, size, 8):
        if vertical:
            c.vline(k, 0, size, shade(base, 0.72))
            c.vline(k + 1, 0, size, shade(base, 1.12))
        else:
            c.hline(0, k, size, shade(base, 0.72))
            c.hline(0, k + 1, size, shade(base, 1.12))
    return blur(c, 0.4)


def stone_tile(base="b8b4a8", size=32):
    """A stone base: blocks 16x8 texels, staggered, lit on top, a soft joint."""
    base = hexc(base)
    c = Canvas(size, size, base)
    for row in range(size // 8):
        y = row * 8
        shift = 8 if row % 2 else 0
        c.hline(0, y, size, shade(base, 0.78))
        c.hline(0, y + 1, size, shade(base, 1.1))
        for x in range(shift, size + shift, 16):
            c.vline(x % size, y, 8, shade(base, 0.8))
            c.vline((x + 1) % size, y + 1, 7, shade(base, 1.06))
    return blur(c, 0.45)


def clay_tile(base="e88848", size=32):
    """Japanese clay roof tiles as Emerald's houses have them, painted like Black 2's: columns of round tiles (8
    texels wide, each a half cylinder lit on its left) in courses of 16 texels, each course's lower lip lit, with a
    shadow under it on the course below."""
    base = hexc(base)
    c = Canvas(size, size, base)
    ys, xs = np.mgrid[0:size, 0:size]
    col = (xs % 8 + 0.5) / 8  # 0..1 across a tile
    cyl = np.cos((col - 0.35) * math.pi)  # lit toward the left
    course = ys % 16
    light = 0.82 + 0.26 * cyl - 0.1 * (course < 3) + 0.12 * ((course >= 13) & (course < 15)) - 0.22 * (course == 15)
    c.a[..., :3] = np.clip(base * light[..., None], 0, 255)
    gap = (xs % 8 == 0)
    c.a[gap, :3] = shade(base, 0.62)
    return blur(c, 0.5)


def ribs_tile(base="a8b46a", size=32):
    """A ribbed metal roof (the lab's): raised ribs 8 texels apart, each lit on its left."""
    base = hexc(base)
    c = Canvas(size, size, base)
    ys, xs = np.mgrid[0:size, 0:size]
    col = xs % 8
    light = np.where(col == 0, 1.22, np.where(col == 1, 1.08, np.where(col == 7, 0.78, 0.97)))
    c.a[..., :3] = np.clip(base * light[..., None], 0, 255)
    return blur(c, 0.4)


def door_piece(w=44, h=84, base="b07840", glass=True):
    """A front door: a frame, two raised panels, a frosted window in the upper part, a brass handle."""
    base = hexc(base)
    c = Canvas(w, h, shade(base, 0.6))
    c.rect(2, 2, w - 4, h - 2, base)
    c.vgradient(2, 2, w - 4, h - 2, shade(base, 1.08), shade(base, 0.9))
    if glass:
        c.rect(8, 8, w - 16, 24, shade(base, 0.62))
        c.vgradient(9, 9, w - 18, 22, hexc("e8f4f8"), hexc("98c4d8"))
        c.rect(w // 2 - 1, 9, 2, 22, shade(base, 0.8))
    for y0, hh in ((38, 18), (60, 18)):
        c.rect(8, y0, w - 16, hh, shade(base, 0.86))
        c.hline(8, y0, w - 16, shade(base, 1.15))
        c.vline(8, y0, hh, shade(base, 1.1))
        c.hline(8, y0 + hh - 1, w - 16, shade(base, 0.7))
    c.rect(w - 10, 48, 3, 7, hexc("f8d870"))
    c.px(w - 10, 48, hexc("fff4c0"))
    return blur(c, 0.35, wrap=False)


def window_piece(w=64, h=36, frame="f4f0e8", glass="68b8e0", panes=2):
    """A window: a light frame, panes of sky-blue glass with a soft diagonal reflection and a curtain edge."""
    frame, glass = hexc(frame), hexc(glass)
    c = Canvas(w, h, frame)
    pane_w = (w - 4 - 2 * (panes - 1)) // panes
    for i in range(panes):
        x = 2 + i * (pane_w + 2)
        c.vgradient(x, 2, pane_w, h - 4, shade(glass, 1.25), shade(glass, 0.85))
        for k in range(pane_w):
            for d in range(3):
                y = 2 + (k * 0.8 + 4 + d) % (h - 4)
                c.px(x + k, int(y), shade(glass, 1.45))
        c.rect(x, 2, 4, h - 4, hexc("f8f0e0"))
        c.vline(x + 4, 2, h - 4, hexc("d8ccb4"))
    c.frame(0, 0, w, h, shade(frame, 0.7))
    return blur(c, 0.35, wrap=False)


def glass_door_piece(w=48, h=72, frame="8890a0"):
    """Automatic sliding glass doors (the lab's, the Pokémon Center's, the Mart's): two leaves in a metal frame,
    sky reflections across the glass."""
    frame = hexc(frame)
    c = Canvas(w, h, frame)
    c.frame(0, 0, w, h, shade(frame, 0.6))
    leaf = (w - 6) // 2
    for i in range(2):
        x = 2 + i * (leaf + 2)
        c.vgradient(x, 2, leaf, h - 3, hexc("c8ecfc"), hexc("4c94d0"))
        for k in range(leaf):
            for d in range(4):
                y = 6 + (k * 1.4 + d) % (h - 10)
                c.px(x + k, int(y), hexc("e8f8ff"))
        c.vline(x + leaf - 1, 2, h - 3, shade(frame, 0.8))
    c.rect(w // 2 - 1, 2, 2, h - 3, shade(frame, 0.7))
    return blur(c, 0.35, wrap=False)


def name_plate(word, color, w=64, h=16):
    """The building's name on a white plate with a colored edge."""
    color = hexc(color)
    c = Canvas(w, h, color)
    c.rect(1, 1, w - 2, h - 2, hexc("fcfcfc"))
    width = len(word) * 8 - 2
    text(c, (w - width) // 2, 3, word, color, 2)
    return c


def sign_board(w=32, h=24):
    """Emerald's town sign, as a DS board: a blue-grey metal frame with a lit top edge, a pale panel inside with a
    blue title bar and lines of text, a soft shine across it."""
    frame = hexc("5a6688")
    c = Canvas(w, h, frame)
    c.hline(0, 0, w, shade(frame, 1.3))
    c.hline(0, 1, w, shade(frame, 1.12))
    c.hline(0, h - 1, w, shade(frame, 0.65))
    c.vline(0, 0, h, shade(frame, 1.15))
    c.vline(w - 1, 0, h, shade(frame, 0.75))
    c.rect(3, 3, w - 6, h - 6, hexc("98a4c4"))
    c.vgradient(4, 4, w - 8, h - 8, hexc("f4f8ff"), hexc("d8e0f0"))
    c.rect(6, 6, w - 12, 3, hexc("4c78c8"))
    c.hline(6, 6, w - 12, hexc("7ca0e0"))
    for i, y in enumerate((12, 15, 18)):
        c.rect(7, y, w - 14 - (i % 2) * 5, 1, hexc("8c98b4"))
    for k in range(6):
        c.px(w - 9 + k // 2, 4 + k, hexc("ffffff"))
    return blur(c, 0.3, wrap=False)


def lab_roof_tile(base="b4b870", size=32):
    """The lab's roof as Emerald draws it: flat rectangular tiles in an olive grid (16x8 texels, staggered rows),
    each lit on its top edge, with dark joints."""
    base = hexc(base)
    c = Canvas(size, size, base)
    for row in range(size // 8):
        y = row * 8
        shift = 8 if row % 2 else 0
        c.hline(0, y, size, shade(base, 0.62))
        c.hline(0, y + 1, size, shade(base, 1.14))
        c.hline(0, y + 7, size, shade(base, 0.86))
        for x in range(shift, size + shift, 16):
            c.vline(x % size, y, 8, shade(base, 0.62))
            c.vline((x + 1) % size, y + 1, 6, shade(base, 1.08))
    return blur(c, 0.35)


def stack_top(size=32):
    """The chimney's top seen from above: a thick light concrete ring in four segments around a dark opening."""
    c = Canvas(size, size, hexc("c8ccd8"))
    ys, xs = np.mgrid[0:size, 0:size] + 0.5
    dx, dy = xs - size / 2, ys - size / 2
    r = np.hypot(dx, dy) / (size / 2)
    ring = (r <= 1) & (r > 0.52)
    lit = np.clip(0.9 - 0.25 * (dx + dy) / size * 2, 0.6, 1.15)
    c.a[..., :3] = hexc("c8ccd8")[None, None] * lit[..., None]
    seams = ring & ((np.abs(dx) < 0.8) | (np.abs(dy) < 0.8))
    c.a[seams, :3] = hexc("7a7e90")
    hole = r <= 0.52
    c.a[hole, :3] = hexc("3a3e52")
    inner = (r <= 0.52) & (dy < -2)
    c.a[inner, :3] = hexc("5a5e72")
    return c


def concrete(w=64, h=16):
    """A light grey concrete side, lit at the top."""
    base = hexc("b8bcc8")
    c = Canvas(w, h, base)
    c.vgradient(0, 0, w, h, shade(base, 1.12), shade(base, 0.82))
    return c


EMERALD_LEAF = [hexc("1e4a1c"), hexc("2e6626"), hexc("3f8a34"), hexc("5aa640"), hexc("83c562"), hexc("aee283"),
                hexc("d2f4a0")]


def round_tree(variant=0, w=64, h=128):
    """Emerald's round tree at DS quality: a full bushy crown almost two tiles wide sitting low on a short stump,
    made of lumps (spheres) lit from the top left, covered in small diamond leaves (each lit on its upper edge, as
    Emerald draws them), darkest at the bottom where the crown meets its shadow."""
    t = Canvas(w, h, (0, 0, 0), 0)
    base = h - 2
    # The stump, barely showing under the crown
    for y in range(base - 12, base):
        spread = 0 if y < base - 4 else (y - (base - 4)) * 1.3
        for x in range(int(27 - spread), int(math.ceil(37 + spread))):
            f = (x - 27 + spread) / (10 + 2 * spread)
            t.px(x, y, BARK[2 if f < 0.35 else 1 if f < 0.7 else 0])
    cy = base - 40
    if variant == 0:
        lumps = [(32, cy - 18, 15), (19, cy - 9, 14), (45, cy - 9, 14), (32, cy - 2, 18), (11, cy + 8, 12),
                 (53, cy + 8, 12), (22, cy + 15, 15), (42, cy + 15, 15), (32, cy + 22, 13)]
    else:
        lumps = [(28, cy - 19, 14), (41, cy - 15, 13), (17, cy - 6, 13), (33, cy - 2, 18), (49, cy - 3, 13),
                 (10, cy + 10, 11), (54, cy + 9, 11), (23, cy + 16, 15), (42, cy + 17, 14), (32, cy + 23, 12)]
    h_, w_ = t.h, t.w
    ys, xs = np.mgrid[0:h_, 0:w_] + 0.5
    best = np.full((h_, w_), -1e9)
    nx = np.zeros((h_, w_)); ny = np.zeros((h_, w_)); nz = np.zeros((h_, w_)); owner = np.full((h_, w_), -1)
    for i, (lx, ly, r) in enumerate(lumps):
        dx, dy = (xs - lx) / r, (ys - ly) / r
        d2 = dx * dx + dy * dy
        z = np.sqrt(np.clip(1 - d2, 0, 1)) * r * 0.5 + ly * 0.5
        take = (d2 < 1) & (z > best)
        best[take] = z[take]
        nx[take], ny[take], nz[take] = dx[take], dy[take], np.sqrt(np.clip(1 - d2[take], 0, 1))
        owner[take] = i
    cover = owner >= 0
    # The crown as a whole is a sphere too: its large-scale light
    gx, gy = (xs - 32) / 32, (ys - cy) / 32
    L = np.array([-0.45, -0.8, 0.45]); L /= np.linalg.norm(L)
    lam = np.clip(0.55 * (nx * L[0] + ny * L[1] + nz * L[2]) + 0.45 * np.clip(-(gx * 0.4 + gy * 0.9) * 0.9 + 0.35, 0, 1),
                  0, 1)
    # Diamond leaves: 6x6 cells, every other row shifted; lit on their upper half, a dark notch below
    row = np.floor(ys / 5)
    cx_ = (xs + 3 * (row % 2)) % 6 - 3
    cy_ = ys % 5 - 2.5
    diamond = np.abs(cx_) / 3 + np.abs(cy_) / 2.5
    leaf = np.where(diamond > 0.8, -1.4, np.where((cy_ < -0.2) & (diamond < 0.6), 1.3, 0.1))
    level = 0.4 + lam * 4.8 + leaf
    # Shadow where a lump dips under a higher one
    ly_arr = np.array([l[1] for l in lumps])
    for k in (2, 3):
        above = np.full((h_, w_), -1)
        above[k:, :] = owner[:-k, :]
        shadowed = (above >= 0) & (owner >= 0) & (above != owner) & (ly_arr[np.clip(above, 0, None)] < ly_arr[np.clip(owner, 0, None)])
        level -= np.where(shadowed, 0.8, 0)
    level = np.clip(np.round(level), 0, 6).astype(int)
    for index, tone in enumerate(EMERALD_LEAF):
        m = cover & (level == index)
        t.a[m, :3] = tone
        t.a[m, 3] = 255
    # A soft dark edge on the silhouette's lower half
    sil = cover
    edge = sil & ~np.roll(sil, -1, axis=0) | sil & ~np.roll(sil, -1, axis=1) | sil & ~np.roll(sil, 1, axis=1)
    edge &= ys > cy - 6
    t.a[edge, :3] = EMERALD_LEAF[0]
    return t


def round_trees(w=64, h=128):
    c = Canvas(w * 2, h, (0, 0, 0), 0)
    for v in range(2):
        c.paste(round_tree(v, w, h), v * w, 0)
    return c


def shade_tile(size=8):
    return Canvas(size, size, hexc("1c4038"))


def round_tree_v2(variant=0, w=64, h=128):
    """Emerald's round tree, painted as clusters of leaves: the crown's outline is a union of lumps; it is filled
    with small leaf clusters (each a little sphere, about 5 texels across) laid on a staggered grid and drawn from the
    top down so that each overlaps the one above, every cluster lit from the top left by its own shape and by the
    crown's (a large sphere), as Emerald's trees are drawn with their bright leaf tips."""
    t = round_tree(variant, w, h)  # the stump and the crown's outline
    cover = t.a[..., 3] > 0
    ys, xs = np.mgrid[0:h, 0:w] + 0.5
    base = h - 2
    cy = base - 40
    crown = cover & (ys < base - 7)
    # The lumps' own light (round_tree's tones), to keep the crown's large shapes under the leaf clusters
    lump = np.zeros((h, w))
    for index, tone in enumerate(EMERALD_LEAF):
        lump[np.all(np.abs(t.a[..., :3] - tone) < 1, axis=-1)] = index
    out = Canvas(w, h, (0, 0, 0), 0)
    out.a[~crown] = t.a[~crown]
    level_map = np.full((h, w), -1.0)
    L = np.array([-0.5, -0.75, 0.45]); L /= np.linalg.norm(L)
    r = 6.0
    shift = 2.5 * variant
    for j, py in enumerate(np.arange(cy - 36, base - 4, 5.0)):
        for px in np.arange(-3 + (4 if j % 2 else 0) + shift, w + 3, 8.0):
            ix, iy = int(px), int(py)
            if not (0 <= ix < w and 0 <= iy < h) or not crown[iy, ix]:
                continue
            dx, dy = (xs - px) / r, (ys - py) / (r * 0.9)
            d2 = dx * dx + dy * dy
            m = (d2 < 1) & crown
            nz = np.sqrt(np.clip(1 - d2, 0, 1))
            local = dx * L[0] + dy * L[1] + nz * L[2]
            gx, gy = (px - 32) / 30, (py - cy) / 34
            big = np.clip(-(gx * 0.5 + gy * 0.85) * 0.8 + 0.5 - 0.25 * (gx * gx + gy * gy), 0, 1)
            lev = 0.3 + big * 3.4 + local * 2.8 - 1.4 * (d2 > 0.62) - 0.6 * (dy > 0.55)
            level_map[m] = lev[m] + 0.45 * (lump[m] - 3)
    level = np.clip(np.round(level_map), 0, 6).astype(int)
    for index, tone in enumerate(EMERALD_LEAF):
        m = crown & (level == index) & (level_map > -1)
        out.a[m, :3] = tone
        out.a[m, 3] = 255
    gaps = crown & (level_map <= -1)
    out.a[gaps, :3] = EMERALD_LEAF[1]
    out.a[gaps, 3] = 255
    edge = crown & ~np.roll(crown, -1, axis=0) | crown & ~np.roll(crown, -1, axis=1) | crown & ~np.roll(crown, 1, axis=1)
    edge &= ys > cy - 4
    out.a[edge, :3] = EMERALD_LEAF[0]
    return out


def round_trees(w=64, h=128):
    c = Canvas(w * 2, h, (0, 0, 0), 0)
    for v in range(2):
        c.paste(round_tree_v2(v, w, h), v * w, 0)
    return c


# ---------------------------------------------------------------- v0.14: trees built as Black 2 builds its forests
# A tree is two crossed upright planes (its side view) through two horizontal layers seen from above (a wide ring of
# foliage halfway up and a small bright crown at the top) over a shadow on the ground: from the field's camera the
# layers stack into a round volume. These are the textures, painted after Emerald's round tree (its leaf clusters
# and colors).

def leaf_fill(c, mask, cx, cy, rx, ry, bias=0.0, r=6.0, step=(8.0, 5.0), shift=0.0, edge_dark=True):
    """Fills mask with Emerald's leaf clusters (small spheres on a staggered grid, each overlapping the one above it),
    lit from the top left by their own shape and by the large ellipsoid (cx, cy, rx, ry); bias raises or lowers the
    whole light."""
    h, w = c.h, c.w
    ys, xs = np.mgrid[0:h, 0:w] + 0.5
    level_map = np.full((h, w), -9.0)
    L = np.array([-0.5, -0.75, 0.45]); L /= np.linalg.norm(L)
    sx, sy = step
    top = ys[mask].min() - r if mask.any() else 0
    for j, py in enumerate(np.arange(top, h + r, sy)):
        for px in np.arange(-r + (sx / 2 if j % 2 else 0) + shift, w + r, sx):
            ix, iy = int(px), int(py)
            if not (0 <= ix < w and 0 <= iy < h) or not mask[iy, ix]:
                continue
            dx, dy = (xs - px) / r, (ys - py) / (r * 0.9)
            # A pointed leaf (a diamond, a little rounded), as Emerald's leaves are drawn
            d1 = np.abs(dx) * 0.95 + np.abs(dy) * 0.85 + 0.25 * (dx * dx + dy * dy)
            d2 = d1 * d1
            m = (d1 < 1) & mask
            nz = np.sqrt(np.clip(1 - d2, 0, 1))
            local = dx * L[0] + dy * L[1] + nz * L[2]
            gx, gy = (px - cx) / rx, (py - cy) / ry
            big = np.clip(-(gx * 0.5 + gy * 0.85) * 0.8 + 0.5 - 0.25 * (gx * gx + gy * gy), 0, 1)
            lev = 0.3 + bias + big * 3.4 + local * 2.8 - 1.4 * (d2 > 0.62) - 0.6 * (dy > 0.55)
            level_map[m] = lev[m]
    level = np.clip(np.round(level_map), 0, 6).astype(int)
    filled = mask & (level_map > -9)
    for index, tone in enumerate(EMERALD_LEAF):
        sel = filled & (level == index)
        c.a[sel, :3] = tone
        c.a[sel, 3] = 255
    gaps = mask & ~filled
    c.a[gaps, :3] = EMERALD_LEAF[1]
    c.a[gaps, 3] = 255
    if edge_dark:
        edge = mask & (~np.roll(mask, -1, axis=0) | ~np.roll(mask, -1, axis=1) | ~np.roll(mask, 1, axis=1))
        edge &= ys > cy - ry * 0.2
        c.a[edge, :3] = EMERALD_LEAF[0]


def lumpy(w, h, cx, cy, rx, ry, lumps=11, wobble=0.1, phase=0.0):
    """An ellipse with a lumpy outline (round leaf masses along its edge)."""
    ys, xs = np.mgrid[0:h, 0:w] + 0.5
    a = np.arctan2((ys - cy) / ry, (xs - cx) / rx)
    d = np.hypot((xs - cx) / rx, (ys - cy) / ry)
    return d <= 1 - wobble + wobble * np.abs(np.cos(a * lumps / 2 + phase))


def tree_side(w=64, h=128, variant=0):
    """The side view: a short trunk flaring into roots, under a tall round crown (the upper two thirds)."""
    c = Canvas(w, h, (0, 0, 0), 0)
    base = h - 1
    for y in range(base - 30, base):
        spread = 0 if y < base - 9 else (y - (base - 9)) * 1.1
        x0, x1 = 24 - spread, 40 + spread
        for x in range(int(x0), int(math.ceil(x1))):
            f = (x - x0) / max(1, x1 - x0)
            c.px(x, y, BARK[3 if f < 0.18 else 2 if f < 0.5 else 1 if f < 0.82 else 0])
    for x, y0, n in ((29, base - 24, 8), (35, base - 17, 7), (31, base - 9, 5)):
        c.rect(x, y0, 1, n, BARK[0])
    cy, ry = 50, 44
    mask = lumpy(w, h, 32, cy, 31, ry, 9, 0.08, 0.7 * variant)
    leaf_fill(c, mask, 32, cy, 31, ry, bias=-0.3, shift=2.5 * variant)
    # The underside of the crown in shade, over the trunk
    ys, xs = np.mgrid[0:h, 0:w] + 0.5
    under = mask & (ys > cy + ry * 0.62)
    c.a[under, :3] = c.a[under, :3] * 0.8
    return c


def tree_ring(size=64, variant=0):
    """The wide layer seen from above: a ring of foliage (the crown's widest part), open in the middle where the
    upright planes cross, darker toward its south edge (the camera's side, in the crown's own shade)."""
    c = Canvas(size, size, (0, 0, 0), 0)
    ys, xs = np.mgrid[0:size, 0:size] + 0.5
    outer = lumpy(size, size, 32, 32, 30, 30, 12, 0.07, 0.5 * variant)
    inner = np.hypot(xs - 32, ys - 32) < 6
    leaf_fill(c, outer & ~inner, 32, 30, 30, 30, bias=-0.6, shift=3 * variant)
    return c


def tree_top(size=64, variant=0):
    """The crown's top seen from above: a bright rounded mass of leaves in the middle (half the ring's width)."""
    c = Canvas(size, size, (0, 0, 0), 0)
    mask = lumpy(size, size, 31, 31, 19, 18, 8, 0.09, 0.3 + variant)
    leaf_fill(c, mask, 31, 31, 19, 18, bias=0.7, r=5.5, step=(7.0, 4.5), shift=variant * 2)
    return c


def tree_shadow(size=64):
    """The shade on the ground under a tree: a round, lumpy blot (drawn translucent by its material)."""
    c = Canvas(size, size, (0, 0, 0), 0)
    mask = lumpy(size, size, 32, 32, 31, 31, 10, 0.08)
    c.a[mask, :3] = hexc("1c4038")
    c.a[mask, 3] = 255
    return c


def pair(fn, w, h):
    c = Canvas(w * 2, h, (0, 0, 0), 0)
    for v in range(2):
        c.paste(fn(v), v * w, 0)
    return c


# ---------------------------------------------------------------- Endless Emerald v0.15: the Pokémon Center and Mart

def stripe_roof_tile(light="f8b070", dark="e87048", size=32):
    """Emerald's Pokémon Center roof (v0.18): bold vertical stripes, light and dark, eight texels each, with a soft
    edge so that they don't shimmer."""
    c = Canvas(size, size, hexc(light))
    ys, xs = np.mgrid[0:size, 0:size]
    col = xs % 16
    color = np.where((col < 8)[..., None], hexc(light), hexc(dark))
    color = np.where((col == 0)[..., None], shade(hexc(light), 1.12), color)
    color = np.where((col == 15)[..., None], shade(hexc(dark), 0.85), color)
    c.a[..., :3] = color
    return c


def seam_roof_tile(base="f07c5c", size=32):
    """A standing-seam metal roof (Emerald's Pokémon Center and Mart), calm enough not to shimmer as the camera
    moves: a seam every 16 texels, a soft shadow on one side and a faint light on the other, the panels between
    them plain with a gentle sheen."""
    base = hexc(base)
    c = Canvas(size, size, base)
    ys, xs = np.mgrid[0:size, 0:size]
    col = xs % 16
    light = np.where(col == 0, 1.1, np.where(col == 1, 1.04, np.where(col == 15, 0.9, np.where(col == 14, 0.96,
                                                                                                     1.0))))
    sheen = 1 + 0.02 * np.sin(ys / size * 2 * math.pi)
    c.a[..., :3] = np.clip(base * (light * sheen)[..., None], 0, 255)
    return blur(c, 0.5)
