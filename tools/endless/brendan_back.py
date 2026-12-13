#!/usr/bin/env python3
"""Endless Emerald: the player's back in battle becomes Brice (Emerald's Brendan) instead of Black 2's Nate.

    python3 tools/endless/brendan_back.py

The back sprite (res/trainers/sprites/back/pkmn_trainer_nate: sheet.png in pieces for the throw, normal.pal) keeps
Nate's poses, which match Brendan's from behind, and is repainted with Brendan's look (graphics/trainers/back_pics/
brendan.png in pokeemerald): his spiky hair becomes Brendan's white spiked hat, the red visor his green bandana, the
hair under it black, the blue jacket his navy top and the grey trousers his dark shorts. The band is found column by
column (index 13), so the hat is what lies above it and the black hair what hangs under it. The original is read from
git, so the script can be run again.
"""
import io
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = "6c0346f42"
DIR = "res/trainers/sprites/back/pkmn_trainer_nate"

HAIR = (14, 15)
HAIR_DARK = 6
BAND = 13
# Brendan's colors by index (the hat takes 2, white, and 7, which only marked a few jacket highlights)
COLORS = {
    2: (250, 252, 255), 7: (196, 206, 226),             # the hat: white, its shade
    6: (60, 60, 70), 10: (28, 30, 38),                   # black hair (and the jacket's darkest)
    8: (66, 74, 128), 9: (44, 50, 94),                   # the navy top
    13: (92, 180, 84),                                   # the green bandana
    3: (112, 116, 128), 4: (84, 88, 100), 5: (60, 64, 74),  # dark shorts
}


def main():
    data = subprocess.run(["git", "show", f"{ORIGINAL}:{DIR}/sheet.png"], cwd=ROOT, check=True,
                          capture_output=True).stdout
    sheet = Image.open(io.BytesIO(data))
    px = sheet.load()
    w, h = sheet.size
    band = {}
    for x in range(w):
        ys = [y for y in range(h) if px[x, y] == BAND]
        if ys:
            band[x] = (min(ys), max(ys))
    hat = {(x, y) for x in range(w) for y in range(h)}
    original = sheet.copy().load()

    def near_band(x):
        for d in sorted(range(-14, 15), key=abs):
            if x + d in band:
                return band[x + d]
        return None

    for y in range(h):
        for x in range(w):
            v = original[x, y]
            nb = near_band(x)
            if v == 0 or nb is None:
                continue
            top, bottom = nb
            if y < top and v in (1, 6, 9, 10, 14, 15):
                inside = all(0 <= x + dx < w and 0 <= y + dy < h and original[x + dx, y + dy] != 0
                             for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                if not inside:
                    px[x, y] = 1
                elif y >= top - 2:
                    px[x, y] = BAND
                elif v == 14 or y >= top - 4:
                    px[x, y] = 7
                else:
                    px[x, y] = 2
            elif top <= y <= bottom + 16 and v in HAIR + (HAIR_DARK,):
                px[x, y] = {15: 6, 14: 10, HAIR_DARK: 10}[v]
    sheet.save(ROOT / DIR / "sheet.png")
    lines = subprocess.run(["git", "show", f"{ORIGINAL}:{DIR}/normal.pal"], cwd=ROOT, check=True, capture_output=True,
                           text=True).stdout.splitlines()
    for index, rgb in COLORS.items():
        lines[3 + index] = "{} {} {}".format(*rgb)
    (ROOT / DIR / "normal.pal").write_text("\n".join(lines) + "\n")
    print("brendan back: done")


if __name__ == "__main__":
    main()
