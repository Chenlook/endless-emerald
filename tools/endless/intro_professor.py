#!/usr/bin/env python3
"""Endless Emerald: Professor Birch (Seko) in the intro, in place of Professor Juniper's sprite.

    python3 tools/endless/intro_professor.py POKEEMERALD_DIR

Juniper is a multi-cell sprite (res/graphics/intro/professor.*): pieces (head, mouths, eyes, torso poses, arms, legs)
cut out of one 256x128 texture, each a cell whose quad (professor.bin, MultiCellSprite's file) says where it is drawn
and which part of the texture it shows, assembled by the multi-cells (.nmcr) and animated by the sequences (.nanr,
.nmar). Birch takes the whole of one cell: cell 1, which sequence 0 shows (the idle pose and the third pose), and which
sequence 26 now shows too (the second pose, where it bobs up and down); every other cell is left empty (a quad of no
size), so that nothing of Juniper is drawn.

Birch's picture is Emerald's intro artwork (graphics/birch_speech/birch.png, 64x64), doubled with EPX (smooth
diagonals, no new colors) to the size of Juniper's sprite, its outlines thinned back to one texel, in its 16 colors.
"""
import json
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
INTRO = ROOT / "res/graphics/intro"
BIRCH_CELL = 1
OUTLINE = 15


def epx(a):
    h, w = a.shape
    out = np.zeros((h * 2, w * 2), a.dtype)
    p = np.pad(a, 1, mode="edge")
    for y in range(h):
        for x in range(w):
            center, up, right, left, down = p[y + 1, x + 1], p[y, x + 1], p[y + 1, x + 2], p[y + 1, x], p[y + 2, x + 1]
            e = [center] * 4
            if left == up and left != down and up != right:
                e[0] = up
            if up == right and up != left and right != down:
                e[1] = right
            if down == left and down != right and left != up:
                e[2] = left
            if right == down and right != up and down != left:
                e[3] = down
            out[2 * y, 2 * x], out[2 * y, 2 * x + 1], out[2 * y + 1, 2 * x], out[2 * y + 1, 2 * x + 1] = e
    return out


def thin_outlines(a):
    """The doubled outlines back to one texel: the inner one of a pair takes the color inside it."""
    out = a.copy()
    h, w = a.shape

    def at(y, x):
        return a[y, x] if 0 <= y < h and 0 <= x < w else 0

    for y in range(h):
        for x in range(w):
            if a[y, x] != OUTLINE or 0 in (at(y - 1, x), at(y + 1, x), at(y, x - 1), at(y, x + 1)):
                continue
            if at(y, x - 1) == OUTLINE and at(y, x + 1) not in (0, OUTLINE):
                out[y, x] = at(y, x + 1)
            elif at(y - 1, x) == OUTLINE and at(y + 1, x) not in (0, OUTLINE):
                out[y, x] = at(y + 1, x)
    return out


def picture(pokeemerald):
    source = Image.open(pokeemerald / "graphics/birch_speech/birch.png")
    pixels = thin_outlines(epx(np.array(source)))
    xs = np.nonzero(pixels.any(axis=0))[0]
    shift = 64 - (xs.min() + xs.max() + 1) // 2
    sheet = np.zeros((128, 256), np.uint8)
    sheet[:, max(0, shift):128 + min(0, shift)] = pixels[:, max(0, -shift):128 - max(0, shift)]
    return sheet, source.getpalette()[:48]


def write_bin(path, cells):
    blob = struct.pack("<IHHhh", len(cells), 0, 0, 0, 0)
    for quad in cells:
        blob += struct.pack("<12i", *(round(v * 4096) for v in quad), *([0] * 6))
    path.write_bytes(blob)


def main():
    pokeemerald = Path(sys.argv[1])
    sheet, palette = picture(pokeemerald)
    image = Image.fromarray(sheet, "P")
    image.putpalette(palette + [0] * (768 - len(palette)))
    image.save(INTRO / "professor.png", transparency=0)
    (INTRO / "professor.pal").write_text("JASC-PAL\n0100\n16\n" + "".join(
        f"{palette[i * 3]} {palette[i * 3 + 1]} {palette[i * 3 + 2]}\n" for i in range(16)))
    # The cells' quads: x, y (units of 16 texels, y up), width, height, then the texture's s, t (texels)
    count = struct.unpack_from("<I", (INTRO / "professor.bin").read_bytes())[0]
    cells = [(0, 0, 0, 0, 0, 0)] * count
    cells[BIRCH_CELL] = (-4.0, 4.0, 128.0, 128.0, 0.0, 0.0)
    write_bin(INTRO / "professor.bin", cells)
    # Sequence 26 (the second pose's body) shows Birch's cell, keeping its bob
    animations = INTRO / "professor.nanr.json"
    if not animations.exists():
        subprocess.run([sys.executable, str(ROOT / "tools/data/nitro_cells.py"), "edit", str(INTRO / "professor.nanr")],
                       check=True)
    data = json.loads(animations.read_text())
    for frame in data["sequences"][26]["frames"]:
        frame["content"]["index"] = BIRCH_CELL
    animations.write_text(json.dumps(data, indent=1) + "\n")
    print("intro professor: done")


if __name__ == "__main__":
    main()
