#!/usr/bin/env python3
"""Endless Emerald: the message windows in Hoenn's colors (a first step of the new interface).

    python3 tools/endless/ui_colors.py

Recolors the window frame archive's palettes (res/graphics/winframe/, ARCID_WINFRAME): the talk balloon's outline
(00.pal, its first palette: indices 1-3, from the edge inward) in Emerald's sea teal instead of Black 2's grey, and
the system windows (02.pal, the field's system message; 03.pal, the system frame) in deep teal blues, their white text
unchanged. The original colors are read from git, so the script can be run again.
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "res/graphics/winframe"
ORIGINAL = "6c0346f42"
EDITS = {
    "00.pal": {1: (44, 110, 128), 2: (110, 186, 196), 3: (186, 232, 230)},
    "02.pal": {1: (22, 60, 76), 2: (58, 122, 140), 3: (150, 206, 210)},
    "03.pal": {2: (156, 218, 214), 3: (38, 100, 120), 4: (14, 44, 58), 5: (24, 66, 84)},
}


def main():
    for name, colors in EDITS.items():
        text = subprocess.run(["git", "show", f"{ORIGINAL}:res/graphics/winframe/{name}"], cwd=ROOT, check=True,
                              capture_output=True, text=True).stdout
        lines = text.splitlines()
        for index, (r, g, b) in colors.items():
            lines[3 + index] = f"{r} {g} {b}"
        (FOLDER / name).write_text("\n".join(lines) + "\n")
    print("ui colors: done")


if __name__ == "__main__":
    main()
