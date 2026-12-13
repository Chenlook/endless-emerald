#!/usr/bin/env python3
"""Endless Emerald: the battle party list's touch screen (res/graphics/b_plist), restyled after the validated mockup
(captures/maquettes_ui/combat_equipe.png): cream plates with colored rims over the Hoenn sea, dark text.

    python3 tools/endless/ui_battle_party.py

The screen (select_party_list_main.c, select_party_list_anim.c) has nine pages; each shows a BG 7 map (00, 14, 04,
02, 06, 08, 10, 12: the background with the page's panels) under a BG 6 map, on the characters 18.png. Its buttons
are pieces cut from maps 16 and 17 (sBattlePartyListButtonRects, CutButtonScrn, CutPageScrn): the party plates in
four states (in battle and in reserve), the switch button, the move buttons, back, the arrows, the tabs. Palette
20.pal (Black 2; 19.pal is White 2's, the same colors here): rows 0-2 the plates and big buttons (normal, pressed,
disabled), 3 the background, 4 the page panels, 5-6 a partner's plate, 7-8 a fainted one's, 9 the text and HP fill
colors of the windows, 10-12 the small buttons.

- The buttons are redrawn where Black 2's were (each piece's bounding box of drawn tiles), in exact palette colors.
- The pages keep Black 2's layout: their panel tiles are recolored (slate to cream, dotted lines to cream lines), and
  the ball behind them becomes the sea of the battle screen.
- Row 9's text colors become dark ink on cream (the game prints names and numbers in its colors 15 and 14)."""
import io
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_screen import (MAGENTA, ROOT, Palette, Sheet, canvas, encode, entry_index, flat_panel, git_bytes, mix,  # noqa
                       q5, read_map)
import ui_battle_touch  # noqa: E402

PLIST = "res/graphics/b_plist"

OUTLINE = (34, 52, 60)
CREAM = (255, 252, 238)
CREAM_2 = (244, 232, 204)
CREAM_LINE = (214, 196, 160)
WHITE = (255, 255, 255)
GREEN, GREEN_L, GREEN_D = (84, 176, 92), (176, 226, 150), (44, 118, 58)
TEAL, TEAL_L, TEAL_D = (70, 150, 170), (160, 214, 222), (36, 98, 118)
ORANGE, ORANGE_D = (238, 150, 48), (176, 92, 20)
PLATES = [OUTLINE, CREAM, CREAM_2, CREAM_LINE, WHITE, GREEN, GREEN_L, GREEN_D, TEAL, TEAL_L, TEAL_D, ORANGE,
          ORANGE_D]
BLUE, BLUE_L, BLUE_D = (70, 130, 216), (150, 186, 240), (36, 80, 160)
CONTROLS = [OUTLINE, CREAM, CREAM_2, CREAM_LINE, WHITE, BLUE, BLUE_L, BLUE_D, TEAL, TEAL_L, TEAL_D]


def pressed(colors):
    return [mix(c, (20, 40, 60), 0.22) for c in colors]


def disabled(colors):
    out = []
    for c in colors:
        g = round(0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2])
        out.append(mix((g, g, g), (190, 200, 200), 0.45))
    return out


def tinted(colors, tint):
    return [mix(c, tint, 0.28) for c in colors]


# ------------------------------------------------------------------------------------------- button art
def card(img, box, rim, rim_l, rim_d, r=9):
    flat_panel(img, box, r, OUTLINE, rim, rim_l, rim_d, CREAM, CREAM_2, face_line=CREAM_LINE)


def plate(img, box, in_battle):
    """A party plate (128x48): the in-battle ones green like the mockup's first, the reserve ones teal."""
    if in_battle:
        card(img, box, GREEN, GREEN_L, GREEN_D)
    else:
        card(img, box, TEAL, TEAL_L, TEAL_D)
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    # the icon's well
    d.ellipse((x0 + 6, y0 + 6, x0 + 34, y0 + 34), fill=CREAM_2)


def big_button(img, box):
    card(img, box, GREEN, GREEN_L, GREEN_D, r=14)
    x0, y0, x1, y1 = box
    ImageDraw.Draw(img).ellipse(((x0 + x1) // 2 - 26, y0 + 16, (x0 + x1) // 2 + 26, y0 + 68), fill=CREAM_2)


def move_button(img, box):
    card(img, box, TEAL, TEAL_L, TEAL_D)


def control(img, box, icon=None):
    flat_panel(img, box, 8, OUTLINE, BLUE, BLUE_L, BLUE_D, CREAM, CREAM_2, face_line=CREAM_LINE)
    if icon:
        icon(ImageDraw.Draw(img), (box[0] + box[2]) // 2, (box[1] + box[3]) // 2)


def back_icon(d, cx, cy):
    d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=OUTLINE)
    d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=BLUE)
    d.arc((cx - 5, cy - 5, cx + 5, cy + 5), 270, 90, fill=WHITE, width=3)
    d.line((cx - 4, cy - 4, cx, cy - 4), fill=WHITE, width=3)
    d.polygon([(cx - 7, cy - 4), (cx - 2, cy - 8), (cx - 2, cy)], fill=WHITE)
    d.line((cx - 4, cy + 4, cx, cy + 4), fill=WHITE, width=3)


def arrow(up):
    def draw(d, cx, cy):
        s = -1 if up else 1
        d.polygon([(cx - 8, cy - 3 * s), (cx, cy + 5 * s), (cx + 8, cy - 3 * s), (cx + 4, cy - 3 * s),
                   (cx, cy + 1 * s), (cx - 4, cy - 3 * s)], fill=BLUE_D)
    return draw


# ------------------------------------------------------------------------------------------- the button sheets
def occupied(path, rect):
    """The bounding box, in pixels, of Black 2's drawn tiles inside a rect (tiles) of a 32-wide map; and its row."""
    data, o, w, h, entries = read_map(path)
    x, y, rw, rh = rect
    tiles = [(tx, ty) for ty in range(y, y + rh) for tx in range(x, x + rw) if entries[ty * 32 + tx] & 1023 > 2]
    if not tiles:
        return None, None
    rows = [entries[ty * 32 + tx] >> 12 for tx, ty in tiles]
    xs, ys = [t[0] for t in tiles], [t[1] for t in tiles]
    return (min(xs) * 8, min(ys) * 8, max(xs) * 8 + 8, max(ys) * 8 + 8), max(set(rows), key=rows.count)


# the pieces of map 16 (CutButtonScrn): (x, y, w, h) in tiles, kind
SHEET16 = (
    [((0, y, 16, 6), "plate_battle") for y in (0, 6, 12, 18)]
    + [((16, y, 16, 6), "plate_reserve") for y in (0, 6, 12, 18)]
    + [((x, y, 13, 5), "move") for x, y in ((0, 39), (0, 44), (13, 39), (13, 44))]
    + [((x, y, 5, 5), "previous") for x, y in ((0, 49), (5, 49), (10, 49), (15, 49))]
    + [((x, y, 5, 5), "next") for x, y in ((0, 54), (5, 54), (10, 54), (15, 54))]
    + [((26, y, 5, 5), "back") for y in (24, 29, 34, 39)]
    + [((0, y, 26, 5), "bar") for y in (24, 29, 34)]
    + [((x, 59, 5, 2), "tab") for x in (0, 5, 10)]
)
SHEET17 = (
    [((0, y, 30, 17), "big") for y in (0, 17, 34)]
    + [((x, y, 16, 6), "move") for x, y in ((0, 51), (16, 51), (0, 57), (16, 57))]
)


def draw_piece(img, box, kind):
    x0, y0, x1, y1 = box
    b = (x0 + 1, y0 + 1, x1 - 2, y1 - 2)
    if kind == "plate_battle":
        plate(img, b, True)
    elif kind == "plate_reserve":
        plate(img, b, False)
    elif kind == "big":
        big_button(img, b)
    elif kind == "move":
        move_button(img, b)
    elif kind == "previous":
        control(img, b, arrow(True))
    elif kind == "next":
        control(img, b, arrow(False))
    elif kind == "back":
        control(img, b, back_icon)
    elif kind == "bar":
        control(img, b)
    elif kind == "tab":
        card(img, b, TEAL, TEAL_L, TEAL_D, r=5)


def build_sheet(sheet, palette, number, pieces, size, keep_rest=False):
    path = f"{PLIST}/{number:02d}.nscr"
    data, o, w, h, entries = read_map(path)
    new = list(entries) if keep_rest else [0] * len(entries)
    for rect, kind in pieces:
        box, row = occupied(path, rect)
        if box is None:
            continue
        img = canvas(*size)
        draw_piece(img, box, kind)
        base = palette.row(10 if row >= 10 else 0)  # pressed and disabled rows share the normal row's indices
        for (tx, ty), e in encode(sheet, img, base, row, box).items():
            new[ty * 32 + tx] = e
    out = bytearray(data)
    struct.pack_into(f"<{len(new)}H", out, o + 20, *new)
    (ROOT / path).write_bytes(bytes(out))


# ------------------------------------------------------------------------------------------- the pages
PANEL_MAP = {  # Black 2's row 4 index: the new color
    2: TEAL_D, 5: TEAL_D, 6: TEAL_D, 15: TEAL_D,
    7: CREAM, 8: CREAM_2, 9: OUTLINE, 10: TEAL, 11: TEAL_D, 12: CREAM_LINE, 13: WHITE, 14: TEAL_L, 1: OUTLINE,
    3: TEAL_D, 4: TEAL_D,
}
PANEL_ROW = [OUTLINE, CREAM, CREAM_2, CREAM_LINE, WHITE, TEAL, TEAL_L, TEAL_D]


def build_pages(sheet, palette, sea):
    original = Image.open(io.BytesIO(git_bytes(f"{PLIST}/18.png")))
    opx = original.load()
    sea_row = palette.row(3)
    panel_row = palette.row(4)
    panel_lookup = {c: i for i, c in enumerate(panel_row) if i}
    sea_entries = encode(sheet, sea, sea_row, 3)
    for number in range(0, 16, 2):
        path = f"{PLIST}/{number:02d}.nscr"
        data, o, w, h, entries = read_map(path)
        new = []
        for i, e in enumerate(entries):
            tx, ty = i % 32, i // 32
            if e >> 12 != 4:
                new.append(sea_entries[(tx, ty)])
                continue
            t, hf, vf = e & 1023, e >> 10 & 1, e >> 11 & 1
            sx, sy = (t % 32) * 8, (t // 32) * 8
            rows = []
            for y in range(8):
                r = []
                for x in range(8):
                    c = opx[sx + (7 - x if hf else x), sy + (7 - y if vf else y)]
                    r.append(panel_lookup[q5(PANEL_MAP.get(c, CREAM))])
                rows.append(r)
            new.append(sheet.add(rows) | (4 << 12))
        out = bytearray(data)
        struct.pack_into(f"<{len(new)}H", out, o + 20, *new)
        (ROOT / path).write_bytes(bytes(out))


def sea_background():
    bg = ui_battle_touch.background()
    q = bg.quantize(15, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:45]
    colors = [q5(tuple(pal[i * 3:i * 3 + 3])) for i in range(15)]
    rgb = Image.new("RGB", bg.size)
    rgb.putdata([colors[i] for i in q.get_flattened_data()])
    return rgb, colors


def text_row(palette):
    """Row 9: HP fills 1-6 (green, yellow, red, from the field's gauges), 7-9 cream and stat ink, 10-13 male and
    female, 14-15 the names' shadow and ink."""
    row = palette.row(9)
    new = list(row[1:])
    new[6] = CREAM            # 7
    new[7] = (40, 110, 130)   # 8: stat names, teal ink
    new[8] = (186, 222, 226)  # 9: its shadow
    new[9] = (40, 96, 200)    # 10: male
    new[10] = (176, 200, 240)  # 11
    new[11] = (216, 64, 72)   # 12: female
    new[12] = (244, 186, 186)  # 13
    new[13] = (200, 192, 172)  # 14: shadow
    new[14] = (56, 64, 72)    # 15: ink
    palette.set_row(9, new)


def main():
    palette = Palette(f"{PLIST}/20.pal")
    sheet = Sheet(f"{PLIST}/18.png", keep=3)  # tiles 0-2 are empty: the BG 6 maps read them
    sea, sea_colors = sea_background()
    palette.set_row(0, PLATES)
    palette.set_row(1, pressed(PLATES))
    palette.set_row(2, disabled(PLATES))
    palette.set_row(3, sea_colors)
    palette.set_row(4, PANEL_ROW)
    palette.set_row(5, tinted(PLATES, (90, 150, 230)))
    palette.set_row(6, pressed(tinted(PLATES, (90, 150, 230))))
    palette.set_row(7, tinted(PLATES, (230, 90, 90)))
    palette.set_row(8, pressed(tinted(PLATES, (230, 90, 90))))
    text_row(palette)
    palette.set_row(10, CONTROLS)
    palette.set_row(11, pressed(CONTROLS))
    palette.set_row(12, disabled(CONTROLS))
    build_pages(sheet, palette, sea)
    build_sheet(sheet, palette, 16, SHEET16, (256, 488))
    build_sheet(sheet, palette, 17, SHEET17, (256, 504))
    # the BG 6 maps read the empty tiles 0-2, except map 9's back button (the move info page)
    build_sheet(sheet, palette, 9, [((27, 19, 5, 5), "back")], (256, 192), keep_rest=True)
    sheet.save()
    palette.save()
    (ROOT / f"{PLIST}/19.pal").write_text((ROOT / f"{PLIST}/20.pal").read_text())
    print(f"ui battle party: {sheet.next} tiles of {sheet.capacity}")


if __name__ == "__main__":
    main()
