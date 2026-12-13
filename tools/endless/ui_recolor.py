#!/usr/bin/env python3
"""Endless Emerald: Black 2's dark grey interface recolored in Hoenn's teal blues (a first step of the new interface).

    python3 tools/endless/ui_recolor.py

For each palette listed in PALETTES (JASC files of res/graphics/), the colors without hue (Black 2's blacks and greys,
saturation under 0.18) take Emerald's sea teal, keeping their lightness, with more color in the mid tones; white stays
white and the colored accents (icons, highlights) stay as they are. The original palettes are read from git, so the
script can be run again.
"""
import colorsys
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = "6c0346f42"
HUE = 190 / 360
PALETTES = ["res/graphics/field_menu/00.pal", "res/graphics/field_menu/01.pal", "res/graphics/field_menu/02.pal"]


def recolor(r, g, b):
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    if s > 0.18 or l > 0.93 or l < 0.02:
        return r, g, b
    saturation = 0.25 + 0.35 * (1 - abs(l - 0.45) / 0.55)
    light = min(0.9, l * 1.08 + 0.04)
    r, g, b = colorsys.hls_to_rgb(HUE, light, saturation)
    return round(r * 255), round(g * 255), round(b * 255)


def main():
    for path in PALETTES:
        text = subprocess.run(["git", "show", f"{ORIGINAL}:{path}"], cwd=ROOT, check=True, capture_output=True,
                              text=True).stdout
        lines = text.splitlines()
        for i in range(3, len(lines)):
            if (i - 3) % 16 == 0:
                continue  # each palette's color 0, the transparent one
            r, g, b = (int(v) for v in lines[i].split())
            lines[i] = "%d %d %d" % recolor(r, g, b)
        (ROOT / path).write_text("\n".join(lines) + "\n")
    print("ui recolor: done")


if __name__ == "__main__":
    main()
