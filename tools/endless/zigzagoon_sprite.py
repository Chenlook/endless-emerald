#!/usr/bin/env python3
"""Endless Emerald: Route 101's Zigzagoon (the one chasing Professor Birch) on the map, from Emerald's own sprite.

    python3 tools/endless/zigzagoon_sprite.py POKEEMERALD_DIR

Emerald draws it at the size Black 2 draws walking Pokémon (32x32 frames), so its design is kept pixel for pixel and
redone in the DS's way: Zigzagoon's real colors (Emerald's chaser is pink-tinted), more shades in the fur (a lit
cream and a mid brown), colored outlines instead of black ones where the fur meets the outside, as Black 2's
sprites do. Frames: Emerald's walking frames (down, up, left) in Black 2's order: up, down, left, right (mirrored),
two steps each. Writes res/field/actors/pokemon/zigzagoon/sprite.png and sprite.pal.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "res/field/actors/pokemon/zigzagoon"
# Emerald's palette index -> the new one (enemy_zigzagoon.pal: 1-3 the fur from light to dark, 4 the dark fur,
# 5-7 the mask, 8 the outline, 9 the eyes' white, 12-13 the tongue)
PALETTE = [
    (115, 197, 164),  # 0 transparent
    (250, 240, 214),  # 1 cream, lit
    (226, 204, 160),  # 2 cream
    (176, 128, 80),   # 3 brown
    (106, 72, 46),    # 4 dark brown
    (120, 112, 128),  # 5 mask, lit
    (84, 78, 96),     # 6 mask
    (52, 48, 62),     # 7 mask, dark
    (36, 30, 40),     # 8 outline
    (236, 240, 248),  # 9 eye white
    (255, 197, 90),   # 10
    (140, 98, 62),    # 11 mid brown
    (214, 80, 80),    # 12 tongue
    (150, 50, 60),    # 13 tongue, dark
    (255, 255, 255),  # 14 shine
    (72, 50, 34),     # 15 outline on the fur
]
FRAMES = [5, 6, 3, 4, 7, 8, 7, 8]  # Emerald's walking frames for up, down, left, right (mirrored)


def redo(frame):
    out = frame.copy()
    h, w = frame.shape
    for y in range(h):
        for x in range(w):
            v = frame[y, x]
            if v == 3:
                # The brown's lower half in its mid shade: fur rounded by the light from above
                below = y + 1 < h and frame[y + 1, x] in (3, 4)
                above = y > 0 and frame[y - 1, x] in (1, 2)
                if above:
                    out[y, x] = 3
                elif not below:
                    out[y, x] = 11
            if v == 8:
                # An outline next to the fur (not the mask) takes the fur's dark color
                around = [frame[j, i] for j, i in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1))
                          if 0 <= j < h and 0 <= i < w]
                if any(a in (1, 2, 3, 4) for a in around) and not any(a in (5, 6, 7, 9) for a in around):
                    out[y, x] = 15
    return out


def main():
    pokeemerald = Path(sys.argv[1])
    sheet = np.array(Image.open(pokeemerald / "graphics/object_events/pics/pokemon/enemy_zigzagoon.png"))
    frames = [sheet[:, i * 32:(i + 1) * 32] for i in range(sheet.shape[1] // 32)]
    out = np.zeros((32, 32 * 8), dtype=np.uint8)
    for index, source in enumerate(FRAMES):
        frame = redo(frames[source])
        if index >= 6:
            frame = frame[:, ::-1]
        out[:, index * 32:(index + 1) * 32] = frame
    image = Image.fromarray(out, "P")
    flat = [value for color in PALETTE for value in color]
    image.putpalette(flat + [0] * (768 - len(flat)))
    image.save(OUT / "sprite.png", transparency=0)
    (OUT / "sprite.pal").write_text("JASC-PAL\n0100\n16\n" + "".join(f"{r} {g} {b}\n" for r, g, b in PALETTE))
    print("zigzagoon: done")


if __name__ == "__main__":
    main()
