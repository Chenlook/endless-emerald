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
    # Mom: Emerald's red-brown hair, pink top and blue skirt on Boundless's woman with long brown hair (record 8409)
    "mom": {"colors": {13: (238, 156, 196), 11: (206, 104, 156), 10: (150, 58, 104), 8: (96, 128, 184),
                       3: (72, 34, 30), 4: (114, 58, 50), 7: (152, 90, 74)},
            "rows": [], "regions": [(20, 27, {15: 13, 13: 11, 9: 10}), (27, 32, {10: 8, 9: 8, 13: 11, 15: 13})]},
    # The rival's mother: Emerald's blue top (Boundless's woman 8644 wears purple)
    "rival_mom": {"colors": {3: (40, 64, 120), 5: (56, 96, 176), 7: (96, 144, 224)}, "rows": []},
    # Emerald's townsfolk (Boundless's people in Emerald's colors)
    # Twin: dark red-brown hair, a red bow and a red top
    "hoenn_twin": {"colors": {4: (120, 52, 44), 5: (168, 84, 64), 8: (176, 36, 44), 12: (248, 96, 104),
                              9: (224, 64, 72)}, "rows": []},
    # Fat man: khaki hair, a blue shirt (Boundless: grey hair, pink overalls)
    "hoenn_fat_man": {"colors": {2: (96, 80, 40), 5: (168, 144, 72), 11: (64, 104, 192), 12: (112, 152, 232),
                                 4: (176, 196, 220), 9: (236, 240, 248)}, "rows": []},
    # Boy: a red shirt
    "hoenn_boy": {"colors": {8: (176, 44, 44), 10: (240, 104, 96)}, "rows": []},
    # Youngster: a blue cap, a white shirt
    "hoenn_youngster": {"colors": {3: (40, 64, 136), 4: (64, 104, 200), 6: (104, 152, 232), 7: (192, 200, 220),
                                   9: (240, 244, 250)}, "rows": []},
    # Girl: a yellow hairband
    "hoenn_girl": {"colors": {11: (248, 200, 48), 6: (192, 136, 24)}, "rows": []},
    # Maniac: dark clothes
    "hoenn_maniac": {"colors": {3: (52, 52, 70), 5: (86, 86, 112)}, "rows": []},
    # Mart employee: the Mart's blue shirt, dark trousers (Boundless 8706: purple shirt, khaki trousers)
    "hoenn_mart_employee": {"colors": {5: (48, 96, 192), 8: (104, 160, 240), 6: (48, 56, 88), 9: (80, 92, 132)},
                            "rows": []},
    # Birch's aide (Emerald's scientist): red-brown hair, glasses, lab coat, a green shirt
    "lab_aide": {"colors": {5: (82, 30, 16), 8: (136, 60, 40), 11: (176, 92, 62), 3: (65, 123, 0),
                            4: (115, 189, 0)}, "rows": []},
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
    # Recolors in a band of rows of every frame: (first row, end row, {index: index})
    for top, bottom, mapping in edit.get("regions", []):
        band = pixels[top:bottom].copy()
        for old, new in mapping.items():
            pixels[top:bottom][band == old] = new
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
