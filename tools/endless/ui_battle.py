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


# The touch screen (360.pal, sub BG palettes 0-12; the standby ball, 381.png, reads palettes 0 and 1 as 256 colors).
# Black 2's red and black Poké Ball becomes Hoenn's: a sea teal top half over a sand cream bottom half, the dark
# band and the empty center the deep teal of the battle's message box. The buttons' black bodies take their own
# color (SAC amber, POKéMON green, FUITE blue) under their bright letters, and the move buttons' greys turn teal.
BACKDROP = (22, 70, 84)
OUTLINE = (14, 46, 58)
SEA = {2: (250, 250, 236), 3: (214, 232, 226), 4: (150, 190, 186), 5: (92, 140, 140), 6: (52, 98, 104),
       7: (120, 200, 196), 8: (30, 110, 120), 9: (88, 200, 204), 10: (66, 180, 188), 11: (54, 164, 176),
       12: (46, 148, 164), 13: (38, 132, 152), 14: (30, 116, 138), 15: (24, 100, 124)}
SAND = {2: (255, 252, 238), 3: (226, 216, 184), 4: (196, 184, 150), 5: (150, 138, 110), 6: (108, 98, 78),
        7: (170, 158, 126), 8: (30, 110, 120), 9: (88, 200, 204), 10: (252, 248, 230), 11: (246, 240, 216),
        12: (238, 230, 202), 13: (228, 218, 186), 14: (216, 204, 170), 15: (204, 190, 154)}
BUTTONS = {2: (232, 156, 32), 3: (60, 172, 84), 4: (48, 120, 210)}
DEEP_TEAL = {3: (40, 84, 96), 4: (34, 74, 86), 5: (28, 64, 76), 6: (22, 54, 66)}


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def touch_screen():
    path = "res/graphics/btlv/360.pal"
    lines = subprocess.run(["git", "show", f"{ORIGINAL}:{path}"], cwd=ROOT, check=True, capture_output=True,
                           text=True).stdout.splitlines()

    def put(row, index, rgb):
        lines[3 + row * 16 + index] = "{} {} {}".format(*rgb)

    def get(row, index):
        return tuple(int(v) for v in lines[3 + row * 16 + index].split())

    for row, ramp in ((0, SEA), (1, SAND)):
        put(row, 0, BACKDROP)
        put(row, 1, OUTLINE)
        for index, rgb in ramp.items():
            put(row, index, rgb)
    for row, base in BUTTONS.items():
        dark = mix(base, (0, 0, 0), 0.62)
        put(row, 0, mix(base, (0, 0, 0), 0.5))
        put(row, 1, mix(base, (0, 0, 0), 0.8))
        put(row, 2, (255, 252, 238))
        for k, index in enumerate((3, 4, 5, 6)):
            put(row, index, mix(dark, (0, 0, 0), k * 0.08))
        for index in range(7, 13):
            grey = get(row, index)[0]
            put(row, index, mix(mix(base, (0, 0, 0), 0.3), (255, 250, 236), (grey - 74) / (213 - 74)))
    for row in range(7, 13):
        for index, rgb in DEEP_TEAL.items():
            put(row, index, rgb)
        put(row, 0, (60, 100, 112))
    for row in (7, 8, 9):
        for index in range(8, 14):
            grey = get(row, index)[0]
            if grey in (213, 164, 123, 98, 74, 49):
                put(row, index, mix((30, 80, 92), (236, 246, 240), (grey - 49) / (213 - 49)))
    (ROOT / path).write_text("\n".join(lines) + "\n")


# --- the other battle touch screens: the bag, the party, the move buttons -------------------------------------------

def luminance(rgb):
    r, g, b = rgb
    return 0.3 * r + 0.59 * g + 0.11 * b


def hoennize(rgb, ball=False):
    """Black 2's reds become sea teal, its dark greys a deep teal (or, in the ball's lower half, sand)."""
    r, g, b = rgb
    lum = luminance(rgb)
    if r > g + 30 and r > b + 30 and g < 140:
        t = min(1.0, lum / 90)
        return mix((24, 96, 118), (96, 204, 206), t) if ball else mix((16, 60, 76), (60, 150, 160), t)
    if max(rgb) - min(rgb) < 24 and lum < 100:
        t = lum / 100
        return mix((150, 136, 100), (236, 226, 196), t) if ball else mix((12, 38, 48), (52, 104, 116), t)
    return rgb


def edit_palette(path, rows, ball_rows=()):
    lines = subprocess.run(["git", "show", f"{ORIGINAL}:{path}"], cwd=ROOT, check=True, capture_output=True,
                           text=True).stdout.splitlines()
    for row in rows:
        for index in range(16):
            n = 3 + row * 16 + index
            if n >= len(lines):
                continue
            rgb = tuple(int(v) for v in lines[n].split())
            lines[n] = "{} {} {}".format(*hoennize(rgb, row in ball_rows))
    (ROOT / path).write_text("\n".join(lines) + "\n")


def type_buttons():
    """The move buttons (463.pal: no move; 464-480.pal by type): their grey bodies take the type's color, deep enough
    for the white move names; Normal, whose ramp is grey, gets a warm tan."""
    edit_palette("res/graphics/btlv/463.pal", [0])
    for name in range(464, 481):
        path = f"res/graphics/btlv/{name}.pal"
        lines = subprocess.run(["git", "show", f"{ORIGINAL}:{path}"], cwd=ROOT, check=True, capture_output=True,
                               text=True).stdout.splitlines()
        base = tuple(int(v) for v in lines[3 + 8].split())
        if max(base) - min(base) < 24:
            base = (196, 176, 128)
        for index in range(1, 8):
            rgb = tuple(int(v) for v in lines[3 + index].split())
            if rgb == (0, 0, 0):
                continue
            t = (luminance(rgb) - 24) / 50
            lines[3 + index] = "{} {} {}".format(*mix(mix(base, (0, 0, 0), 0.62), mix(base, (0, 0, 0), 0.42), t))
        (ROOT / path).write_text("\n".join(lines) + "\n")


def other_screens():
    type_buttons()
    edit_palette("res/graphics/b_bag/02.pal", (0, 1, 2, 3), ball_rows=(0,))
    edit_palette("res/graphics/b_plist/20.pal", range(5), ball_rows=(3, 4))


def main():
    # The gauges (431.pal) are redrawn whole by ui_battle_gauge.py.
    message_box()
    # The touch screen (360.pal, the move buttons' palettes) is redrawn whole by ui_battle_touch.py.
    edit_palette("res/graphics/b_bag/02.pal", (0, 1, 2, 3), ball_rows=(0,))
    edit_palette("res/graphics/b_plist/20.pal", range(5), ball_rows=(3, 4))
    print("ui battle: done")


if __name__ == "__main__":
    main()
