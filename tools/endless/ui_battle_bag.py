#!/usr/bin/env python3
"""Endless Emerald: the battle bag's touch screen (res/graphics/b_bag), redrawn from the validated mockup
(captures/maquettes_ui/combat_sac.png): the Hoenn sea of the battle screen under cream cards with colored rims.

    python3 tools/endless/ui_battle_bag.py

The screen (select_bag_main.c, select_bag_anim.c): BG 7 the background (map 03), BG 6 the buttons, which are window
frames copied from maps 05-13 (05-08 the four pockets, 09 an item slot, 10 and 11 the page arrows, 12 back, 13 the
wide bar: the last item used, or "use"), over map 04 (512x512: the pocket page at 0,0, the item page at 256,0, the
use page at 0,256), all on the characters 00.png. Palette 02.pal (Black 2): row 0 the background and map 04, rows 1-3
the controls (normal, pressed, disabled), rows 4-6 the pocket and item buttons (normal, pressed, disabled), row 12
the font (loaded by the game). Text is printed by the game on BG 4 and 5 (select_bag_bmp.c, dark on cream).

Every drawing uses its row's exact colors, so each tile maps to indices without dithering."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_screen import MAGENTA, Palette, Sheet, canvas, encode, flat_panel, mix, q5, write_map  # noqa: E402
import ui_battle_touch  # noqa: E402

BAG = "res/graphics/b_bag"

# ------------------------------------------------------------------------------------------- the palettes
OUTLINE = (34, 52, 60)
CREAM = (255, 252, 238)
CREAM_2 = (244, 232, 204)
CREAM_LINE = (214, 196, 160)
WHITE = (255, 255, 255)
# the pocket colors (mockup): HP and PP pink-red, Balls coral, status blue, battle items orange
PINK, PINK_D = (226, 92, 120), (168, 52, 82)
CORAL, CORAL_D = (234, 98, 64), (178, 58, 36)
BLUE, BLUE_D = (70, 130, 216), (36, 80, 160)
ORANGE, ORANGE_D = (238, 156, 48), (186, 104, 20)
PURPLE = (152, 96, 204)
GRID = [OUTLINE, CREAM, CREAM_2, CREAM_LINE, WHITE, PINK, PINK_D, CORAL, CORAL_D, BLUE, BLUE_D, ORANGE, ORANGE_D,
        PURPLE, (250, 214, 92)]
YELLOW = GRID[14]
TEAL, TEAL_D, TEAL_L = (54, 148, 170), (28, 96, 116), (150, 214, 220)
CONTROL = [OUTLINE, CREAM, CREAM_2, CREAM_LINE, WHITE, BLUE, BLUE_D, (150, 186, 240), TEAL, TEAL_D, TEAL_L]


def pressed(colors):
    return [mix(c, (20, 40, 60), 0.22) for c in colors]


def disabled(colors):
    out = []
    for c in colors:
        g = round(0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2])
        out.append(mix((g, g, g), (190, 200, 200), 0.45))
    return out


# ------------------------------------------------------------------------------------------- the icons
def potion(d, cx, cy):
    d.rounded_rectangle((cx - 5, cy - 3, cx + 5, cy + 9), 3, fill=OUTLINE)
    d.rounded_rectangle((cx - 4, cy - 2, cx + 4, cy + 8), 2, fill=PURPLE)
    d.rectangle((cx - 2, cy - 8, cx + 2, cy - 3), fill=OUTLINE)
    d.rectangle((cx - 1, cy - 7, cx + 1, cy - 3), fill=WHITE)
    d.rectangle((cx - 3, cy - 10, cx + 3, cy - 8), fill=OUTLINE)
    d.line((cx - 2, cy, cx - 2, cy + 5), fill=WHITE)
    d.rectangle((cx + 6, cy - 9, cx + 9, cy - 7), fill=OUTLINE)


def full_heal(d, cx, cy):
    d.rounded_rectangle((cx - 6, cy - 4, cx + 6, cy + 9), 3, fill=OUTLINE)
    d.rounded_rectangle((cx - 5, cy - 3, cx + 5, cy + 8), 2, fill=YELLOW)
    d.rectangle((cx - 5, cy + 2, cx + 5, cy + 4), fill=BLUE)
    d.rectangle((cx - 3, cy - 9, cx + 3, cy - 4), fill=OUTLINE)
    d.rectangle((cx - 2, cy - 8, cx + 2, cy - 4), fill=WHITE)
    d.line((cx - 3, cy - 2, cx - 3, cy + 1), fill=WHITE)


def ball(d, cx, cy, r=9):
    d.ellipse((cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1), fill=OUTLINE)
    d.pieslice((cx - r, cy - r, cx + r, cy + r), 180, 360, fill=CORAL)
    d.pieslice((cx - r, cy - r, cx + r, cy + r), 0, 180, fill=CREAM)
    d.rectangle((cx - r, cy - 1, cx + r, cy + 1), fill=OUTLINE)
    d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=OUTLINE)
    d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=WHITE)
    d.arc((cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2), 200, 250, fill=WHITE)


def x_item(d, cx, cy):
    d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=OUTLINE)
    d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=BLUE)
    d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=BLUE_D)
    d.line((cx - 3, cy - 3, cx + 3, cy + 3), fill=WHITE, width=2)
    d.line((cx - 3, cy + 3, cx + 3, cy - 3), fill=WHITE, width=2)
    d.arc((cx - 8, cy - 8, cx + 8, cy + 8), 200, 250, fill=WHITE)


POCKETS = [  # map, rim, dark rim, icon
    ("05", PINK, PINK_D, potion),
    ("06", BLUE, BLUE_D, full_heal),
    ("07", CORAL, CORAL_D, ball),
    ("08", ORANGE, ORANGE_D, x_item),
]


def pocket_button(rim, rim_d, icon):
    """A 128x64 pocket button (placed at y 8): a cream card with a colored rim and a round badge on its left."""
    img = canvas(128, 64)
    flat_panel(img, (2, 1, 125, 62), 10, OUTLINE, rim, mix(rim, WHITE, 0.45) if False else WHITE, rim_d, CREAM,
               CREAM_2, face_line=CREAM_LINE, bw=4)
    d = ImageDraw.Draw(img)
    cx, cy = 28, 33
    d.ellipse((cx - 19, cy - 19, cx + 19, cy + 19), fill=OUTLINE)
    d.ellipse((cx - 18, cy - 18, cx + 18, cy + 18), fill=rim_d)
    d.ellipse((cx - 18, cy - 18, cx + 18, cy + 16), fill=rim)
    d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=OUTLINE)
    d.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), fill=CREAM_2)
    d.ellipse((cx - 13, cy - 13, cx + 13, cy + 11), fill=CREAM)
    icon(d, cx, cy)
    return img


def item_slot():
    """A 128x48 item slot (name on top, the item's icon at the bottom left, the count beside it)."""
    img = canvas(128, 48)
    flat_panel(img, (2, 1, 125, 46), 9, OUTLINE, TEAL_C, WHITE, TEAL_CD, CREAM, CREAM_2, face_line=CREAM_LINE)
    d = ImageDraw.Draw(img)
    d.line((12, 25, 115, 25), fill=CREAM_LINE)
    d.ellipse((18, 23, 38, 42), fill=CREAM_2)
    return img


TEAL_C, TEAL_CD = BLUE, BLUE_D  # the slots' rim, from the grid row (blue)


def control_button(w, h, icon):
    img = canvas(w, h)
    flat_panel(img, (1, 2, w - 2, h - 3), 9, OUTLINE, BLUE, (150, 186, 240), BLUE_D, CREAM, CREAM_2,
               face_line=CREAM_LINE)
    icon(ImageDraw.Draw(img), w // 2, h // 2 - 1)
    return img


def back_icon(d, cx, cy):
    d.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=OUTLINE)
    d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=BLUE)
    d.arc((cx - 6, cy - 5, cx + 5, cy + 6), 270, 90, fill=WHITE, width=3)
    d.line((cx - 5, cy - 4, cx, cy - 4), fill=WHITE, width=3)
    d.polygon([(cx - 7, cy - 4), (cx - 2, cy - 9), (cx - 2, cy + 1)], fill=WHITE)
    d.line((cx - 4, cy + 4, cx, cy + 4), fill=WHITE, width=3)


def arrow_icon(right):
    def draw(d, cx, cy):
        s = 1 if right else -1
        for k in (-4, 3):
            x = cx + k * s
            d.polygon([(x - 4 * s, cy - 7), (x + 4 * s, cy), (x - 4 * s, cy + 7), (x - 4 * s, cy + 3),
                       (x, cy), (x - 4 * s, cy - 3)], fill=BLUE_D)
    return draw


def wide_bar():
    img = canvas(200, 40)
    flat_panel(img, (1, 2, 198, 37), 9, OUTLINE, TEAL, TEAL_L, TEAL_D, CREAM, CREAM_2, face_line=CREAM_LINE)
    d = ImageDraw.Draw(img)
    d.ellipse((12, 10, 34, 30), fill=CREAM_2)
    return img


# ------------------------------------------------------------------------------------------- map 04 and BG 7
def statics():
    """Map 04: the pocket name panel of the item page, the name and description card of the use page."""
    img = canvas(512, 512)
    flat_panel(img, (256 + 84, 153, 256 + 212, 190), 9, OUTLINE, TEAL, TEAL_L, TEAL_D, CREAM, CREAM_2,
               face_line=CREAM_LINE)
    # use page: the item's name tab and its description card
    flat_panel(img, (6, 256 + 18, 250, 256 + 124), 10, OUTLINE, TEAL, TEAL_L, TEAL_D, CREAM, CREAM_2,
               face_line=CREAM_LINE)
    d = ImageDraw.Draw(img)
    d.line((14, 256 + 58, 242, 256 + 58), fill=CREAM_LINE)
    d.line((14, 256 + 59, 242, 256 + 59), fill=WHITE)
    d.ellipse((16, 256 + 26, 46, 256 + 54), fill=CREAM_2)
    return img


def background():
    """The battle screen's Hoenn sea (ui_battle_touch.background), in 15 colors."""
    bg = ui_battle_touch.background()
    q = bg.quantize(15, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:45]
    colors = [q5(tuple(pal[i * 3:i * 3 + 3])) for i in range(15)]
    rgb = Image.new("RGB", bg.size)
    rgb.putdata([colors[i] for i in q.get_flattened_data()])
    return rgb, colors


def main():
    palette = Palette(f"{BAG}/02.pal")
    sheet = Sheet(f"{BAG}/00.png")
    bg, bg_colors = background()
    palette.set_row(0, bg_colors)
    palette.set_row(1, CONTROL)
    palette.set_row(2, pressed(CONTROL))
    palette.set_row(3, disabled(CONTROL))
    palette.set_row(4, GRID)
    palette.set_row(5, pressed(GRID))
    palette.set_row(6, disabled(GRID))
    # BG 7, map 03
    write_map(f"{BAG}/03.nscr", encode(sheet, bg, palette.row(0), 0))
    # map 04 on BG 6 (row 1: the controls' colors)
    write_map(f"{BAG}/04.nscr", encode(sheet, statics(), palette.row(1), 1))
    for name, rim, rim_d, icon in POCKETS:
        write_map(f"{BAG}/{name}.nscr", encode(sheet, pocket_button(rim, rim_d, icon), palette.row(4), 4))
    write_map(f"{BAG}/09.nscr", encode(sheet, item_slot(), palette.row(4), 4))
    write_map(f"{BAG}/10.nscr", encode(sheet, control_button(40, 40, arrow_icon(False)), palette.row(1), 1))
    write_map(f"{BAG}/11.nscr", encode(sheet, control_button(40, 40, arrow_icon(True)), palette.row(1), 1))
    write_map(f"{BAG}/12.nscr", encode(sheet, control_button(40, 40, back_icon), palette.row(1), 1))
    write_map(f"{BAG}/13.nscr", encode(sheet, wide_bar(), palette.row(1), 1))
    sheet.save()
    palette.save()
    # White 2 reads 01.pal: the same colors
    Path(palette.path.replace("02.pal", "01.pal"))
    (Path(__file__).resolve().parents[2] / f"{BAG}/01.pal").write_text(
        (Path(__file__).resolve().parents[2] / f"{BAG}/02.pal").read_text())
    print(f"ui battle bag: {sheet.next} tiles of {sheet.capacity}")


if __name__ == "__main__":
    main()
