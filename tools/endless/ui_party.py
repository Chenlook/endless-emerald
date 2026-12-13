#!/usr/bin/env python3
"""Endless Emerald: the party screen redrawn after Emerald's (khaki stripes, rounded blue slots, orange when selected).

    python3 tools/endless/ui_party.py

In res/graphics/plist/ (ARCID_PLIST):

- the backgrounds (touch screen: 15.png and 20.nscr; top screen: 14.png and 19.nscr; palette 0 of 06.pal and 05.pal):
  Emerald's soft khaki stripes instead of Black 2's dark grid;
- the plates (12.png, 18.nscr: the first Pokémon's plate at (0, 1), the others' at (16, 2), the empty slot's at
  (0, 19), 16x6 tiles each): rounded slots with a glossy top, a round badge under the Pokémon's icon and a darker strip
  for the level and HP, instead of Black 2's slanted plates. The game colors a plate by its state with palettes 3 to 8
  of 06.pal (normal, fainted, marked, selected, selected fainted, marked selected), recolored here to Emerald's blue,
  red, green, orange, red-orange and yellow-green. Indices 1-7 are the plate's (outline, rim, white, badge, dark, mid,
  light); 9-15 (HP, gender) stay.
"""
import io
import struct
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "res/graphics/plist"
ORIGINAL = "6c0346f42"

OUTLINE, RIM, WHITE, BADGE, DARK, MID, LIGHT = range(1, 8)
STRIPE_A, STRIPE_B, EMPTY_FILL, EMPTY_LINE = 5, 6, 7, 8

BACKGROUND = {STRIPE_A: (214, 220, 152), STRIPE_B: (200, 208, 134), EMPTY_FILL: (186, 194, 122),
              EMPTY_LINE: (150, 158, 96)}

STATES = {
    3: [(24, 48, 88), (180, 226, 246), (255, 255, 255), (150, 206, 230), (36, 96, 150), (57, 140, 214),
        (96, 172, 232)],
    4: [(88, 24, 32), (255, 206, 200), (255, 255, 255), (255, 170, 160), (150, 50, 46), (206, 84, 76),
        (236, 128, 118)],
    5: [(24, 72, 56), (200, 246, 222), (255, 255, 255), (150, 216, 192), (40, 120, 96), (57, 158, 126),
        (96, 192, 160)],
    6: [(110, 40, 0), (255, 236, 170), (255, 255, 255), (255, 214, 120), (196, 78, 16), (238, 122, 44),
        (255, 164, 72)],
    7: [(110, 24, 24), (255, 220, 200), (255, 255, 255), (255, 186, 160), (186, 58, 40), (232, 98, 68),
        (255, 140, 110)],
    8: [(60, 80, 10), (240, 255, 190), (255, 255, 255), (220, 240, 140), (106, 146, 28), (146, 190, 48),
        (186, 220, 90)],
}


def git_bytes(path):
    return subprocess.run(["git", "show", f"{ORIGINAL}:{path}"], cwd=ROOT, check=True, capture_output=True).stdout


def rounded(w, h, radius):
    yy, xx = np.mgrid[0:h, 0:w]
    inside = np.ones((h, w), bool)
    for cx, cy in ((radius, radius), (w - 1 - radius, radius), (radius, h - 1 - radius),
                   (w - 1 - radius, h - 1 - radius)):
        corner = ((xx < radius) if cx == radius else (xx > w - 1 - radius)) & \
                 ((yy < radius) if cy == radius else (yy > h - 1 - radius))
        inside &= ~(corner & ((xx - cx) ** 2 + (yy - cy) ** 2 > radius * radius + radius * 0.6))
    return inside


def plate():
    """One plate, 128x48: the slot (x 2-125, y 2-45), its info strip from y 32, the icon's badge at (24, 16)."""
    image = np.zeros((48, 128), np.uint8)
    x0, y0, w, h = 2, 2, 124, 44
    outer = rounded(w, h, 6)
    region = image[y0:y0 + h, x0:x0 + w]
    region[outer] = OUTLINE
    body = np.zeros_like(outer)
    body[1:h - 1, 1:w - 1] = rounded(w - 2, h - 2, 5)
    region[body] = MID
    yy, xx = np.mgrid[0:h, 0:w]
    region[body & (yy <= 9)] = LIGHT
    region[body & (yy == 1)] = RIM
    region[body & (xx == 1) & (yy < 30)] = RIM
    region[body & (yy >= 30)] = DARK
    region[body & (yy == 30)] = OUTLINE
    # The badge under the icon.
    dist = np.sqrt((xx + x0 - 24) ** 2 + (yy + y0 - 17) ** 2)
    region[body & (dist <= 13)] = WHITE
    region[body & (dist <= 12)] = BADGE
    region[body & (dist <= 12) & (yy + y0 > 17)] = LIGHT
    region[body & (dist <= 12) & (yy + y0 == 17)] = WHITE
    return image


def empty_plate():
    image = np.zeros((48, 128), np.uint8)
    x0, y0, w, h = 2, 2, 124, 44
    outer = rounded(w, h, 6)
    region = image[y0:y0 + h, x0:x0 + w]
    region[outer] = EMPTY_LINE
    body = np.zeros_like(outer)
    body[1:h - 1, 1:w - 1] = rounded(w - 2, h - 2, 5)
    region[body] = EMPTY_FILL
    return image


class TileSet:
    def __init__(self):
        self.tiles = [np.zeros((8, 8), np.uint8)]
        self.index = {self.tiles[0].tobytes(): 0}

    def add(self, tile):
        for hf, vf, form in ((0, 0, tile), (1, 0, tile[:, ::-1]), (0, 1, tile[::-1]), (1, 1, tile[::-1, ::-1])):
            found = self.index.get(form.tobytes())
            if found is not None:
                return found | hf << 10 | vf << 11
        number = len(self.tiles)
        self.tiles.append(tile.copy())
        self.index[tile.tobytes()] = number
        return number

    def save(self, png):
        count = len(self.tiles)
        sheet = np.zeros((max(1, (count + 31) // 32) * 8, 256), np.uint8)
        for i, tile in enumerate(self.tiles):
            r, c = divmod(i, 32)
            sheet[r * 8:r * 8 + 8, c * 8:c * 8 + 8] = tile
        original = Image.open(io.BytesIO(git_bytes(f"res/graphics/plist/{png}")))
        out = Image.fromarray(sheet, "P")
        out.putpalette(original.getpalette())
        out.save(FOLDER / png, transparency=0)
        return count


def write_screen(name, screen):
    header = git_bytes(f"res/graphics/plist/{name}")
    total = (len(header) - 36) // 2
    (FOLDER / name).write_bytes(header[:36] + struct.pack(f"<{total}H", *screen))


def stripes_background(png, screen_name):
    tiles = TileSet()
    a = np.full((8, 8), STRIPE_A, np.uint8)
    a[4:] = STRIPE_B
    number = tiles.add(a)
    write_screen(screen_name, [number] * 1024)
    return tiles.save(png)


def plates():
    tiles = TileSet()
    screen = [0] * 1024

    def stamp(image, x, y, palette):
        for r in range(6):
            for c in range(16):
                found = tiles.add(image[r * 8:r * 8 + 8, c * 8:c * 8 + 8])
                screen[(y + r) * 32 + x + c] = found | palette << 12

    stamp(plate(), 0, 1, 3)
    stamp(plate(), 16, 2, 3)
    stamp(empty_plate(), 0, 19, 0)
    write_screen("18.nscr", screen)
    return tiles.save("12.png")


def palettes():
    for name, with_states in (("06.pal", True), ("05.pal", False)):
        lines = git_bytes(f"res/graphics/plist/{name}").decode().splitlines()
        for index, rgb in BACKGROUND.items():
            lines[3 + index] = "{} {} {}".format(*rgb)
        if with_states:
            for palette, colors in STATES.items():
                for index, rgb in enumerate(colors, 1):
                    lines[3 + palette * 16 + index] = "{} {} {}".format(*rgb)
        (FOLDER / name).write_text("\n".join(lines) + "\n")


def main():
    counts = [stripes_background("15.png", "20.nscr"), stripes_background("14.png", "19.nscr"), plates()]
    palettes()
    print("ui party: tiles", counts)


if __name__ == "__main__":
    main()
