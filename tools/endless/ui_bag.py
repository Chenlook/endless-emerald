#!/usr/bin/env python3
"""Endless Emerald: the bag's backgrounds redrawn after Emerald's bag screen, for the DS's two screens.

    python3 tools/endless/ui_bag.py

Emerald's bag sits on soft diagonal-free stripes (lavender and blue for Brendan, pink and rose for May) with a cream
list window framed in slate blue. Here (res/graphics/itemmenu/, ARCID_ITEMMENU):

- the touch screen (03.png and 05.nscr for Brendan, 00.png and 02.nscr for May, palettes 04.pal and 01.pal): the
  stripes, a soft round spotlight behind the bag on the left, a cream list panel on the right under the item tags,
  and the scroll bar's groove;
- the top screen (06.png, 07.nscr, palettes 0 for May and 1 for Brendan in 08.pal): the stripes, and a deep slate
  panel with a light rim under the item's name, icon and description (white text).

Each picture is drawn with palette indices, cut into 8x8 tiles (repeats and flips shared) and written with its screen.
The screens' headers come from git's originals, so the script can be run again.
"""
import io
import struct
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "res/graphics/itemmenu"
ORIGINAL = "6c0346f42"

# Index meanings shared by both screens; colors per gender.
STRIPE_A, STRIPE_B, BORDER_DARK, BORDER_MID, RIM, CREAM, CREAM_SHADE, SPOT_RING, SPOT, GROOVE, GROOVE_LIGHT, \
    SHADOW, TITLE = range(1, 14)
# The top screen's text (ITEM_MENU_TEXT_COLOR in bag_item_menu_display.c: letters 15, shadow 14 of this palette).
TEXT_SHADOW, TEXT = 14, 15

COLORS = {
    "male": {STRIPE_A: (180, 160, 244), STRIPE_B: (150, 172, 246), BORDER_DARK: (40, 60, 88),
             BORDER_MID: (70, 116, 160), RIM: (255, 236, 150), CREAM: (255, 252, 226), CREAM_SHADE: (248, 240, 206),
             SPOT_RING: (206, 214, 252), SPOT: (230, 234, 254), GROOVE: (64, 86, 128), GROOVE_LIGHT: (120, 140, 196),
             SHADOW: (124, 130, 206), TITLE: (226, 236, 255), TEXT_SHADOW: (200, 204, 214), TEXT: (56, 64, 80)},
    "female": {STRIPE_A: (244, 168, 182), STRIPE_B: (226, 140, 180), BORDER_DARK: (74, 44, 64),
               BORDER_MID: (160, 74, 112), RIM: (255, 236, 150), CREAM: (255, 252, 226),
               CREAM_SHADE: (248, 240, 206), SPOT_RING: (252, 210, 220), SPOT: (254, 232, 236),
               GROOVE: (120, 60, 90), GROOVE_LIGHT: (200, 120, 150), SHADOW: (200, 110, 150),
               TITLE: (255, 230, 236), TEXT_SHADOW: (214, 200, 206), TEXT: (80, 56, 64)},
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


def stripes(h=192, w=256):
    yy = np.mgrid[0:h, 0:w][0]
    return np.where((yy // 4) % 2 == 0, STRIPE_A, STRIPE_B).astype(np.uint8)


def frame(image, x, y, w, h, fill, radius=6, shadow=True):
    """A window: a soft drop shadow, a dark rim, a mid line, a light rim and the fill."""
    if shadow:
        image[y + 3:y + h + 3, x + 3:x + w + 3][rounded(w, h, radius)] = SHADOW
    region = image[y:y + h, x:x + w]
    region[rounded(w, h, radius)] = BORDER_DARK
    inner = np.zeros((h, w), bool)
    inner[1:h - 1, 1:w - 1] = rounded(w - 2, h - 2, radius - 1)
    region[inner] = BORDER_MID
    inner2 = np.zeros((h, w), bool)
    inner2[3:h - 3, 3:w - 3] = rounded(w - 6, h - 6, max(1, radius - 3))
    region[inner2] = RIM
    inner3 = np.zeros((h, w), bool)
    inner3[4:h - 4, 4:w - 4] = rounded(w - 8, h - 8, max(1, radius - 4))
    region[inner3] = fill
    return inner3


def touch_screen():
    image = stripes()
    # The spotlight behind the bag (the pocket sprites sit around x 56, y 96).
    yy, xx = np.mgrid[0:192, 0:256]
    d = np.sqrt(((xx - 54) / 1.0) ** 2 + ((yy - 94) / 0.82) ** 2)
    image[d <= 52] = SPOT_RING
    image[d <= 49] = SPOT
    # The list panel under the item tags, with a soft lower half.
    body = frame(image, 112, 4, 132, 160, CREAM, radius=7)
    region = image[4:164, 112:244]
    lower = np.zeros_like(body)
    lower[80:, :] = True
    region[body & lower] = CREAM_SHADE
    # The scroll bar's groove, right of the panel.
    image[14:154, 246:252] = BORDER_DARK
    image[15:153, 247:251] = GROOVE
    image[15:153, 247] = GROOVE_LIGHT
    return image


def top_screen():
    """The stripes (BG4, 07.nscr: only its top and bottom rows show)."""
    return stripes()


def info_card(free_space):
    """The item's card (BG5, 23.nscr, or 24.nscr in the free space pocket with a tab for the pocket's label): its
    name on a light band (window at x 56-200, y 40-64), the icon in a frame (x 104-152, y 60-92) and the description
    (x 16-248, y 96-152) in dark text on cream. Transparent outside, so the stripes show around it."""
    image = np.zeros((192, 256), np.uint8)
    if free_space:
        frame(image, 64, 2, 128, 34, TITLE, radius=6)
    body = frame(image, 6, 26, 244, 134, CREAM, radius=8)
    region = image[26:160, 6:250]
    band = np.zeros_like(body)
    band[:30, :] = True
    region[body & band] = TITLE
    region[30, 4:240][body[30, 4:240]] = SPOT_RING
    # The icon's frame.
    frame(image, 102, 58, 52, 36, SPOT, radius=5, shadow=False)
    # A dotted divider above the description.
    for x in range(20, 236, 4):
        image[96, x:x + 2] = SPOT_RING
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


def write_picture(image, png, screen_name):
    tiles = TileSet()
    screen = []
    for row in range(24):
        for col in range(32):
            screen.append(tiles.add(image[row * 8:row * 8 + 8, col * 8:col * 8 + 8]))
    count = len(tiles.tiles)
    rows = (count + 31) // 32
    sheet = np.zeros((rows * 8, 256), np.uint8)
    for i, tile in enumerate(tiles.tiles):
        r, c = divmod(i, 32)
        sheet[r * 8:r * 8 + 8, c * 8:c * 8 + 8] = tile
    original = Image.open(io.BytesIO(git_bytes(f"res/graphics/itemmenu/{png}")))
    out = Image.fromarray(sheet, "P")
    out.putpalette(original.getpalette())
    out.save(FOLDER / png, transparency=0)
    header = git_bytes(f"res/graphics/itemmenu/{screen_name}")
    total = (len(header) - 36) // 2
    (FOLDER / screen_name).write_bytes(header[:36] + struct.pack(f"<{total}H", *(screen + [0] * (total - 768))))
    return count


def write_shared(screens, images, png):
    """Several screens over one set of characters."""
    tiles = TileSet()
    for screen_name, image in zip(screens, images):
        screen = [tiles.add(image[r * 8:r * 8 + 8, c * 8:c * 8 + 8]) for r in range(24) for c in range(32)]
        header = git_bytes(f"res/graphics/itemmenu/{screen_name}")
        total = (len(header) - 36) // 2
        (FOLDER / screen_name).write_bytes(header[:36] + struct.pack(f"<{total}H", *(screen + [0] * (total - 768))))
    count = len(tiles.tiles)
    sheet = np.zeros((((count + 31) // 32) * 8, 256), np.uint8)
    for i, tile in enumerate(tiles.tiles):
        r, c = divmod(i, 32)
        sheet[r * 8:r * 8 + 8, c * 8:c * 8 + 8] = tile
    original = Image.open(io.BytesIO(git_bytes(f"res/graphics/itemmenu/{png}")))
    out = Image.fromarray(sheet, "P")
    out.putpalette(original.getpalette())
    out.save(FOLDER / png, transparency=0)
    return count


def write_palette(name, palettes):
    lines = git_bytes(f"res/graphics/itemmenu/{name}").decode().splitlines()
    for slot, gender in palettes.items():
        for index in range(1, 16):
            r, g, b = COLORS[gender].get(index, (0, 0, 0))
            lines[3 + slot * 16 + index] = f"{r} {g} {b}"
    (FOLDER / name).write_text("\n".join(lines) + "\n")


# Emerald's bag green (pokeemerald graphics/bag/bag_male.png), dark to light.
BAG_GREEN = [(8, 24, 8), (24, 49, 24), (32, 82, 41), (49, 106, 57), (57, 139, 74), (74, 164, 90), (82, 197, 106),
             (98, 222, 123), (115, 255, 139), (156, 255, 131), (214, 255, 200), (240, 255, 236)]


def to_green(rgb, hue_range):
    """A color of the bag's own hue becomes the green of the same lightness; other colors stay."""
    import colorsys
    r, g, b = (c / 255 for c in rgb)
    h, l, sat = colorsys.rgb_to_hls(r, g, b)
    low, high = hue_range
    inside = (low <= h * 360 <= high) if low <= high else (h * 360 >= low or h * 360 <= high)
    if sat < 0.35 or not inside:
        return rgb
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    ramp = [(0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 255 for c in BAG_GREEN]
    best = min(range(len(ramp)), key=lambda i: abs(ramp[i] - lum))
    return BAG_GREEN[best]


def recolor_bags():
    """The pocket sprites (Brendan's 16.pal, May's 12.pal): Black 2's blue and red bags turned into Emerald's green
    bag, the pockets' own accents (yellow, purple) kept."""
    for name, hues in (("16.pal", (185, 235)), ("12.pal", (330, 10))):
        lines = git_bytes(f"res/graphics/itemmenu/{name}").decode().splitlines()
        for i in range(3, 3 + 6 * 16):
            if (i - 3) % 16 == 0:
                continue
            rgb = tuple(int(v) for v in lines[i].split())
            lines[i] = "{} {} {}".format(*to_green(rgb, hues))
        (FOLDER / name).write_text("\n".join(lines) + "\n")


def main():
    recolor_bags()
    touch = touch_screen()
    counts = [write_picture(touch, "00.png", "02.nscr"), write_picture(touch, "03.png", "05.nscr"),
              write_picture(top_screen(), "06.png", "07.nscr")]
    counts += [write_shared(["23.nscr", "24.nscr"], [info_card(False), info_card(True)], "17.png")]
    write_palette("04.pal", {0: "male"})
    write_palette("01.pal", {0: "female"})
    write_palette("08.pal", {0: "female", 1: "male"})
    print("ui bag: tiles", counts)


if __name__ == "__main__":
    main()
