#!/usr/bin/env python3
"""Endless Emerald: turns Boundless Black 2's sprites (DS quality) into Emerald's characters.

    python3 tools/endless/sprite_edits.py

Boundless's people follow Omega Ruby and Alpha Sapphire's designs; Emerald's differ. Each EDITS entry recolors a
sprite (palette index -> Emerald's color, read from Emerald's own sprite) and redraws rows of pixels: every row of a
frame equal to an `old` pattern (one character per pixel: '.' transparent, 'o' outline, hex digits the palette) becomes
the `new` one, and the same for its mirror image in the frames that face the other way. Professor Birch: Emerald's
reddish-brown hair, no glasses, a beard, a green tie and brown shorts.
"""
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]

EDITS = {
    "birch": {
        "colors": {5: (82, 24, 8), 8: (138, 52, 36), 11: (186, 84, 58), 3: (65, 123, 0), 4: (115, 189, 0),
                   6: (112, 66, 40), 9: (156, 100, 60), 2: (62, 30, 14)},
        "rows": [
            # Facing down: the glasses go, the eyes stay, a beard around the mouth
            ("o5cc55ceec55cc5o", "o8ceeoeeeeoeec8o"),
            ("o55ao5885oa55o", "o8eeoecceoee8o"),
            ("ocfoceecofco", "o8coceecoc8o"),
            ("o8ceeeeeec8o", "o58ceeeec85o"),
            ("o8ceccec8o", "o58c55c85o"),
            # Facing left (and, mirrored, right)
            ("8ec55c588888888", "8eceeec88888888"),
            ("885oa555558888o", "8ceoeec8888888o"),
            ("8ecofcc5ce8888o", "8ecoecc8ce8888o"),
            ("ceeeeec8ce888o", "ceeee558ce888o"),
            ("8ceeccc885oo", "85eecc5885oo"),
        ],
    },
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
