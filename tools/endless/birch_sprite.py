#!/usr/bin/env python3
"""Endless Emerald: Professor Birch (Seko) as Emerald's artwork draws him, at Black 2's sprite size.

    python3 tools/endless/birch_sprite.py

Emerald's artwork (pokeemerald graphics/birch_speech/birch.png): a stocky man, curly brown hair, a short full beard,
a white lab coat with short rolled sleeves, open on a charcoal T-shirt, khaki shorts with a belt, dark sandals. The
head is Boundless Black 2's Birch (its record 8404, kept in the commit below) without the glasses and with a beard,
recolored; the body is drawn here, wide and short, from BODY's pixel rows (one character per pixel), for each facing
and step. Rows 18 to 31 of each 32x32 frame are the body (the head moved up two rows); walking frames bob the whole sprite one pixel up.
"""
import subprocess
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ("4faf4d536", "res/field/actors/birch/sprite.png")  # Boundless's Birch, as boundless_sprites.py took it
# Palette indices: Boundless's, recolored after Emerald's artwork
COLORS = {5: (66, 38, 22), 8: (116, 74, 44), 11: (156, 106, 64),  # hair and beard
          3: (58, 58, 66), 4: (92, 92, 102),  # T-shirt
          9: (200, 168, 108), 6: (152, 120, 72), 2: (100, 76, 44),  # shorts
          7: (62, 56, 52)}  # sandals
KEYS = {".": 0, "o": 1, "W": 15, "w": 13, "v": 10, "S": 3, "s": 4, "K": 9, "k": 6, "d": 2, "e": 14, "c": 12,
        "n": 7, "b": 2}

# The head's rows: drop the glasses, keep the eyes, add the beard (see sprite_edits.py's patterns)
HEAD_ROWS = [
    ("o5cc55ceec55cc5o", "o8ceeoeeeeoeec8o"),
    ("o55ao5885oa55o", "o8eeoecceoee8o"),
    ("ocfoceecofco", "o8coceecoc8o"),
    ("o8ceeeeeec8o", "o588ceec885o"),
    ("o8ceccec8o", "o58855885o"),
    ("8ec55c588888888", "8eceeec88888888"),
    ("885oa555558888o", "8ceoeec8888888o"),
    ("8ecofcc5ce8888o", "8ecoecc8ce8888o"),
    ("ceeeeec8ce888o", "ceee5558ce888o"),
    ("8ceeccc885oo", "855e555885oo"),
]

# The hair parted in the middle, falling to both sides (rows 2-9 of a frame before the walking bob), as the artwork
# draws it: front and back from their left half (mirrored), the side as seen facing left (mirrored for the right)
HAIR = {
    # (row, left half, right half): parted in the middle, strands in two browns, sheen (khaki, 9) on the left
    "front": [(2, "................", "................"),
              (3, "...........ooooo", "ooooo..........."),
              (4, ".........oo8b995", "5bbb8oo........."),
              (5, "........o58b99b5", "5bb8b85o........"),
              (6, "........o8b99b85", "58bb8b8o........"),
              (7, ".......o58b9b85e", "e58b8b85o......."),
              (8, ".......o8bb885ee", "ee588b8bo......."),
              (9, ".......o8b85eeee", "eeee58b8o.......")],
    "back": [(2, "................", "................"),
             (3, "...........ooooo", "ooooo..........."),
             (4, ".........oo8b995", "5bbb8oo........."),
             (5, "........o58b99b5", "5bb8b85o........"),
             (6, "........o8b99bb8", "8bbb8b8o........"),
             (7, ".......o58b9bb8b", "b8bb8b85o......."),
             (8, ".......o8bb9b8bb", "bb8bb8b8o......."),
             (9, ".......o8b9bb8bb", "bb8bbb88o......."),
             (10, ".......oc8b9b8bb", "b8bb8b8co......."),
             (11, ".......oc8bb8bb8", "bb8bb88co......."),
             (12, ".......oc88b8bb8", "b8bb8b8co......."),
             (13, "........o58b8bb8", "8bb8b85o........"),
             (14, ".........o88b8bb", "b8b888o........."),
             (15, "..........o8885b", "b5888o.........."),
             (16, "..........o88585", "58588o..........")],
    # Facing left (mirrored for the right)
    "side": [(1, "................................"), (2, "................................"),
             (3, "...........oooooooooo..........."),
             (4, ".........oo8b99bbbb88oo........."),
             (5, "........o58b99bb8bbb885o........"),
             (6, "........o8b9bb8bbb8bb85o........"),
             (7, "........o58bb8b8bb8bb88o........"),
             (8, ".........o58b8bbb8bb8b8o........")],
}


def hair(cell, facing):
    """Draws HAIR's rows on a frame (facing: 0 up, 1 down, 2 left, 3 right)."""
    kind = ("back", "front", "side", "side")[facing]
    for y, *halves in HAIR[kind]:
        row = "".join(halves)
        if facing == 3:
            row = row[::-1]
        cell[y] = [0 if char == "." else 1 if char == "o" else int(char, 16) for char in row]


FRONT = [
    "...oowWWwSSwWWwoo...",
    "..owWWWwSSSSwWWWwo..",
    ".owWWWWwSsSSwWWWWwo.",
    "owWWWWwSSSSSSwWWWWwo",
    "oewWWWwSSSSSSwWWWweo",
    "oewWWWwSSSSSSwWWWweo",
    "ocwWWWwbbbbbbwWWWwco",
    ".oowWWwKKKKKKwWWwoo.",
    "...owWwKKKKKKwWwo...",
    "...ovvvkKKKKkvvvo...",
    "....okKKkooKKKko....",
]
FRONT_LEGS = [
    ["....oeeco..oceeo....", "....oecco..occeo....", "....onnno..onnno...."],
    ["....oeeco..okkko....", "....onnno..oceeo....", "..........onnno....."],
    ["....okkko..oceeo....", "....oeeco..onnno....", ".....onnno.........."],
]
BACK = [
    "...oowWWWWWWWWwoo...",
    "..owWWWWWWWWWWWWwo..",
    ".owWWWWWWwWWWWWWWwo.",
    "owWWWWWWWwWWWWWWWWwo",
    "oewWWWWWWwWWWWWWWweo",
    "oewWWWWWWwWWWWWWWweo",
    "ocwWWWWWWwWWWWWWWwco",
    ".oowWWWWWwWWWWWWwoo.",
    "...owWWWWwWWWWWwo...",
    "...ovvvvvwvvvvvvo...",
    "....okKKkooKKKko....",
]
SIDE = [
    ".......oowWWoo......",
    "......owWWWWwwo.....",
    ".....owWWWWWWwvo....",
    "....oSwWWWWWWwvo....",
    "....oSSwWWWWWwvo....",
    "....oSSwWWeWWwvo....",
    "....oSSbbWcwwwvo....",
    "....oSKKKwWWwwvo....",
    ".....oKKKwWwwvo.....",
    ".....okKKvvvvvo.....",
    "......okKKKko.......",
]
SIDE_LEGS = [
    ["......oeeeo.........", "......oecco.........", "......onnnno........"],
    [".....oeco.oeco......", ".....oeco.onno......", "....onnno..........."],
    [".....oeco.oeco......", ".....onno.oeco......", "..........onnno....."],
]


def code(value):
    return "." if value == 0 else "o" if value == 1 else "%x" % value


def head_edits(pixels):
    rows = ["".join(code(v) for v in row) for row in pixels]
    for old, new in HEAD_ROWS:
        for pattern, replacement in ((old, new), (old[::-1], new[::-1])):
            for y, row in enumerate(rows):
                start = row.find(pattern)
                while start >= 0:
                    for i, char in enumerate(replacement):
                        pixels[y, start + i] = 0 if char == "." else 1 if char == "o" else int(char, 16)
                    start = row.find(pattern, start + 1)
            rows = ["".join(code(v) for v in row) for row in pixels]


def body(rows, legs, mirrored):
    lines = [row.ljust(20, ".")[:20] for row in rows + legs]
    cells = np.array([[KEYS[c] for c in line] for line in lines])
    return cells[:, ::-1] if mirrored else cells


def main():
    data = subprocess.run(["git", "show", ":".join(SOURCE)], cwd=ROOT, check=True, capture_output=True).stdout
    image = Image.open(BytesIO(data))
    palette = image.getpalette()[:48]
    for index, color in COLORS.items():
        palette[index * 3:index * 3 + 3] = color
    pixels = np.array(image).astype(int)
    head_edits(pixels)
    # Black 2's frames: up, down, left, right, each standing then two steps
    source = pixels.copy()
    for frame in range(12):
        facing, step = divmod(frame, 3)
        cell = pixels[:, frame * 32:(frame + 1) * 32]
        stand = source[:, (facing * 3) * 32:(facing * 3 + 1) * 32]
        new = np.zeros((32, 32), dtype=int)
        new[:18] = stand[2:20]
        template, legs = {0: (BACK, FRONT_LEGS), 1: (FRONT, FRONT_LEGS), 2: (SIDE, SIDE_LEGS),
                          3: (SIDE, SIDE_LEGS)}[facing]
        new[18:32, 6:26] = body(template, legs[step], facing == 3)
        hair(new, facing)
        if step:
            new = np.vstack([new[1:], np.zeros((1, 32), dtype=int)])
        cell[:] = new
    out = Image.fromarray(pixels.astype(np.uint8), "P")
    out.putpalette(palette + [0] * (768 - len(palette)))
    path = ROOT / "res/field/actors/birch"
    out.save(path / "sprite.png", transparency=0)
    (path / "sprite.pal").write_text("JASC-PAL\n0100\n16\n" + "".join(
        f"{palette[i * 3]} {palette[i * 3 + 1]} {palette[i * 3 + 2]}\n" for i in range(16)))
    print("birch: done")


if __name__ == "__main__":
    main()
