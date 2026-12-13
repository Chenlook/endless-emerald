#!/usr/bin/env python3
"""Endless Emerald: the field menu (X) redrawn in Hoenn's colors, bright like Emerald's windows but new.

    python3 tools/endless/ui_menu.py

Redraws the field menu archive's background (res/graphics/field_menu/, ARCID_FIELD_MENU): the characters 03.png,
shared by the backdrop (BG7, screen 16.nscr: a teal band at the top and bottom, a pale sea pattern of soft diagonal
waves between them) and the buttons (BG5, screens 18 to 20 for menus of four, five and six items: cream cards with
a rounded two-tone teal border and a round well where the item's icon sits). Palettes 0 (backdrop), 1 (cards) and 13
(the item names, now dark on cream) are written to both versions' files (01.pal for Black 2, 00.pal for White 2).
Screen 17 and the characters 04.png belong to another backdrop and are left alone. The characters and screens are
built from git's originals and the palettes edited in place (after `ui_recolor.py`), so the script can be run again.
"""
import io
import struct
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "res/graphics/field_menu"
ORIGINAL = "6c0346f42"

# Palette 0: the backdrop. 0 transparent.
BACKDROP = {1: (44, 110, 128), 2: (34, 92, 110), 3: (110, 186, 196), 4: (206, 238, 234), 5: (190, 228, 226),
            6: (226, 246, 242), 7: (160, 210, 212)}
# Palette 1: the cards.
CARD = {1: (34, 92, 110), 2: (64, 140, 158), 3: (186, 232, 230), 4: (252, 252, 244), 5: (236, 242, 232),
        6: (214, 240, 236), 7: (150, 206, 210), 8: (120, 176, 184), 9: (238, 120, 96)}
# Palette 13: the item names (1 letters, 2 shadow).
TEXT = {1: (48, 64, 72), 2: (200, 214, 212), 3: (48, 64, 72), 4: (200, 214, 212)}


def git_bytes(path):
    return subprocess.run(["git", "show", f"{ORIGINAL}:{path}"], cwd=ROOT, check=True, capture_output=True).stdout


def backdrop_tiles():
    """The band, its edge and a 16x16 pattern of soft diagonal waves (four tiles, seamless)."""
    band = np.full((8, 8), 1, np.uint8)
    band[7] = 1
    edge = np.full((8, 8), 4, np.uint8)
    edge[0:4] = 1
    edge[4] = 3
    edge[5] = 7
    pattern = np.full((16, 16), 4, np.uint8)
    for y in range(16):
        for x in range(16):
            d = (x + y) % 16
            if d in (0, 1):
                pattern[y, x] = 5
            elif d == 2:
                pattern[y, x] = 6
    return band, edge, [pattern[0:8, 0:8], pattern[0:8, 8:16], pattern[8:16, 0:8], pattern[8:16, 8:16]]


def rounded(mask_w, mask_h, radius):
    yy, xx = np.mgrid[0:mask_h, 0:mask_w]
    inside = np.ones((mask_h, mask_w), bool)
    for cx, cy, sx, sy in ((radius, radius, xx < radius, yy < radius),
                           (mask_w - 1 - radius, radius, xx > mask_w - 1 - radius, yy < radius),
                           (radius, mask_h - 1 - radius, xx < radius, yy > mask_h - 1 - radius),
                           (mask_w - 1 - radius, mask_h - 1 - radius, xx > mask_w - 1 - radius,
                            yy > mask_h - 1 - radius)):
        corner = sx & sy
        inside &= ~(corner & ((xx - cx) ** 2 + (yy - cy) ** 2 > radius * radius + radius * 0.6))
    return inside


CARD_X, CARD_Y, CARD_W, CARD_H = 10, 1, 116, 38
WELL_X, WELL_Y, WELL_R = 20, 20, 17.5


def card_mask():
    """The card and its round icon well, in the slot's 128x48 (the well juts out on the left)."""
    mask = np.zeros((48, 128), bool)
    mask[CARD_Y:CARD_Y + CARD_H, CARD_X:CARD_X + CARD_W] = rounded(CARD_W, CARD_H, 6)
    yy, xx = np.mgrid[0:48, 0:128]
    dist = np.sqrt((xx - WELL_X) ** 2 + (yy - WELL_Y) ** 2)
    return mask, dist


def card():
    """One slot, 128x48: the card on rows 0-4 (y 24-64 on screen), a gap row under it. The game draws the item's
    icon centered at x 20, y 44, in the round well."""
    slot = np.zeros((48, 128), np.uint8)
    x0, y0, w, h = CARD_X, CARD_Y, CARD_W, CARD_H
    outer = rounded(w, h, 6)
    ring1 = rounded(w - 4, h - 4, 4)
    ring2 = rounded(w - 6, h - 6, 3)
    region = slot[y0:y0 + h, x0:x0 + w]
    region[outer] = 1
    inner = np.zeros_like(outer)
    inner[2:h - 2, 2:w - 2] = ring1
    region[inner] = 3
    body = np.zeros_like(outer)
    body[3:h - 3, 3:w - 3] = ring2
    region[body] = 4
    # A soft lower half on the body, and the darker teal on the lower border, for depth.
    for y in range(h // 2 + 6, h - 3):
        row = region[y]
        row[row == 4] = 5
    region[h - 2:h][outer[h - 2:h]] = 2
    # A thin accent line under the name, ending in a small coral dot.
    slot[30, 48:112] = 7
    slot[29:32, 112:115] = 9
    slot[29, 112] = slot[29, 114] = slot[31, 112] = slot[31, 114] = slot[30, 111]
    # The round well, over the card's left edge.
    _, dist = card_mask()
    yy, _ = np.mgrid[0:48, 0:128]
    slot[dist <= WELL_R] = 1
    slot[dist <= WELL_R - 2] = 3
    slot[dist <= WELL_R - 3] = 6
    slot[(dist <= WELL_R - 3) & (yy > WELL_Y + 7)] = 7
    slot[(dist <= WELL_R - 3) & (yy > WELL_Y + 7) & (dist <= WELL_R - 4)] = 3
    return slot


def cursor():
    """The cursor (characters 15.png, cells 31.ncer: a 128x40 frame in nine pieces around the slot's center): a
    pulsing ring hugging the card and its well, see-through inside. Index 1 and 15 are the colors the game pulses."""
    mask, dist = card_mask()
    mask = mask | (dist <= WELL_R)
    def grow(m, steps):
        for _ in range(steps):
            g = m.copy()
            g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
            m = g
        return m
    def shrink(m, steps):
        return ~grow(~m, steps)
    image = np.zeros((48, 128), np.uint8)
    image[grow(mask, 1) & ~shrink(mask, 2)] = 1
    image[shrink(mask, 2) & ~shrink(mask, 3)] = 15
    return image[0:40]


# The cursor's pieces: (x, y, width, height, first character), x and y from the frame's top left.
CURSOR_PIECES = [(64, 0, 16, 32, 0), (64, 32, 16, 8, 8), (0, 0, 64, 32, 10), (0, 32, 32, 8, 42), (32, 32, 32, 8, 46),
                 (112, 0, 16, 32, 50), (112, 32, 16, 8, 58), (80, 0, 32, 32, 60), (80, 32, 32, 8, 76)]


def write_cursor():
    image = cursor()
    original = Image.open(io.BytesIO(git_bytes("res/graphics/field_menu/15.png")))
    sheet = np.zeros((160, 32), np.uint8)
    for x, y, w, h, first in CURSOR_PIECES:
        n = first
        for ty in range(h // 8):
            for tx in range(w // 8):
                r, c = divmod(n, 4)
                sheet[r * 8:r * 8 + 8, c * 8:c * 8 + 8] = image[y + ty * 8:y + ty * 8 + 8, x + tx * 8:x + tx * 8 + 8]
                n += 1
    out = Image.fromarray(sheet, "P")
    out.putpalette(original.getpalette())
    out.save(FOLDER / "15.png", transparency=0)


def tiles_of(image):
    rows, cols = image.shape[0] // 8, image.shape[1] // 8
    return [[image[r * 8:r * 8 + 8, c * 8:c * 8 + 8] for c in range(cols)] for r in range(rows)]


class TileSet:
    def __init__(self):
        self.tiles = [np.zeros((8, 8), np.uint8)]
        self.index = {self.tiles[0].tobytes(): (0, 0, 0)}

    def add(self, tile):
        for hf, vf, form in ((0, 0, tile), (1, 0, tile[:, ::-1]), (0, 1, tile[::-1]), (1, 1, tile[::-1, ::-1])):
            found = self.index.get(form.tobytes())
            if found is not None:
                return found[0], hf, vf
        number = len(self.tiles)
        self.tiles.append(tile.copy())
        self.index[tile.tobytes()] = (number, 0, 0)
        return number, 0, 0


def entry(found, palette):
    number, hf, vf = found
    return number | hf << 10 | vf << 11 | palette << 12


def write_screen(name, entries):
    original = git_bytes(f"res/graphics/field_menu/{name}")
    count = (len(original) - 36) // 2
    entries = entries + [0] * (count - len(entries))
    (FOLDER / name).write_bytes(original[:36] + struct.pack(f"<{count}H", *entries))


def main():
    tileset = TileSet()
    band, edge, pattern = backdrop_tiles()
    band_t = tileset.add(band)
    edge_t = tileset.add(edge)
    pattern_t = [tileset.add(t) for t in pattern]
    backdrop = []
    for row in range(24):
        for col in range(32):
            if row < 2 or row > 20:
                found = band_t
            elif row == 2:
                found = edge_t
            elif row == 20:
                found = (edge_t[0], 0, 1)
            else:
                found = pattern_t[(row % 2) * 2 + col % 2]
            backdrop.append(entry(found, 0))
    write_screen("16.nscr", backdrop)

    slot_tiles = [[tileset.add(t) for t in row] for row in tiles_of(card())]
    for name in ("18.nscr", "19.nscr", "20.nscr"):
        original = git_bytes(f"res/graphics/field_menu/{name}")
        old = struct.unpack(f"<{(len(original) - 36) // 2}H", original[36:])
        screen = [0] * len(old)
        for row in range(4):
            for column in range(2):
                top, left = 3 + row * 6, column * 16
                if top + 1 >= 32 or (old[(top + 1) * 32 + left + 1] & 0x3ff) == 0:
                    continue
                for r in range(6):
                    for c in range(16):
                        screen[(top + r) * 32 + left + c] = entry(slot_tiles[r][c], 1)
        write_screen(name, screen)

    count = len(tileset.tiles)
    assert count <= 120, count
    sheet = np.zeros((32, 240), np.uint8)
    for i, tile in enumerate(tileset.tiles):
        r, c = divmod(i, 30)
        sheet[r * 8:r * 8 + 8, c * 8:c * 8 + 8] = tile
    original = Image.open(io.BytesIO(git_bytes("res/graphics/field_menu/03.png")))
    out = Image.fromarray(sheet, "P")
    out.putpalette(original.getpalette())
    out.save(FOLDER / "03.png", transparency=0)

    for pal in ("00.pal", "01.pal"):
        lines = (FOLDER / pal).read_text().splitlines()
        for palette, colors in ((0, BACKDROP), (1, CARD), (13, TEXT)):
            for index in range(1, 16):
                r, g, b = colors.get(index, (0, 0, 0))
                lines[3 + palette * 16 + index] = f"{r} {g} {b}"
        (FOLDER / pal).write_text("\n".join(lines) + "\n")
    write_cursor()
    print(f"ui menu: {count} tiles")


if __name__ == "__main__":
    main()
