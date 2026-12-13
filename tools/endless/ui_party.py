#!/usr/bin/env python3
"""Endless Emerald: the party screen in the style of the battle's party list (ui_battle_party.py, after the validated
mockup combat_equipe.png): the Hoenn sea, cream plates with a colored rim, dark ink.

    python3 tools/endless/ui_party.py

In res/graphics/plist/ (ARCID_PLIST):

- the backgrounds (touch screen: 15.png and 20.nscr in palette row 10 of 06.pal; top screen: 14.png and 19.nscr in
  row 1 of 05.pal): the battle screen's sea in 15 colors (ui_battle_party.sea_background);
- the plates (12.png, 18.nscr: the first Pokémon's plate at (0, 1), the others' at (16, 2), the empty slot's at
  (0, 19), 16x6 tiles each): cream cards with a rim, a well under the Pokémon's icon and a shaded strip for the level
  and HP. The game colors a plate by its state with palettes 3 to 8 of 06.pal (normal, fainted, marked, selected,
  selected fainted, marked selected): teal, red, green, coral, deep coral and yellow-green rims. Indices 1-7 are the
  plate's (outline, rim, face, well, rim's shadow, face's shade, rim's light); 9-15 (HP, gender) stay. The empty slot
  is in row 9.
- the plates' text (00.pal, row 13 of the screen): dark ink, blue and red for the sexes.
"""
import io
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ui_battle_party  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "res/graphics/plist"
ORIGINAL = "6c0346f42"

OUTLINE, RIM, FACE, WELL, RIM_DARK, SHADE, RIM_LIGHT = range(1, 8)
EMPTY_FILL, EMPTY_LINE = 1, 2
EMPTY_ROW = 9
TOUCH_SEA_ROW, TOP_SEA_ROW = 10, 1
EMPTY_COLORS = [(214, 232, 230), (150, 196, 200)]
CREAM, CREAM_2, WELL_C = (255, 252, 238), (244, 232, 204), (236, 222, 190)


def state(rim, rim_l, rim_d, face=CREAM, shade=CREAM_2, well=WELL_C):
    return [(34, 52, 60), rim, face, well, rim_d, shade, rim_l]

STATES = {
    3: state((52, 150, 166), (160, 214, 222), (30, 96, 110)),
    4: state((216, 76, 70), (246, 170, 160), (140, 40, 36), (252, 232, 226), (240, 206, 198), (236, 196, 188)),
    5: state((84, 176, 92), (176, 226, 150), (44, 118, 58)),
    6: state((232, 110, 70), (252, 186, 150), (160, 56, 30), (255, 240, 226), (250, 218, 196), (246, 206, 180)),
    7: state((210, 70, 60), (246, 160, 146), (130, 34, 30), (255, 226, 218), (244, 196, 186), (238, 186, 176)),
    8: state((150, 190, 48), (210, 236, 140), (96, 130, 20)),
}
TEXT = {1: (52, 56, 64), 2: (214, 204, 180), 3: (216, 64, 72), 4: (244, 186, 186), 5: (40, 96, 200),
        6: (176, 200, 240)}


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
    """One plate, 128x48: the card (x 2-125, y 2-45) with a 3-pixel rim, its info strip from y 31, the icon's well at
    (24, 17)."""
    image = np.zeros((48, 128), np.uint8)
    x0, y0, w, h = 2, 2, 124, 44
    yy, xx = np.mgrid[0:h, 0:w]
    region = image[y0:y0 + h, x0:x0 + w]
    region[rounded(w, h, 8)] = OUTLINE
    ring = np.zeros((h, w), bool)
    ring[1:h - 1, 1:w - 1] = rounded(w - 2, h - 2, 7)
    region[ring] = RIM_DARK
    upper = np.zeros((h, w), bool)
    upper[1:h - 2, 1:w - 1] = rounded(w - 2, h - 3, 7)
    region[upper] = RIM
    region[upper & (yy == 1) & (xx > 6) & (xx < w - 7)] = RIM_LIGHT
    face = np.zeros((h, w), bool)
    face[4:h - 4, 4:w - 4] = rounded(w - 8, h - 8, 5)
    region[face] = FACE
    region[face & (yy >= 29)] = SHADE
    region[face & (yy == 28) & (xx > 8) & (xx < w - 9)] = WELL
    # The well under the icon.
    dist = np.sqrt((xx + x0 - 24) ** 2 + (yy + y0 - 17) ** 2)
    region[face & (dist <= 12)] = WELL
    region[face & (dist <= 12) & (yy + y0 < 12)] = SHADE
    return image


def empty_plate():
    image = np.zeros((48, 128), np.uint8)
    x0, y0, w, h = 2, 2, 124, 44
    outer = rounded(w, h, 8)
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


def sea_background(png, screen_name, row):
    """The battle screen's sea in one palette row; returns its 15 colors and the number of tiles."""
    sea, colors = ui_battle_party.sea_background()
    lookup = {c: i + 1 for i, c in enumerate(colors)}
    a = np.zeros((192, 256), np.uint8)
    px = sea.load()
    for y in range(192):
        for x in range(256):
            a[y, x] = lookup[px[x, y]]
    tiles = TileSet()
    screen = [0] * 1024
    for ty in range(24):
        for tx in range(32):
            screen[ty * 32 + tx] = tiles.add(a[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8]) | row << 12
    write_screen(screen_name, screen)
    return colors, tiles.save(png)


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
    stamp(empty_plate(), 0, 19, EMPTY_ROW)
    write_screen("18.nscr", screen)
    return tiles.save("12.png")


def palettes(touch_sea, top_sea):
    def put(lines, row, index, rgb):
        lines[3 + row * 16 + index] = "{} {} {}".format(*rgb)

    lines = git_bytes("res/graphics/plist/06.pal").decode().splitlines()
    for index, rgb in enumerate(touch_sea, 1):
        put(lines, TOUCH_SEA_ROW, index, rgb)
    for index, rgb in enumerate(EMPTY_COLORS, 1):
        put(lines, EMPTY_ROW, index, rgb)
    for palette, colors in STATES.items():
        for index, rgb in enumerate(colors, 1):
            put(lines, palette, index, rgb)
    (FOLDER / "06.pal").write_text("\n".join(lines) + "\n")
    lines = git_bytes("res/graphics/plist/05.pal").decode().splitlines()
    for index, rgb in enumerate(top_sea, 1):
        put(lines, TOP_SEA_ROW, index, rgb)
    (FOLDER / "05.pal").write_text("\n".join(lines) + "\n")
    lines = git_bytes("res/graphics/plist/00.pal").decode().splitlines()
    for index, rgb in TEXT.items():
        put(lines, 0, index, rgb)
    (FOLDER / "00.pal").write_text("\n".join(lines) + "\n")


def main():
    touch_sea, touch_count = sea_background("15.png", "20.nscr", TOUCH_SEA_ROW)
    top_sea, top_count = sea_background("14.png", "19.nscr", TOP_SEA_ROW)
    counts = [touch_count, top_count, plates()]
    palettes(touch_sea, top_sea)
    print("ui party: tiles", counts)


if __name__ == "__main__":
    main()
