#!/usr/bin/env python3
"""Endless Emerald: the message windows in Hoenn's colors (a first step of the new interface).

    python3 tools/endless/ui_colors.py

Recolors the window frame archive's palettes (res/graphics/winframe/, ARCID_WINFRAME): the talk balloon's outline
(00.pal, its first palette: indices 1-3, from the edge inward) in Emerald's sea teal instead of Black 2's grey, and
the system windows (02.pal, the field's system message; 03.pal, the system frame) in deep teal blues, their white text
unchanged. The talk balloon's frame (05.png) gets a thicker border, as Emerald's windows have: two texels of the dark
teal and a light inner line, its corners rounded to match (tiles 1, 3 and 4: corner, top, left; the game flips them
for the other sides), and the tails' soft texels darkened to the outline so they join the border. The originals are
read from git, so the script can be run again.
"""
import io
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "res/graphics/winframe"
ORIGINAL = "6c0346f42"
EDITS = {
    "00.pal": {1: (44, 110, 128), 2: (110, 186, 196), 3: (186, 232, 230)},
    "02.pal": {1: (22, 60, 76), 2: (58, 122, 140), 3: (150, 206, 210)},
    "03.pal": {2: (156, 218, 214), 3: (64, 140, 158), 4: (12, 52, 68), 5: (34, 100, 122)},
}


CORNER = ["00000000", "00000000", "00000111", "00011111", "00113333", "00113fff", "00113fff", "00113fff"]
TOP = ["00000000", "00000000", "11111111", "11111111", "33333333", "ffffffff", "ffffffff", "ffffffff"]
LEFT = ["00113fff"] * 8


def balloon():
    data = subprocess.run(["git", "show", f"{ORIGINAL}:res/graphics/winframe/05.png"], cwd=ROOT, check=True,
                          capture_output=True).stdout
    image = Image.open(io.BytesIO(data))
    pixels = np.array(image)
    for tile, rows in ((1, CORNER), (3, TOP), (4, LEFT)):
        pixels[:, tile * 8:tile * 8 + 8] = [[int(c, 16) for c in row] for row in rows]
    for tile in range(5, 24):
        block = pixels[:, tile * 8:tile * 8 + 8]
        block[block == 2] = 1
    out = Image.fromarray(pixels, "P")
    out.putpalette(image.getpalette())
    out.save(FOLDER / "05.png")


# The field's system windows (signs' "It's Professor Birch's bag!", yes/no, lists: BG2, blended over the field at
# 16/4) are filled with the font's palette 07.pal, index 15, black in Black 2. They match the talk balloon instead,
# as all of Emerald's boxes look alike: white, with dark grey letters (1) and a light shadow (2)
FONT_EDITS = {"07.pal": {15: (248, 250, 250), 1: (72, 80, 88), 2: (200, 208, 212)}}


def main():
    balloon()
    for folder, edits in (("res/graphics/winframe", EDITS), ("res/fonts/font", FONT_EDITS)):
        for name, colors in edits.items():
            text = subprocess.run(["git", "show", f"{ORIGINAL}:{folder}/{name}"], cwd=ROOT, check=True,
                                  capture_output=True, text=True).stdout
            lines = text.splitlines()
            for index, (r, g, b) in colors.items():
                lines[3 + index] = f"{r} {g} {b}"
            (ROOT / folder / name).write_text("\n".join(lines) + "\n")
    print("ui colors: done")


if __name__ == "__main__":
    main()
