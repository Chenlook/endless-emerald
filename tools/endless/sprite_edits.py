#!/usr/bin/env python3
"""Endless Emerald: turns Boundless Black 2's sprites (DS quality) into Emerald's characters.

    python3 tools/endless/sprite_edits.py

Boundless's people follow Omega Ruby and Alpha Sapphire's designs; Emerald's differ. Each EDITS entry recolors a
sprite (palette index -> Emerald's color, read from Emerald's own sprite) and redraws rows of pixels: every row of a
frame equal to an `old` pattern (one character per pixel: '.' transparent, 'o' outline, hex digits the palette) becomes
the `new` one, and the same for its mirror image in the frames that face the other way. Professor Birch: Emerald's
see birch_sprite.py for Professor Birch, redrawn after Emerald's artwork.
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]

EDITS = {
    # The player: Emerald's green band on the white hat (Boundless has Omega Ruby's red one); the red and black
    # clothes and the green bag already match
    "hero": {"colors": {10: (206, 62, 56), 6: (130, 30, 24)}, "rows": [], "head": {10: 8, 6: 5}},
    # Emerald's May wears a green bandana (Boundless: Omega Ruby's red one)
    "heroine": {"colors": {13: (150, 222, 96)}, "rows": [], "head": {9: 5, 12: 13}},
    "may": {"colors": {13: (150, 222, 96)}, "rows": [], "head": {9: 5, 12: 13}},
    "brendan": {"colors": {10: (206, 62, 56), 6: (130, 30, 24)}, "rows": [], "head": {10: 8, 6: 5}},
}


def code(value):
    return "." if value == 0 else "o" if value == 1 else "%x" % value


def apply(name, edit):
    path = ROOT / "res/field/actors" / name / "sprite.png"
    image = Image.open(path)
    palette = image.getpalette()[:48]
    for index, color in edit["colors"].items():
        palette[index * 3:index * 3 + 3] = color
    pixels = np.array(image)
    # Recolors in each frame's head (its top 16 rows): palette index -> another index of the same sprite
    for old, new in edit.get("head", {}).items():
        head = pixels[:16]
        head[head == old] = new
    rows = ["".join(code(v) for v in row) for row in pixels]
    changed = 0
    for old, new in edit["rows"]:
        if len(old) != len(new):
            raise ValueError(f"{old} -> {new}: not the same length")
        for pattern, replacement in ((old, new), (old[::-1], new[::-1])):
            for y, row in enumerate(rows):
                start = row.find(pattern)
                while start >= 0:
                    for i, char in enumerate(replacement):
                        if char != "?":
                            pixels[y, start + i] = 0 if char == "." else 1 if char == "o" else int(char, 16)
                    changed += 1
                    start = row.find(pattern, start + 1)
            rows = ["".join(code(v) for v in row) for row in pixels]
    image = Image.fromarray(pixels.astype(np.uint8), "P")
    image.putpalette(palette + [0] * (768 - len(palette)))
    image.info["transparency"] = 0
    image.save(path, transparency=0)
    pal = ROOT / "res/field/actors" / name / "sprite.pal"
    pal.write_text("JASC-PAL\n0100\n16\n" + "".join(f"{palette[i * 3]} {palette[i * 3 + 1]} {palette[i * 3 + 2]}\n"
                                                    for i in range(16)))
    print(f"{name}: {changed} rows redrawn")


def main():
    for name, edit in EDITS.items():
        apply(name, edit)


if __name__ == "__main__":
    main()
