#!/usr/bin/env python3
"""Endless Emerald: Hoenn's map in place of Unova's on the town map's graphics (the Pokédex's Zone page, the town map,
the habitat list).

    python3 tools/endless/hoenn_townmap.py POKEEMERALD_DIR [PREVIEW.png]

Black 2's map is res/graphics/townmap_gra: 07.png (8 bpp characters, 256x168 of map, row-major, then a filler tile)
shown by the screen 16.nscr, under 05.png + 17.nscr (the roads and town rings drawn over it), both in the 256 colors
of 00.pal's first palette. The map is drawn again from Emerald's region map (graphics/pokenav/region_map: map.png and
its 64x64 affine screen map.bin), not copied: each kind of ground of Emerald's map (sea, sea routes, land by its four
greens, roads, towns) becomes a mask, smoothed at four times the size and painted with the DS's softer shading (land
in relief lit from the north-west, sandy shores, shallow water by the coasts, the roads as bands with a darker edge),
then brought back to the map's size. Towns and cities keep Emerald's markers, which are icons. The overlay (05.png)
is emptied, its roads and rings were Unova's. Emerald's map square (x, y) is at (8 x + 8 + SHIFT_X, 8 y + 16 +
SHIFT_Y) here, which res/town_map/*.json uses for Hoenn's places.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
GRA = ROOT / "res/graphics/townmap_gra"
W, H = 256, 168
SHIFT_X, SHIFT_Y = 3, 4
SCALE = 4

SEA = (113, 114, 115)
SEA_ROUTE = (116, 117, 118, 119, 120, 121)
LAND = {126: 0, 125: 1, 124: 2, 123: 3, 122: 4}
ROAD = (127, 130, 131, 132, 133, 134, 135)
MARKER = (129, 136, 137, 138, 139, 140)


def render_gba(pokeemerald):
    folder = pokeemerald / "graphics/pokenav/region_map"
    image = Image.open(folder / "map.png")
    sheet = np.array(image)
    tiles = [sheet[(i // 16) * 8:(i // 16) * 8 + 8, (i % 16) * 8:(i % 16) * 8 + 8] for i in range(240)]
    screen = np.frombuffer((folder / "map.bin").read_bytes(), np.uint8).reshape(64, 64)
    out = np.zeros((512, 512), np.uint8)
    for y in range(64):
        for x in range(64):
            if screen[y, x] < 240:
                out[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = tiles[screen[y, x]]
    palette = np.array(image.getpalette()[:768], np.float64).reshape(256, 3)
    crop = np.full((H, W), 113, np.uint8)
    crop[SHIFT_Y:, SHIFT_X:] = out[:H - SHIFT_Y, :W - SHIFT_X]
    return crop, palette


def smooth(mask, radius, level=0.5):
    """A 0/1 mask at SCALE times the size, its stair steps rounded off (blur, then a soft threshold; a higher level
    makes it thinner)."""
    big = Image.fromarray((mask * 255).astype(np.uint8)).resize((W * SCALE, H * SCALE), Image.NEAREST)
    soft = np.array(big.filter(ImageFilter.GaussianBlur(radius)), np.float64) / 255
    return np.clip((soft - level) * 6 + 0.5, 0, 1)


def blur(values, radius):
    image = Image.fromarray(np.clip(values * 255, 0, 255).astype(np.uint8))
    return np.array(image.filter(ImageFilter.GaussianBlur(radius)), np.float64) / 255


def lerp(a, b, t):
    return np.asarray(a, np.float64) + (np.asarray(b, np.float64) - np.asarray(a, np.float64)) * t[..., None]


def paint(gba, palette):
    big = lambda a: np.kron(a, np.ones((SCALE, SCALE)))  # noqa: E731
    land = smooth(np.isin(gba, list(LAND) + list(ROAD) + list(MARKER)).astype(float), 5)
    lanes = smooth(np.isin(gba, SEA_ROUTE).astype(float), 3)
    roads = smooth(np.isin(gba, ROAD).astype(float), 6, 0.7)
    level = np.zeros(gba.shape)
    for index, value in LAND.items():
        level[gba == index] = value / 4
    level[np.isin(gba, ROAD + MARKER)] = 0.3
    height = blur(np.kron(level, np.ones((SCALE, SCALE))), 7)
    ys, xs = np.mgrid[0:H * SCALE, 0:W * SCALE]
    # The sea: deeper away from the coasts, a lighter band of shallows, soft wave dashes
    near = blur(land, 18)
    sea = lerp((84, 160, 228), (150, 214, 246), np.clip(near * 2.2, 0, 1))
    waves = ((np.sin(xs / 9.0 + np.sin(ys / 23.0) * 2.0) > 0.93) & ((ys // 6) % 3 == 0)).astype(float)
    sea = lerp(sea, (206, 236, 252), waves * 0.55 * (1 - land))
    color = sea
    # Sea routes: Emerald's lanes, a deeper blue
    color = lerp(color, (60, 128, 212), lanes * 0.55 * (1 - land))
    # Land in relief: low greens to light uplands, lit from the north-west
    gy, gx = np.gradient(height)
    light = np.clip(1.0 - (gx + gy) * 42, 0.72, 1.22)
    ground = lerp((70, 160, 64), (184, 220, 104), np.clip(height * 1.4, 0, 1))
    ground = lerp(ground, (214, 206, 150), np.clip((height - 0.72) * 3.5, 0, 1))
    ground = np.clip(ground * light[..., None], 0, 255)
    shore = np.clip(land * 2 - 1, 0, 1) - np.clip(blur(land, 2.5) * 2 - 1.15, 0, 1)
    ground = lerp(ground, (236, 226, 168), np.clip(shore * 1.6, 0, 1))
    color = lerp(color, ground, land)
    # Roads: a warm band with a darker edge
    edge = np.clip(blur(roads, 1.5) * 1.8, 0, 1)
    color = lerp(color, (196, 140, 56), edge * 0.85 * land)
    color = lerp(color, (250, 212, 112), roads * land)
    color = lerp(color, (255, 238, 176), np.clip(blur(roads, 2) * 2 - 1.2, 0, 1) * land)
    # Back to the map's size (area average), then Emerald's town markers on top
    small = color.reshape(H, SCALE, W, SCALE, 3).mean(axis=(1, 3))
    markers = np.isin(gba, MARKER)
    small[markers] = palette[gba[markers]]
    return np.clip(small, 0, 255).round().astype(np.uint8)


def main():
    pokeemerald = Path(sys.argv[1])
    gba, palette = render_gba(pokeemerald)
    rgb = paint(gba, palette)
    if len(sys.argv) > 2:
        Image.fromarray(rgb).resize((W * 2, H * 2), Image.NEAREST).save(sys.argv[2])
    # 255 colors at indices 1-255 (0 is transparent), the filler row in the deep sea's color
    quantized = Image.fromarray(rgb).quantize(255, method=Image.MEDIANCUT, dither=Image.NONE)
    indices = np.array(quantized, np.uint8) + 1
    colors = np.array(quantized.getpalette()[:255 * 3]).reshape(-1, 3)
    if len(colors) < 255:
        colors = np.vstack([colors, np.zeros((255 - len(colors), 3), int)])
    sheet = np.zeros((176, 256), np.uint8)
    sheet[:H] = indices
    deep = 1 + int(np.argmin(np.abs(colors - (84, 160, 228)).sum(axis=1)))
    sheet[H:] = deep
    pal = [(0, 0, 0)] + [tuple(int(v) for v in c) for c in colors]
    flat = [v for c in pal for v in c]
    image = Image.fromarray(sheet, "P")
    image.putpalette(flat)
    image.save(GRA / "07.png", transparency=0)
    # The overlay of Unova's roads and rings, emptied
    overlay = Image.open(GRA / "05.png")
    blank = Image.fromarray(np.zeros((overlay.height, overlay.width), np.uint8), "P")
    blank.putpalette(flat)
    blank.save(GRA / "05.png", transparency=0)
    # The first of 00.pal's 16 palettes
    lines = (GRA / "00.pal").read_text().splitlines()
    for i, (r, g, b) in enumerate(pal):
        lines[3 + i] = f"{r} {g} {b}"
    (GRA / "00.pal").write_text("\n".join(lines) + "\n")
    print("hoenn town map: done")


if __name__ == "__main__":
    main()
