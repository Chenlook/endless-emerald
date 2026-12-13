#!/usr/bin/env python3
"""Endless Emerald: the touch screen's shared bars in Hoenn's teal instead of Black 2's black.

    python3 tools/endless/ui_bars.py

Two bars frame almost every touch screen: the status bar at the top (res/graphics/infowin/00.pal: the clock and the
IR, online and wireless lights) and the bottom bar under the return button (res/graphics/app_menu_common/027.pal, the
bar's background, a gradient of greys that every app loads). Their greys become teal blues of the same lightness,
so the bag, the party, the Pokédex and the field menu share the new look; the buttons themselves (019.pal) keep their
colors. The originals are read from git, so the script can be run again.
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = "6c0346f42"

DARK = (14, 46, 58)
LIGHT = (64, 140, 158)

INFOWIN = {1: (30, 84, 102), 2: (156, 210, 214), 4: (112, 172, 184), 6: (112, 172, 184), 8: (112, 172, 184),
           10: (112, 172, 184), 12: (112, 172, 184), 14: (72, 148, 164), 15: (20, 60, 74)}


def teal(grey, top=98):
    t = min(1.0, grey / top)
    return tuple(round(d + (l - d) * t) for d, l in zip(DARK, LIGHT))


def edit(path, change):
    text = subprocess.run(["git", "show", f"{ORIGINAL}:{path}"], cwd=ROOT, check=True, capture_output=True,
                          text=True).stdout
    lines = text.splitlines()
    change(lines)
    (ROOT / path).write_text("\n".join(lines) + "\n")


def bottom_bar(lines):
    for index in range(1, 16):
        r, g, b = (int(v) for v in lines[3 + index].split())
        lines[3 + index] = "{} {} {}".format(*teal(r))


def status_bar(lines):
    for index, rgb in INFOWIN.items():
        lines[3 + index] = "{} {} {}".format(*rgb)


def main():
    edit("res/graphics/app_menu_common/027.pal", bottom_bar)
    edit("res/graphics/infowin/00.pal", status_bar)
    print("ui bars: done")


if __name__ == "__main__":
    main()
