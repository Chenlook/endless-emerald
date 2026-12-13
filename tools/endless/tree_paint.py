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
PANEL = 46.0       # panel units for SIZE texels (one texel ~ one screen pixel: 1.3 to 1.45 pixels a unit on screen)
BASE_ROW = 61      # the texel row of the trunk's foot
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


def render_tree(variant):
    """One tree, SIZE x SIZE RGBA, in the panel's frame."""
    c = Canvas(SIZE, SIZE, (0, 0, 0), 0)
    rows, cols = np.mgrid[0:SIZE, 0:SIZE]
    u = (cols + 0.5 - SIZE / 2) / SCALE / MODEL
    w = (BASE_ROW + 0.5 - rows - 0.5) / SCALE / MODEL
    depth = np.full((SIZE, SIZE), -1e9)
    clump_id = np.full((SIZE, SIZE), -1)
    normal = np.zeros((SIZE, SIZE, 3))
    # The crown sits low (DROP units below the model's numbers): a row's crowns hide the trunks of the row behind
    clumps = [(cu, cw - DROP, cd, r) for cu, cw, cd, r in CLUMPS[variant % len(CLUMPS)]]
    for i, (cu, cw, cd, r) in enumerate(clumps):
        # Scalloped edge: the clump's outline follows its leaves' tips
        angle = np.arctan2(w - cw, u - cu)
        lobes = max(5, round(2 * math.pi * r / 4.2))
        r_eff = r * (1 + 0.055 * np.abs(np.cos(angle * lobes / 2 + i * 1.7)) - 0.03)
        q = r_eff * r_eff - (u - cu) ** 2 - (w - cw) ** 2
        hit = q > 0
        d = cd + np.sqrt(np.clip(q, 0, None))
        front = hit & (d > depth)
        depth[front] = d[front]
        clump_id[front] = i
        n = np.stack([(u - cu) / r_eff, (w - cw) / r_eff, (d - cd) / r_eff], -1)
        normal[front] = n[front]
    crown = clump_id >= 0

    # The trunk: a cylinder from the ground into the crown, flaring into roots at its foot
    radius = 2.6 + 2.6 * np.clip(1 - w / 4.5, 0, 1) ** 2
    trunk = (np.abs(u) < radius) & (w >= -0.2) & (w < 20 - DROP) & ~crown
    # Leaves: shading from the clump's normal (bumped by the leaves), the crown's envelope and its depth
    pts = np.stack([u, w, depth], -1)[crown]
    bump, edge, off = leaves(pts, normal[crown], variant * 7 + 1)
    lit = np.clip(bump @ LIGHT, 0, 1)
    # Ambient occlusion: lower and inner points darker (the crown's underside, the creases between clumps)
    height = np.clip((w[crown] - 14 + DROP) / 26, 0, 1)
    rim = np.clip(depth[crown] - 4, -6, 14) / 20
    ao = 0.55 + 0.35 * height + 0.2 * rim
    clump_lit = np.clip(normal[crown] @ LIGHT, 0, 1)
    level = (0.13 + 0.55 * clump_lit * ao + 0.4 * lit * ao + 0.3 * height - 0.3 * edge ** 2)
    # The underside of the crown, over the trunk, in the crown's own shade
    level -= 0.35 * np.clip((20 - DROP - w[crown]) / 6, 0, 1)
    # Each leaf: its upper left catches the light, its lower rim is in the next leaf's shade
    leaf_top = (off[:, 1] > 0.12) & (off[:, 0] < 0.15) & (lit > 0.45)
    leaf_low = off[:, 1] < -0.3
    level += 0.11 * leaf_top - 0.09 * leaf_low
    shift = HUE[variant % len(HUE)]
    bands = np.clip(np.round(level * (len(LEAF) - 1)), 0, len(LEAF) - 1).astype(int)
    colors = np.array(LEAF)[bands]
    colors[:, 0] += shift * 255 * (bands / len(LEAF))
    colors[:, 2] -= shift * 160
    rgb = np.zeros((SIZE, SIZE, 3))
    rgb[crown] = np.clip(colors, 0, 255)

    # Trunk shading: lit on the left, bark lines, roots darker
    tu = np.clip((u + radius) / (2 * radius), 0, 1)
    t_level = np.where(tu < 0.3, 4, np.where(tu < 0.55, 3, np.where(tu < 0.8, 2, 1)))
    t_level = t_level - (w < 1.2) - (((cols * 7 + rows // 3 * 3) % 11) == 0)
    t_level = np.where(w > 13 - DROP, np.minimum(t_level, 1), t_level)  # in the crown's shade
    rgb[trunk] = np.array(BARK)[np.clip(t_level, 0, 4)][trunk]
    solid = crown | trunk

    # Outline: dark below and on the right, lighter green on the lit top left (a selective outline, as DS sprites)
    pad = np.pad(solid, 1)
    out = solid & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    lit_side = (u - 0) * -0.6 + (w - 26 + DROP) * 0.8 > 6
    rgb[out & crown] = np.where(lit_side[out & crown][:, None], OUTLINE_LIGHT, OUTLINE_DARK)
    rgb[out & trunk] = BARK[0]
    # Clump boundaries: a crease where a front clump overlaps one behind it (a depth step)
    step = np.zeros_like(solid)
    for dr, dc in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        other_d = np.roll(depth, (dr, dc), (0, 1))
        other_id = np.roll(clump_id, (dr, dc), (0, 1))
        step |= crown & (other_id >= 0) & (other_id != clump_id) & (depth + 1.6 < other_d)
    crease = step & ~out
    rgb[crease] = np.minimum(rgb[crease], np.array(LEAF[1]) + 0) * 0.5 + np.array(LEAF[2]) * 0.5
    c.a[..., :3] = rgb
    c.a[..., 3] = np.where(solid, 255, 0)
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
