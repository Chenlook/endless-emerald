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


def wrap_px(c, x, y, color):
    c.px(x % c.w, y % c.h, color)


def grass(size=32):
    """Emerald's teal grass: a soft base, small lit blades in tufts and a few darker ones, laid out the same way in
    each tile."""
    c = Canvas(size, size, GRASS)
    for x, y, kind in TUFTS:
        if kind == 0:  # a lit tuft of three blades
            for dx, dy in ((0, 0), (1, -1), (2, 0), (1, 0)):
                wrap_px(c, x + dx, y + dy, GRASS_LIGHT)
            wrap_px(c, x + 1, y + 1, shade(GRASS, 0.93))
        elif kind == 1:  # two blades, shaded under
            for dx, dy in ((0, 0), (1, -1)):
                wrap_px(c, x + dx, y + dy, shade(GRASS_LIGHT, 0.96))
            wrap_px(c, x, y + 1, GRASS_DARK)
            wrap_px(c, x + 1, y + 1, GRASS_DARK)
        else:  # a dark speck, as Emerald's grass has
            wrap_px(c, x, y, GRASS_DARK)
    return c


def path(size=32):
    """Emerald's path: a pale mint ground with light yellow-green specks (laid out evenly) and a few soft ones."""
    c = Canvas(size, size, PATH)
    for x, y, kind in TUFTS:
        wrap_px(c, x + 2, y + 3, PATH_SPECK if kind != 2 else shade(PATH, 0.92))
        if kind == 0:
            wrap_px(c, x + 3, y + 3, shade(PATH_SPECK, 0.97))
    return c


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
                elif distance >= -1.2:
                    color = PATH_EDGE if (x + y) % 2 == 0 else shade(GRASS, 0.88)
                elif distance >= -2.2:
                    color = shade(GRASS, 0.93)
                else:
                    color = g.a[ty, tx, :3]
                c.a[oy + y, ox + x, :3] = color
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
    """Emerald's round tree, two tiles wide (the texture's width), standing at the bottom of the texture: a short
    trunk in the canopy's shade and a dense canopy of leaf clumps, back ones first, transparent around."""
    c = Canvas(w, h, (0, 0, 0), 0)
    base = h - 3
    c.rect(26, base - 14, 12, 14, TRUNK)
    c.rect(26, base - 14, 3, 14, shade(TRUNK, 1.25))
    c.rect(35, base - 14, 3, 14, shade(TRUNK, 0.7))
    c.rect(24, base - 2, 16, 2, shade(TRUNK, 0.75))
    c.rect(22, base, 20, 2, shade(TRUNK, 0.55))
    c.rect(31, base - 10, 1, 5, shade(TRUNK, 0.7))
    top = base - 76
    clumps = [(32, top + 15, 14, 1.06), (17, top + 24, 13, 1.0), (47, top + 24, 13, 0.97),
              (32, top + 34, 15, 1.02), (12, top + 42, 11, 0.94), (52, top + 42, 11, 0.9),
              (22, top + 50, 13, 0.9), (42, top + 50, 13, 0.88), (32, top + 55, 12, 0.85)]
    for cx, cy, r, light in clumps:
        leaf_clump(c, cx, cy, r, light)
    c.rect(28, top + 67, 8, 2, shade(TRUNK, 0.5))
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
    """The Poké Ball emblem on the roof of the Pokémon Center and the Mart: a white disc, a band and a center."""
    c = Canvas(size, size, (0, 0, 0), 0)
    color = hexc(color)
    c.ellipse(16, 16, 15, 15, OUTLINE)
    c.ellipse(16, 16, 14, 14, hexc("f4f6fa"))
    c.ellipse(16, 16, 9, 9, shade(color, 0.8))
    c.ellipse(16, 16, 7, 7, hexc("f4f6fa"))
    c.ellipse(16, 16, 4, 4, shade(color, 0.9))
    c.ellipse(13, 10, 4, 2.5, hexc("ffffff"))
    return c
