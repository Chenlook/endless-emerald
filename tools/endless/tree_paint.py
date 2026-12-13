#!/usr/bin/env python3
"""Endless Emerald: Hoenn's trees, rendered in 3D here and drawn in game on a panel that faces the camera.

    python3 tools/endless/tree_paint.py OUT.png     (a preview: the variants and a small forest)

The overworld camera never turns, so a tree seen from it is always the same picture: rendering that picture from a
real 3D model (a crown of round leaf clumps on a trunk with roots) gives a cleaner, richer tree than crossed planes,
at one quad a tree. The render is done in the panel's own frame (u to the right, w up the panel, d toward the
camera), with Emerald's tree as the model: a round crown of small pointed leaves, lit from the top left, yellow-green
tips, a deep olive underside, a short dark trunk; here at the DS's resolution (one texel for one screen pixel) with
clumps, soft shading bands, a selective outline and a brown trunk with roots.

Texture: VARIANTS trees side by side, each SIZE x SIZE texels for PANEL units of the panel; the trunk's foot is at
the middle of the bottom row BASE_ROW (the panel's ground line).
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit3d import Canvas, hexc  # noqa: E402

SIZE = 64          # texels of one tree, square
PANEL = 53.3       # panel units for SIZE texels: 1.2 texels a unit, a little under one a screen pixel (1.3 to 1.45 pixels a
#                    unit on screen). At 46 (1.39 a unit) the far rows were sampled under one texel a pixel, and leaf
#                    marks blinked out and back as the camera moved; magnified, they only widen by a pixel
BASE_ROW = 57      # the texel row of the trunk's foot
VARIANTS = 4
SCALE = SIZE / PANEL  # texels per unit
MODEL = 0.85       # the model (CLUMPS, trunk) is drawn at this scale: its crown is then ~36 units wide, a little more than
                   # a 2x2 tree's tiles, so that a forest's crowns touch

# Shading bands of the leaves, dark to light (Emerald's olive shadows and yellow-green tips, more steps)
LEAF = [hexc(c) for c in ("1f4426", "2a5a2c", "336f30", "3f8636", "52a03c", "6ab846", "88cc56", "a8de6a", "c8ee88")]
OUTLINE_DARK, OUTLINE_LIGHT = hexc("163420"), hexc("2c6a2c")
BARK = [hexc(c) for c in ("3a2a22", "533a2a", "6e4e34", "8c6642", "a88050")]
LIGHT = np.array([-0.55, 0.72, 0.42])
LIGHT /= np.linalg.norm(LIGHT)

# The crown's clumps (u, w, d, radius) in units, for each variant: a wide, low dome of overlapping round masses,
# the outer ones lower, as a broadleaf tree seen from above and in front
CLUMPS = [
    [(0, 27, 0, 12.5), (-9, 22, 2, 9.0), (9, 22.5, 2, 9.0), (-6, 32, -1, 9.0), (6.5, 31.5, -1, 9.5),
     (0, 36, 2, 7.5), (-12, 27, -3, 7.0), (12, 27.5, -3, 7.0), (0, 18.5, 5, 8.5), (-4, 25, 7, 7.0), (5, 26, 7, 6.5)],
    [(0, 27, 0, 12.5), (-8.5, 23, 2, 9.5), (9.5, 22, 2, 8.5), (-5.5, 32.5, -1, 9.5), (7, 31, -1, 9.0),
     (-1, 36.5, 1, 7.0), (-12.5, 28, -3, 6.5), (12, 26.5, -3, 7.5), (1, 18, 5, 8.5), (5, 25, 7, 7.0), (-5, 26.5, 7, 6.5)],
    [(0, 26.5, 0, 12.5), (-9.5, 22, 2, 8.5), (8.5, 23, 2, 9.5), (-7, 31, -1, 9.5), (5.5, 32.5, -1, 9.0),
     (1, 36, 2, 7.5), (-12, 26.5, -3, 7.5), (12.5, 28, -3, 6.5), (-1, 18.5, 5, 8.5), (-5, 25.5, 7, 6.5), (4, 26, 7, 7.0)],
    [(0, 27.5, 0, 12.5), (-9, 22.5, 2, 9.0), (9, 22, 2, 9.0), (-6, 32, -1, 9.0), (6, 32, -1, 9.5),
     (0, 36.5, 1, 7.5), (-12, 27.5, -3, 7.0), (12, 27, -3, 7.0), (0, 18, 5, 8.5), (-4.5, 26, 7, 6.5), (4.5, 25, 7, 7.0)],
]
DROP = 3.5
HUE = [0.0, 0.03, -0.03, 0.015]  # a slight shift of each variant's greens (warmer > 0)


def hash3(ix, iy, iz, seed):
    """A repeatable pseudo-random value in [0, 1) for integer cells."""
    with np.errstate(over="ignore"):
        h = (ix.astype(np.uint64) * np.uint64(73856093)) ^ (iy.astype(np.uint64) * np.uint64(19349663)) \
            ^ (iz.astype(np.uint64) * np.uint64(83492791)) ^ np.uint64(seed * 2654435761 & 0xFFFFFFFF)
        h = (h ^ (h >> np.uint64(13))) * np.uint64(1274126177)
        h = h ^ (h >> np.uint64(16))
    return (h & np.uint64(0xFFFFFF)).astype(float) / float(0x1000000)


def leaves(points, normals, seed, cell=3.6):
    """Emerald's small pointed leaves on the clumps: the nearest leaf center of a jittered 3D grid (Worley); returns
    each point's leaf shading (how much its leaf faces the light) and how close it is to a leaf's edge."""
    p = points / cell
    base = np.floor(p).astype(np.int64)
    best = np.full(len(p), 9.0)
    second = np.full(len(p), 9.0)
    best_off = np.zeros_like(p)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = base + np.array([dx, dy, dz])
                jitter = np.stack([hash3(c[:, 0], c[:, 1], c[:, 2], seed + k) for k in range(3)], 1)
                off = p - (c + 0.15 + 0.7 * jitter)
                # Leaves are pointed and hang down: stretched vertically, narrower at the bottom
                d = np.sqrt(off[:, 0] ** 2 * 1.15 + (off[:, 1] * 0.85) ** 2 + off[:, 2] ** 2 * 1.15) \
                    + 0.18 * np.abs(off[:, 0]) * (off[:, 1] < 0)
                closer = d < best
                second = np.where(closer, best, np.minimum(second, d))
                best_off = np.where(closer[:, None], off, best_off)
                best = np.where(closer, d, best)
    # The leaf bulges toward the light on its upper left, darkens at its lower edge where the next leaf overlaps
    tilt = best_off / (np.linalg.norm(best_off, axis=1, keepdims=True) + 1e-6)
    bump = normals + 0.32 * tilt * np.clip(best[:, None] * 1.4, 0, 1)
    bump /= np.linalg.norm(bump, axis=1, keepdims=True)
    edge = np.clip(1 - (second - best) / 0.16, 0, 1)
    return bump, edge, best_off


PITCH = 9688 / 65536 * 2 * math.pi  # the field camera's angle below the horizon (CAMERA_SETUP_DEFAULT)
# Emerald's tree, in world units: a crown shaped as a rounded ogive (narrow at its foot, widest a third of the way
# up, a blunt point on top), covered with tiers of pointed leaves that hang down over the tier below, on a short trunk
CROWN_R, CROWN_Y0, CROWN_H = 13.8, 13.0, 27.0
TIERS = 7.5          # leaf tiers from the top to the foot of the crown
LEAF_W = 4.6         # a leaf's width along its tier, in units (each tier has as many as fit around it)
LIFT = 4.0           # the panel stands this far toward the camera from the trunk's foot (the crown's front stays
                     # above the ground)
EMERALD_LEAF = [hexc(c) for c in ("2a4c08", "386412", "468018", "589a26", "6eb236", "88ca48", "a2de5a", "bcee72",
                                  "d8fc9c")]
TRUNK = [hexc(c) for c in ("40393a", "5a5052", "6a5a5a", "86787a")]


def profile(t):
    """The crown's radius at height t (0 at its foot, 1 at its top)."""
    t = np.clip(t, 0, 1)
    low = np.sqrt(np.clip(1 - ((0.4 - t) / 0.44) ** 2, 0, 1))
    high = np.clip(1 - np.clip((t - 0.4) / 0.6, 0, 1) ** 1.7, 0, 1) ** (1 / 1.7)
    return CROWN_R * np.where(t < 0.4, 0.3 + 0.7 * low, high)


LEAF_PX = (7.0, 5.0)  # Emerald's leaves: diamonds 6 texels wide, rows 4 texels apart, staggered, pointing down


def leaf_cells(variant, apex_row):
    """Each texel's leaf (v0.21): the staggered lattice of Emerald's diamond leaves, its rows arched over the crown
    (they fall away toward the sides early, as Emerald's do), each leaf turned to point away from a point a little
    above the crown's middle: up and out on top, out on the sides, down at the foot. Returns the leaf's center (col,
    row), the texel's place in it (du across, dv toward its tip, in -1..1) and its distance to the leaf's edge."""
    rows, cols = np.mgrid[0:SIZE, 0:SIZE] + 0.5
    lw, lh = LEAF_PX
    cx = SIZE / 2
    bend = 0.022
    best = np.full((SIZE, SIZE), 9.0)
    center_c = np.zeros((SIZE, SIZE))
    center_r = np.zeros((SIZE, SIZE))
    du_best = np.zeros((SIZE, SIZE))
    dv_best = np.zeros((SIZE, SIZE))
    r_lat = rows - bend * (cols - cx) ** 2
    j0 = np.floor(r_lat / lh)
    for dj in (-1, 0, 1, 2):
        j = j0 + dj
        offset = (j % 2) * lw / 2 + variant * 1.5
        i = np.round((cols - offset) / lw)
        for di in (-1, 0, 1):
            cc = (i + di) * lw + offset
            rr = j * lh + bend * (cc - cx) ** 2
            # The leaf's axis: from the fan's center through the leaf's center (straight down below it)
            ax, ay = cc - cx, rr - apex_row
            norm = np.hypot(ax, ay) + 1e-6
            weight = np.clip(norm / 6, 0, 1)
            weight = 0.6 * weight  # partly turned: Emerald's leaves lean out, they don't lie flat sideways
            ax, ay = ax / norm * weight, ay / norm * weight + (1 - weight)
            norm = np.hypot(ax, ay)
            ax, ay = ax / norm, ay / norm
            ox, oy = cols - cc, rows - rr
            along = (ox * ax + oy * ay) / lh
            across = (ox * ay - oy * ax) / (lw / 2)
            metric = np.abs(across) + np.where(along > 0, along * 0.85, -along * 1.2)
            closer = metric < best
            best = np.where(closer, metric, best)
            center_c = np.where(closer, cc, center_c)
            center_r = np.where(closer, rr, center_r)
            du_best = np.where(closer, across, du_best)
            dv_best = np.where(closer, along, dv_best)
    return center_c, center_r, du_best, dv_best, best


def render_tree(variant):
    """One of Emerald's trees, SIZE x SIZE RGBA: the crown's shape ray cast in 3D in the panel's frame (u right,
    w up the panel, d toward the camera, the trunk's foot at (0, 0, 0)), then covered with Emerald's diamond leaves,
    each shaded flat by the crown's light at its center (clean bands, no noise) with a lit upper left facet and a dark
    lower edge where it lies over the leaf below."""
    c = Canvas(SIZE, SIZE, (0, 0, 0), 0)
    rows, cols = np.mgrid[0:SIZE, 0:SIZE]
    u = (cols + 0.5 - SIZE / 2) / SCALE
    w = (BASE_ROW + 0.5 - rows - 0.5) / SCALE
    ce, se = math.cos(PITCH), math.sin(PITCH)
    hit = np.zeros((SIZE, SIZE), bool)
    pos = np.zeros((SIZE, SIZE, 3))
    for d in np.arange(30, -30, -0.2):
        y = w * ce + d * se
        z = -w * se + d * ce
        t = (y - CROWN_Y0) / CROWN_H
        inside = (t >= 0) & (t <= 1) & (np.hypot(u, z) <= profile(t)) & ~hit
        pos[inside] = np.stack([u, y, z], -1)[inside]
        hit |= inside
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
    t = np.clip((y - CROWN_Y0) / CROWN_H, 0, 1)
    theta = np.arctan2(z, x)
    eps = 0.01
    slope = (profile(t + eps) - profile(t - eps)) / (2 * eps * CROWN_H)
    normal = np.stack([np.cos(theta), -slope, np.sin(theta)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    light = np.array([-0.3, 0.85, 0.45])
    light /= np.linalg.norm(light)
    # Emerald's crown goes from yellow-green on top to deep olive at its foot, on screen: the height on the picture
    # counts more than the light
    top, bottom = w[hit].max(), w[hit].min()
    sv = np.clip((w - bottom) / (top - bottom), 0, 1)
    base = -0.12 + 0.42 * np.clip(normal @ light, 0, 1) + 0.9 * sv

    # The leaves: each takes the light at its center (a leaf whose center is off the crown is an edge leaf, darker)
    # The leaves fan out from a point a little above the crown's middle (Emerald's leaves point up on top, out on the
    # sides, down at the foot)
    filled = np.nonzero(hit.any(axis=1))[0]
    apex_row = filled[0] + 0.42 * (filled[-1] - filled[0])
    cc, rr, du, dv, metric = leaf_cells(variant, apex_row)
    ci = np.clip(cc.astype(int), 0, SIZE - 1)
    ri = np.clip(rr.astype(int), 0, SIZE - 1)
    center_in = hit[ri, ci]
    leaf_level = np.where(center_in, base[ri, ci], -9)
    # The crown's outline follows its leaves: a texel is foliage if its leaf's center is on the crown
    near = hit.copy()
    for _ in range(2):
        pad = np.pad(near, 1)
        near = near | pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]
    crown = center_in & (metric <= 1.0) & near | hit & ~center_in
    leaf_level = np.where(center_in, leaf_level, base - 0.25)
    # Whole bands: the leaf's own, one lighter on its upper left, two darker along its lower edges (the V where it
    # lies over the leaf below)
    rim = metric
    facet = np.where((du < 0.1) & (dv < 0.1) & (rim < 0.62), 1, 0) - np.where((dv > -0.1) & (rim > 0.74), 2, 0)
    bands = np.round(leaf_level * (len(EMERALD_LEAF) - 1)).astype(int) + facet
    bands = np.clip(bands, 0, len(EMERALD_LEAF) - 1)
    bands = np.where((dv > -0.1) & (rim > 0.8), np.minimum(bands, 1), bands)
    shift = HUE[variant % len(HUE)]
    colors = np.array(EMERALD_LEAF)[bands]
    colors[..., 0] += shift * 255 * (bands / len(EMERALD_LEAF))
    rgb = np.where(crown[..., None], np.clip(colors, 0, 255), 0)

    # The trunk: a short stub under the crown, lit on the left
    trunk = ~crown & (np.abs(u) < 3.0 + 1.0 * (w < 1.5)) & (w > -1.6) & (w < 5)
    tu = (u + 3.0) / 6.0
    t_level = np.where(tu < 0.3, 3, np.where(tu < 0.6, 2, 1)) - (w < 0.8)
    rgb[trunk] = np.array(TRUNK)[np.clip(t_level, 0, 3)][trunk]
    solid = crown | trunk
    pad = np.pad(solid, 1)
    out = solid & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    lit_side = (w > 22) & (u < 3)
    rgb[out & crown] = np.where(lit_side[out & crown][:, None], EMERALD_LEAF[3], EMERALD_LEAF[0])
    rgb[out & trunk] = TRUNK[0]
    c.a[..., :3] = rgb
    c.a[..., 3] = np.where(solid, 255, 0)
    return c


SHADOW_SPAN = 2 * (CROWN_R + 4)  # units the shadow texture covers


def tree_shadow():
    """The tree's shadow on the ground (v0.21): the crown's outline seen from above (a disc of its widest radius,
    scalloped by its leaves), the shape the panel's tree casts, drawn translucent by its material."""
    size = 64
    c = Canvas(size, size, (0, 0, 0), 0)
    ys, xs = np.mgrid[0:size, 0:size] + 0.5
    k = size / SHADOW_SPAN
    dx, dy = (xs - size / 2) / k, (ys - size / 2) / k
    r = np.hypot(dx, dy)
    theta = np.arctan2(dy, dx)
    lobes = round(2 * math.pi * CROWN_R / LEAF_W)
    edge = CROWN_R * (1.06 + 0.06 * np.abs(np.cos(theta * lobes / 2)))
    mask = r <= edge
    c.a[mask, :3] = hexc("1c4038")
    c.a[mask, 3] = 255
    return c


def tree_strip():
    """The VARIANTS trees side by side, as the texture o_trees."""
    c = Canvas(SIZE * VARIANTS, SIZE, (0, 0, 0), 0)
    for v in range(VARIANTS):
        c.a[:, v * SIZE:(v + 1) * SIZE] = render_tree(v).a
    return c


def preview(path):
    from PIL import Image
    strip = tree_strip()
    trees = [Image.fromarray(strip.a[:, v * SIZE:(v + 1) * SIZE].astype(np.uint8), "RGBA") for v in range(VARIANTS)]
    # A small forest at the camera's scale: tiles 16 units wide, two tiles deep = 32 * sin(pitch) on screen
    scene = Image.new("RGBA", (256, 192), (112, 176, 88, 255))
    dx, dz = 32 * SCALE, 32 * math.sin(9688 / 65536 * 2 * math.pi) * SCALE
    for row in range(-1, 8):
        for col in range(-1, 9):
            if row >= 4 and 2 <= col <= 5:
                continue
            x = int(col * dx + (dx / 2 if row == 7 else 0))
            y = int(row * dz)
            tree = trees[(col + row * 3) % VARIANTS]
            scene.alpha_composite(tree, (x + int(dx / 2) - SIZE // 2, max(0, y - BASE_ROW + int(dz))))
    big = Image.new("RGBA", (256 * 2 + 8, 192 * 2), (255, 255, 255, 255))
    big.paste(scene.resize((512, 384), Image.NEAREST), (0, 0))
    out = Image.new("RGBA", (big.width, big.height + SIZE * 3), (255, 255, 255, 255))
    out.paste(big, (0, 0))
    for v, tree in enumerate(trees):
        out.alpha_composite(tree.resize((SIZE * 3, SIZE * 3), Image.NEAREST), (v * SIZE * 3 - 0, big.height))
    out.save(path)


if __name__ == "__main__":
    preview(sys.argv[1])
