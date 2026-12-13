#!/usr/bin/env python3
"""Endless Emerald: the battle's touch screen in a brighter Poké Ball (a first pass).

    python3 tools/endless/ui_battle.py

Black 2's command screen (res/graphics/btlv/, ARCID_BTLV: characters 358.png, the ball's screen 372.nscr, palette
360.pal for Black 2) is a Poké Ball with a red top and a near-black bottom half. Its bottom half (palette 1, indices
10 to 15, a gradient from the band down) becomes a real Poké Ball's white, softly shaded toward the bottom, as White
2's own palette (359.pal) already makes it light: brighter, like Emerald's battles. The originals are read from git,
so the script can be run again. The HP gauges' black body (431.pal) turns deep sea teal.
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = "6c0346f42"

WHITE_HALF = {10: (246, 248, 250), 11: (236, 240, 244), 12: (224, 230, 236), 13: (210, 218, 226),
              14: (196, 206, 216), 15: (182, 194, 206)}


# The HP gauges (431.pal for Black 2, palettes 0-2 by HP color): their black body (3, 4, 13) and greys (14, 15)
# become deep sea teals; the white text (1) and the HP, EXP colors stay.
GAUGE = {3: (40, 86, 104), 4: (26, 60, 76), 13: (26, 60, 76), 14: (150, 198, 208), 15: (70, 122, 140)}


def gauges():
    path = "res/graphics/btlv/431.pal"
    lines = subprocess.run(["git", "show", f"{ORIGINAL}:{path}"], cwd=ROOT, check=True, capture_output=True,
                           text=True).stdout.splitlines()
    for palette in range(3):
        for index, rgb in GAUGE.items():
            lines[3 + palette * 16 + index] = "{} {} {}".format(*rgb)
    (ROOT / path).write_text("\n".join(lines) + "\n")


# The message box at the bottom of the top screen (characters 356.png, palette 357.pal, palette 0): a band of index
# 12 (black, drawn translucent over the battle) between two lines (10, 11). It becomes Emerald's battle box, a deep
# sea teal under a light aqua rim; the white letters stay.
MESSAGE = {10: (132, 206, 212), 11: (44, 108, 126), 12: (18, 54, 70)}


def message_box():
    path = "res/graphics/btlv/357.pal"
    lines = subprocess.run(["git", "show", f"{ORIGINAL}:{path}"], cwd=ROOT, check=True, capture_output=True,
                           text=True).stdout.splitlines()
    for index, rgb in MESSAGE.items():
        lines[3 + index] = "{} {} {}".format(*rgb)
    (ROOT / path).write_text("\n".join(lines) + "\n")


def main():
    gauges()
    message_box()
    path = "res/graphics/btlv/360.pal"
    lines = subprocess.run(["git", "show", f"{ORIGINAL}:{path}"], cwd=ROOT, check=True, capture_output=True,
                           text=True).stdout.splitlines()
    for index, rgb in WHITE_HALF.items():
        lines[3 + 16 + index] = "{} {} {}".format(*rgb)
    (ROOT / path).write_text("\n".join(lines) + "\n")
    print("ui battle: done")


if __name__ == "__main__":
    main()
