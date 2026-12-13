#!/usr/bin/env python3
"""Endless Emerald: the battle's HP boxes, redrawn new in Emerald's spirit.

    python3 tools/endless/ui_battle_gauge.py

Black 2's gauges are dark slanted bars with the name floating above them. Emerald's are cream boxes with a dark rim,
the name, gender and level written in dark ink inside, an HP tag and a bar with a dark empty part. This script
redraws them that way, at the DS's resolution:

- 435.png (the opponent's box) and 438.png (the player's, with the EXP tab), both 128x32 in two 64x32 cells (436 and
  439.ncer). The game writes the name, gender and level into fixed tiles of the box at run time
  (view_gauge.c), so those tiles are left to the code: it fills them with the box's cream, its top rim and the ink.
- 434.png, the pieces the game copies into the bars: HP pieces in green, yellow and red (0 to 8 dots), the caught
  mark, the gender marks (with the box behind them), the EXP pieces (with the EXP tab around them), the digits, the
  blank tile and the lost-HP pieces.
- 447.png (the HP bar's caps), 453.png (the EXP tab's caps), 456.png (the HP numbers' slash).
- 431.pal (and White 2's 430.pal): the colors, the same in its three palettes except the HP fill of each.

Indices: 0 clear, 1 the bars' dark empty part, 2 the rim, 3 cream, 4 the cream's shade, 5/6 the HP fill (light,
dark; per palette), 7/8 red, 9/10 yellow, 11/12 the EXP blue, 13 ink, 14 the ink's shadow, 15 Hoenn teal (the HP
tag). The originals are read from git, so the script can be run again.
"""
import io
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = "6c0346f42"
BTLV = "res/graphics/btlv"

CLEAR, EMPTY, RIM, CREAM, SHADE, HP_L, HP_D, RED_L, RED_D, YEL_L, YEL_D, EXP_L, EXP_D, INK, INK_SH, TEAL = range(16)

COMMON = {
    1: (72, 92, 90), 2: (44, 52, 60), 3: (250, 246, 226), 4: (218, 210, 176),
    7: (248, 88, 56), 8: (176, 56, 48), 9: (248, 216, 64), 10: (200, 152, 16),
    11: (80, 200, 248), 12: (32, 128, 208), 13: (56, 62, 72), 14: (214, 206, 178), 15: (44, 150, 142),
}
# The HP fill of each palette: green, then the two palettes the pinch flash and the low HP use.
FILL = [((112, 240, 152), (56, 184, 104)), ((248, 216, 64), (200, 152, 16)), ((248, 88, 56), (176, 56, 48))]


def original_png(name):
    data = subprocess.run(["git", "show", f"{ORIGINAL}:{BTLV}/{name}.png"], cwd=ROOT, check=True,
                          capture_output=True).stdout
    return Image.open(io.BytesIO(data))


def palette_rows():
    rows = []
    for light, dark in FILL:
        row = [(0, 172, 139)] + [COMMON.get(i, (0, 0, 0)) for i in range(1, 16)]
        row[HP_L], row[HP_D] = light, dark
        rows.append(row)
    return rows


def write_palette(name):
    path = f"{BTLV}/{name}.pal"
    lines = subprocess.run(["git", "show", f"{ORIGINAL}:{path}"], cwd=ROOT, check=True, capture_output=True,
                           text=True).stdout.splitlines()
    for p, row in enumerate(palette_rows()):
        for i, rgb in enumerate(row):
            lines[3 + p * 16 + i] = "{} {} {}".format(*rgb)
    (ROOT / path).write_text("\n".join(lines) + "\n")


def save(image, name):
    flat = []
    for rgb in palette_rows()[0]:
        flat += rgb
    image.putpalette(flat + [0] * (768 - len(flat)))
    image.save(ROOT / BTLV / f"{name}.png")


# --- tiny pixel fonts --------------------------------------------------------------------------------------------

DIGITS = {
    "0": [".###.", "#...#", "#..##", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#."],
    "5": ["#####", "#....", "####.", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#..."],
    "8": [".###.", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", ".###."],
    "/": ["....#", "...#.", "..#..", "..#..", ".#...", "#...."],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#"],
    ".": [".", ".", ".", ".", ".", "#"],
}
SMALL = {"P": ["###", "#.#", "###", "#..", "#.."], "V": ["#.#", "#.#", "#.#", "#.#", ".#."],
         "E": ["###", "#..", "##.", "#..", "###"], "X": ["#.#", "#.#", ".#.", "#.#", "#.#"]}


def glyph(px, rows, x, y, ink, shadow=None):
    if shadow is not None:
        for j, row in enumerate(rows):
            for i, c in enumerate(row):
                if c == "#":
                    for dx, dy in ((1, 0), (0, 1), (1, 1)):
                        px[x + i + dx, y + j + dy] = shadow
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c == "#":
                px[x + i, y + j] = ink


# --- the boxes ---------------------------------------------------------------------------------------------------

def box(px, x0, y0, x1, y1):
    """A cream box with a rounded rim and a shaded bottom and right edge."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px[x, y] = CREAM
    for x in range(x0 + 2, x1 - 1):
        px[x, y0] = RIM
        px[x, y1] = RIM
        px[x, y1 - 1] = SHADE
    for y in range(y0 + 2, y1 - 1):
        px[x0, y] = RIM
        px[x1, y] = RIM
        px[x1 - 1, y] = SHADE
    # Rounded corners: two clear pixels and a rim pixel cut each corner.
    for cx, cy, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        px[cx, cy] = CLEAR
        px[cx + dx, cy] = CLEAR
        px[cx, cy + dy] = CLEAR
        px[cx + dx, cy + dy] = RIM


def hp_tag(px, right, y):
    """Emerald's HP tag, here 'PV', in Hoenn teal, ending at x right (inclusive)."""
    x0 = right - 10
    for yy in range(y, y + 7):
        for xx in range(x0, right + 1):
            px[xx, yy] = TEAL
    for xx, yy in ((x0, y), (right, y), (x0, y + 6), (right, y + 6)):
        px[xx, yy] = CREAM
    glyph(px, SMALL["P"], x0 + 2, y + 1, CREAM)
    glyph(px, SMALL["V"], x0 + 6, y + 1, CREAM)


def gauge_box(name, player):
    cell = name + 1
    src = original_png(name)
    canvas = Image.new("P", (128, 32), CLEAR)
    px = canvas.load()
    if player:
        box(px, 3, 0, 124, 31)
        # The EXP tab hangs under the box from x 24 to 119 (453.png and the EXP pieces draw it): open the bottom.
        for x in range(24, 120):
            px[x, 30] = CREAM
            px[x, 31] = CREAM
        px[24, 31] = RIM
        px[119, 31] = RIM
        bar_left = 55
        level_tag = 80
    else:
        box(px, 3, 0, 124, 27)
        bar_left = 47
        level_tag = 88
    # The left accent: a teal band down the box's side, as Emerald's boxes have a colored edge.
    for y in range(3, (29 if player else 25)):
        px[4, y] = TEAL
        px[5, y] = TEAL
    hp_tag(px, bar_left - 2, 16)
    glyph(px, DIGITS["N"], level_tag + 1, 7, INK, INK_SH)
    glyph(px, DIGITS["."], level_tag + 6, 7, INK, INK_SH)
    disassemble(canvas, src, cell, name)


def disassemble(canvas, src, cell, name):
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from ncer_tools import tile_map
    out = Image.new("P", src.size, CLEAR)
    for (dx, dy), (sx, sy) in tile_map(ROOT / BTLV / f"{cell}.ncer", src.size[0]):
        out.paste(canvas.crop((dx, dy, dx + 8, dy + 8)), (sx, sy))
    save(out, name)


# --- the pieces (434.png) ----------------------------------------------------------------------------------------

def tile_px(image, t):
    return image, (t % 32) * 8, (t // 32) * 8


def pieces():
    image = Image.new("P", (256, 16), CLEAR)
    px = image.load()

    def put(t, rows):
        bx, by = (t % 32) * 8, (t // 32) * 8
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                px[bx + x, by + y] = c

    # HP pieces, k dots filled from the left: rows 2-6 of the tile (the bar's rim, three rows of fill, the rim).
    for base, (light, dark) in ((0, (HP_L, HP_D)), (9, (YEL_L, YEL_D)), (18, (RED_L, RED_D))):
        for k in range(9):
            rows = [[CLEAR] * 8 for _ in range(8)]
            for x in range(8):
                filled = x < k
                rows[2][x] = RIM
                rows[3][x] = light if filled else EMPTY
                rows[4][x] = light if filled else EMPTY
                rows[5][x] = dark if filled else EMPTY
                rows[6][x] = RIM
            put(base + k, rows)
    # The red palette's HP pieces use 7/8 in the original too; tile 27 is the caught mark (a Poké Ball on cream).
    ball = ["..###...", ".#77#...", "#7777#..", "#2222#..", "#eeee#..", ".#ee#...", "..##....", "........"]
    put(27, [[{".": CREAM, "#": RIM, "7": RED_L, "2": RIM, "e": INK_SH}[c] for c in row] for row in ball])
    # Gender marks: two tiles (top, bottom) on the box, the top one with the box's rim on its first row.
    male = ["........", "...####", "....##", "...#.#", ".###..", "#...#.", "#...#.", "#...#.",
            ".###...", "........"]
    female = ["........", "..###..", ".#...#.", ".#...#.", ".#...#.", "..###..", "...#...", ".#####.",
              "...#...", "...#..."]
    for top, mark, color in ((28, male, EXP_D), (30, female, RED_L)):
        for half in range(2):
            rows = [[CREAM] * 8 for _ in range(8)]
            if half == 0:
                rows[0] = [RIM] * 8
            for y in range(8):
                gy = half * 8 + y - 5
                if 0 <= gy < len(mark):
                    for x, c in enumerate(mark[gy].ljust(8, ".")):
                        if c == "#":
                            rows[y][x] = color
            put(top + half, rows)
    # EXP pieces, 0 to 8 dots: the tab's cream, the bar (rim, light, dark, rim), cream, the tab's bottom rim.
    for k in range(9):
        rows = [[CLEAR] * 8 for _ in range(8)]
        for x in range(8):
            filled = x < k
            rows[0][x] = CREAM
            rows[1][x] = RIM
            rows[2][x] = EXP_L if filled else EMPTY
            rows[3][x] = EXP_D if filled else EMPTY
            rows[4][x] = RIM
            rows[5][x] = SHADE
            rows[6][x] = RIM
        put(32 + k, rows)
    # Digits 0-9, ink with a soft shadow, on clear (the box shows behind them).
    for d in range(10):
        rows = [[CLEAR] * 8 for _ in range(8)]
        grid = {}
        glyph(grid_setter(grid), DIGITS[str(d)], 1, 1, INK, INK_SH)
        for (x, y), c in grid.items():
            if 0 <= x < 8 and 0 <= y < 8:
                rows[y][x] = c
        put(41 + d, rows)
    put(51, [[CLEAR] * 8 for _ in range(8)])
    # Tile 52 ("N." on its own, unused in singles) in ink.
    rows = [[CLEAR] * 8 for _ in range(8)]
    grid = {}
    glyph(grid_setter(grid), DIGITS["N"], 0, 1, INK, INK_SH)
    for (x, y), c in grid.items():
        if 0 <= x < 8 and 0 <= y < 8:
            rows[y][x] = c
    put(52, rows)
    # Lost HP, columns k to 7: a pale trail inside the bar's rim.
    for k in range(8):
        rows = [[CLEAR] * 8 for _ in range(8)]
        for x in range(k, 8):
            rows[2][x] = RIM
            rows[3][x] = INK_SH
            rows[4][x] = CREAM
            rows[5][x] = INK_SH
            rows[6][x] = RIM
        put(53 + k, rows)
    # 61, 62: the box's own tiles, for a mon with no gender (rim on top, then cream) and an empty caught mark.
    put(61, [[RIM] * 8] + [[CREAM] * 8 for _ in range(7)])
    put(62, [[CREAM] * 8 for _ in range(8)])
    save(image, 434)


class grid_setter:
    def __init__(self, grid):
        self.grid = grid

    def __setitem__(self, key, value):
        self.grid[key] = value


# --- the bars' caps ----------------------------------------------------------------------------------------------

def hp_caps():
    image = Image.new("P", (32, 16), CLEAR)
    px = image.load()
    # Tiles 0-3 on row 0, 4-7 on row 1; tile 0 is the left cap, 1-6 the pieces, 7 the right cap.
    for t in range(1, 7):
        bx, by = (t % 4) * 8, (t // 4) * 8
        for x in range(8):
            px[bx + x, by + 2] = RIM
            for y in (3, 4, 5):
                px[bx + x, by + y] = EMPTY
            px[bx + x, by + 6] = RIM
    for y in range(2, 7):
        px[7, y] = RIM
        px[24, 8 + y] = RIM
    save(image, 447)


def exp_caps():
    image = Image.new("P", (32, 24), CLEAR)
    px = image.load()

    def tile(t):
        return (t % 4) * 8, (t // 4) * 8

    for t in range(1, 11):
        bx, by = tile(t)
        for x in range(8):
            for y, c in enumerate((CREAM, RIM, EMPTY, EMPTY, RIM, SHADE, RIM)):
                px[bx + x, by + y] = c
    # The left cap: the tab's left rim from row 2 down, the bar's end in column 7; the right cap mirrored.
    for t, rim_x, end_x in ((0, 0, 7), (11, 7, 0)):
        bx, by = tile(t)
        for x in range(8):
            for y, c in enumerate((CREAM, CREAM, CREAM, CREAM, CREAM, SHADE, RIM)):
                px[bx + x, by + y] = c
        for y in range(2, 7):
            px[bx + rim_x, by + y] = RIM
        px[bx + rim_x, by + 0] = CREAM
        px[bx + rim_x, by + 1] = CREAM
        for y in range(1, 5):
            px[bx + end_x, by + y] = RIM
        # "EX" for the EXP bar, in the left cap's small room? Emerald writes it to the left; here the tab is short,
        # so the bar alone says it.
    save(image, 453)


def numbers():
    src = original_png(456)
    image = Image.new("P", src.size, CLEAR)
    px = image.load()
    grid = {}
    glyph(grid_setter(grid), DIGITS["/"], 1, 1, INK, INK_SH)
    for (x, y), c in grid.items():
        if 0 <= x < 8 and 0 <= y < 8:
            px[24 + x, y] = c
    save(image, 456)


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    write_palette(431)
    write_palette(430)
    pieces()
    hp_caps()
    exp_caps()
    numbers()
    gauge_box(435, player=False)
    gauge_box(438, player=True)
    print("ui battle gauge: done")


if __name__ == "__main__":
    main()
