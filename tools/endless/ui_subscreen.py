#!/usr/bin/env python3
"""Endless Emerald: the bottom screen shown on the field before the player has a C-Gear, redrawn in Hoenn's colors.

    python3 tools/endless/ui_subscreen.py

Black 2 shows dark blue stripes there (ARCID_C_GEAR: characters 02, screen 03, palettes 00 and 01 by the player's
gender). This paints a new picture, 256x192: a sky that brightens into a sea of soft waves, a large faint Poké Ball,
in 15 colors of Emerald's teals and greens, cut into its distinct 8x8 tiles (02.png, rows of 32 tiles), mapped by the
screen (03.nscr, 32x32 tiles, the rows under the picture blank), both palettes the same. Tile 0 is blank: the
screen's other BGs share the characters and show tile 0 everywhere.
"""
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "res/graphics/c_gear"

# Index 0 is the backdrop's (never shown here); 1-15 the picture's colors
COLORS = [(0, 0, 0),
          (232, 248, 240), (204, 238, 226), (176, 226, 214), (148, 212, 204), (120, 196, 194),  # sky, light to deep
          (92, 178, 184), (66, 156, 172), (46, 132, 156), (32, 108, 136), (22, 86, 114),     # sea, light to deep
          (250, 252, 250), (188, 232, 220), (250, 252, 250), (250, 252, 250),                # foam, crests, sparkles
          (250, 252, 250)]                                                                    # crests (second set)


def paint():
    h, w = 192, 256
    ys, xs = np.mgrid[0:h, 0:w]
    image = np.zeros((h, w), np.uint8)
    # The sky: five bands, the lightest at the top
    sky = 1 + np.clip((ys / 112 * 5).astype(int), 0, 4)
    image[:] = sky
    # The sea from row 112: waves whose crests move with x, darker in depth
    for band in range(5):
        top = 112 + band * 16 + 3 * np.sin(xs / 24 + band * 1.7)
        image[ys >= top] = 6 + band
        crest = (ys >= top) & (ys < top + 1.2)
        # The crests alternate in runs of 6 pixels between two colors (11 and 15), which the game swaps back and
        # forth (c_gear_no_c_gear.c), so that light seems to run along the waves
        alternate = ((xs + band * 3) // 6) % 2 == 1
        image[crest & (band < 3) & ~alternate] = 11 if band == 0 else 12
        image[crest & (band < 3) & alternate] = 15
    # A large faint Poké Ball on the sky, its lines a shade off the sky's
    cx, cy, r = 128, 70, 46
    d = np.hypot(xs - cx, ys - cy)
    ring = (d > r - 2) & (d <= r) & (ys < 112)
    band = (np.abs(ys - cy) <= 1) & (d < r) & (ys < 112)
    button = (d > 9) & (d <= 11) & (ys < 112)
    for mask in (ring, band, button):
        image[mask] = np.clip(image[mask] + 1, 1, 5)
    # Sparkles on the sea
    # Sparkles on the sea, in two sets (colors 13 and 14) that the game makes twinkle in turn
    for i, (x, y) in enumerate(((40, 134), (88, 150), (172, 128), (214, 146), (130, 172), (24, 170), (236, 178),
                                (64, 120), (196, 162), (110, 140))):
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            image[y + dy, x + dx] = 13 if i % 2 else 14
    return image


def main():
    image = paint()
    # Tile 0 stays blank: the other BGs of this screen (BG4, BG5) share the characters and are filled with tile 0
    tiles, index, screen = [bytes(64)], {bytes(64): 0}, []
    for ty in range(32):
        for tx in range(32):
            if ty >= 24:
                tile = bytes(64)
            else:
                tile = image[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].tobytes()
            if tile not in index:
                index[tile] = len(tiles)
                tiles.append(tile)
            screen.append(index[tile])
    rows = math.ceil(len(tiles) / 32)
    sheet = np.zeros((rows * 8, 256), np.uint8)
    for i, tile in enumerate(tiles):
        sheet[(i // 32) * 8:(i // 32) * 8 + 8, (i % 32) * 8:(i % 32) * 8 + 8] = np.frombuffer(tile, np.uint8).reshape(8, 8)
    out = Image.fromarray(sheet, "P")
    flat = [v for c in COLORS for v in c]
    out.putpalette(flat + [0] * (768 - len(flat)))
    out.save(FOLDER / "02.png")
    original = (FOLDER / "03.nscr").read_bytes()
    (FOLDER / "03.nscr").write_bytes(original[:36] + struct.pack("<1024H", *screen) + original[36 + 2048:])
    for name in ("00.pal", "01.pal"):
        lines = (FOLDER / name).read_text().splitlines()
        for i, (r, g, b) in enumerate(COLORS):
            lines[3 + i] = f"{r} {g} {b}"
        (FOLDER / name).write_text("\n".join(lines) + "\n")
    print(f"subscreen: {len(tiles)} tiles")


if __name__ == "__main__":
    main()
