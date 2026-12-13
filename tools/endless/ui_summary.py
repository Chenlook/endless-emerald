#!/usr/bin/env python3
"""Endless Emerald: the Pokémon summary's backgrounds tinted in Hoenn's sea colors (a first pass).

    python3 tools/endless/ui_summary.py

Black 2's summary (res/graphics/p_status/, ARCID_P_STATUS) is drawn in neutral greys. Every grey of its background
palettes (001.pal and 003.pal for Black 2's touch and top screens, 000.pal and 002.pal for White 2's) becomes a sea
tint of the same lightness: deep teal in the shadows, sea blue in the middle tones, a pale aqua near white. Pure white
stays white and the other colors (the HP bar's red, the moves' blues) stay, so the white text keeps its contrast. The
originals are read from git, so the script can be run again.
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = "6c0346f42"

STOPS = [(0.0, (14, 34, 52)), (0.18, (24, 62, 92)), (0.45, (60, 134, 166)), (0.75, (150, 210, 222)),
         (0.97, (236, 248, 244))]


def tint(rgb):
    r, g, b = rgb
    if max(rgb) - min(rgb) > 14 or (r, g, b) == (255, 255, 255):
        return rgb
    lum = (r + g + b) / (3 * 255)
    for (l0, c0), (l1, c1) in zip(STOPS, STOPS[1:]):
        if lum <= l1:
            t = (lum - l0) / (l1 - l0)
            return tuple(round(a + (b2 - a) * t) for a, b2 in zip(c0, c1))
    return STOPS[-1][1]


def main():
    for name in ("000.pal", "001.pal", "002.pal", "003.pal"):
        path = f"res/graphics/p_status/{name}"
        lines = subprocess.run(["git", "show", f"{ORIGINAL}:{path}"], cwd=ROOT, check=True, capture_output=True,
                               text=True).stdout.splitlines()
        for i in range(3, 3 + 256):
            if (i - 3) % 16 == 0:
                continue
            rgb = tuple(int(v) for v in lines[i].split())
            lines[i] = "{} {} {}".format(*tint(rgb))
        (ROOT / path).write_text("\n".join(lines) + "\n")
    print("ui summary: done")


if __name__ == "__main__":
    main()
