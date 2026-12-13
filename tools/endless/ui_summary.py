#!/usr/bin/env python3
"""Endless Emerald: the Pokémon summary (res/graphics/p_status) redrawn after the validated mockup
(captures/maquettes_ui/resume_haut.png): cream panels with colored rims over the Hoenn sea, tabs, dark ink.

    python3 tools/endless/ui_summary.py [PREVIEW_DIR]

The DS has two screens, so the mockup's parts are shared out the way Black 2's summary is built
(pokemon_status_*.c): the touch screen (main engine) shows the page's facts on the left (info: Pokédex number, name,
type, trainer, ID, experience; moves: the move plates, which are sprites) and, on the right, the name plate, the
Pokémon's 3D sprite over its shadow and the item; the top screen shows the tabs (INFOS, STATS, CAPAC., RUBANS) and
the page's panel (memo, stats and ability, a move's details, ribbons). Text windows keep Black 2's places
(sWindows, sSkillWindows), so every panel is drawn under them.

Each page is one opaque picture: BG 2 (touch screen) and BG 6 (top screen) carry it whole, their background maps
(72, 73) the sea alone, and BG 5 the tabs. ui_tiles.quantize shares nine palette rows between a screen's pictures
(rows 0-8 of 001.pal and 003.pal, which the pages used; 9, 13 and 14 stay the bar's, the UI's and the font's).
White 2's palettes (000, 002) get the same colors. The text colors are set in pokemon_status_system.c, the move
plates' in 007.pal and the plates' text in 004.pal."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_kit import F, FS, FM, darker, lighter, panel  # noqa: E402
from ui_screen import ROOT, Palette, Sheet, git_bytes, read_map, write_map, entry_index  # noqa: E402,F401
import ui_battle_touch  # noqa: E402
import ui_tiles  # noqa: E402

P = "res/graphics/p_status"
CREAM_T, CREAM_B = (255, 252, 238), (244, 230, 200)
INK = (52, 56, 64)
ORANGE = (236, 150, 40)
GREEN = (68, 172, 92)
TEAL = (52, 150, 166)
SLATE = (130, 170, 180)
LINE = (232, 214, 178)
AQUA_T, AQUA_B = (236, 248, 246), (208, 232, 234)
AQUA_LINE = (190, 222, 222)
ROWS = 9


def sea():
    return ui_battle_touch.background().convert("RGB")


# ------------------------------------------------------------------------------------------- touch screen
def right_column(img):
    d = ImageDraw.Draw(img)
    # the name plate (sub->nameWindow 19,0 13x4: ball at 168,8, name, gender, level)
    panel(img, (149, 1, 254, 34), 9, GREEN, CREAM_T, CREAM_B, bw=3)
    # the Pokémon over its shadow (the 3D sprite stands at about 205,112)
    panel(img, (149, 37, 254, 119), 10, GREEN, (240, 250, 236), (214, 236, 210), bw=3)
    d.ellipse((174, 100, 236, 116), fill=(176, 220, 170))
    d.ellipse((180, 103, 230, 113), fill=(160, 210, 156))
    # the markings (sIconXs, y 127) and the item (sub->itemWindow 19,17 13x4)
    panel(img, (149, 121, 254, 167), 9, GREEN, CREAM_T, CREAM_B, bw=3)
    d.line((157, 134, 246, 134), fill=LINE)


def touch_info():
    img = sea()
    right_column(img)
    panel(img, (1, 1, 146, 166), 10, ORANGE, CREAM_T, CREAM_B, bw=4)
    d = ImageDraw.Draw(img)
    for y in (23, 39, 55, 71, 87, 119):
        d.line((9, y, 138, y), fill=LINE)
    for y in (103, 135):
        d.line((24, y, 138, y), fill=lighter(LINE, 0.4))
    # the experience bar: window 9 (80,152 64x8) fills its lines 3-5 in the font's color 5
    FS.draw(img, 58, 151, "EXP", darker(ORANGE, 0.35), None)
    d.rounded_rectangle((77, 152, 145, 159), 3, fill=(34, 52, 60))
    d.rectangle((79, 154, 143, 157), fill=(70, 86, 96))
    return img


def touch_moves():
    img = sea()
    right_column(img)
    return img


# --------------------------------------------------------------------------------------------- top screen
TABS = ["INFOS", "STATS", "CAPAC.", "RUBANS"]


def tabs(img, active):
    for k, t in enumerate(TABS):
        x0 = 4 + k * 62
        if k == active:
            panel(img, (x0, 2, x0 + 58, 21), 8, darker(ORANGE, 0.1), (252, 186, 90), (232, 132, 36), bw=2,
                  shadow=(0, 0, 0, 60))
            FS.draw(img, x0 + 29, 7, t, darker(ORANGE, 0.6), None, center=True)
        else:
            panel(img, (x0, 4, x0 + 58, 21), 7, SLATE, CREAM_T, CREAM_B, bw=2, shadow=(0, 0, 0, 50))
            FS.draw(img, x0 + 29, 8, t, darker(SLATE, 0.5), None, center=True)


def top_memo():
    img = sea()
    panel(img, (18, 31, 238, 186), 12, TEAL, AQUA_T, AQUA_B, bw=4)
    d = ImageDraw.Draw(img)
    for y in range(55, 180, 16):
        d.line((28, y, 228, y), fill=AQUA_LINE)
    return img


def top_stats():
    img = sea()
    panel(img, (52, 27, 204, 139), 10, ORANGE, CREAM_T, CREAM_B, bw=4)
    d = ImageDraw.Draw(img)
    for y in (71, 87, 103, 119):
        d.line((60, y, 196, y), fill=LINE)
    d.line((60, 57, 196, 57), fill=LINE)
    # the HP gauge (window 1, 136,48 48x8) draws itself
    # ability: window 7 (48,144 160x48): label at 53,145, name at 113, description from 161
    panel(img, (36, 141, 220, 199), 10, TEAL, AQUA_T, AQUA_B, bw=4)
    d.rounded_rectangle((46, 145, 106, 159), 7, fill=(250, 220, 170), outline=darker(ORANGE, 0.2))
    return img


def top_move():
    img = sea()
    panel(img, (70, 42, 210, 99), 10, ORANGE, CREAM_T, CREAM_B, bw=4)
    d = ImageDraw.Draw(img)
    for y in (63, 79):
        d.line((78, y, 202, y), fill=LINE)
    panel(img, (2, 101, 254, 156), 10, TEAL, AQUA_T, AQUA_B, bw=4)
    for y in (119, 135):
        d.line((10, y, 246, y), fill=AQUA_LINE)
    return img


def top_ribbons():
    img = sea()
    panel(img, (6, 28, 250, 188), 12, ORANGE, CREAM_T, CREAM_B, bw=4)
    return img


def top_ribbon():
    img = sea()
    panel(img, (32, 50, 224, 76), 9, ORANGE, CREAM_T, CREAM_B, bw=3)
    panel(img, (2, 120, 254, 166), 10, TEAL, AQUA_T, AQUA_B, bw=4)
    return img


def header(active):
    img = sea().crop((0, 0, 256, 24))
    tabs(img, active)
    return img


# ------------------------------------------------------------------------------------------------ output
def build(sheet_path, layers, rows_out, rows, sheet_height=None):
    """layers: [(map path, tiles)]; writes the sheet and the maps."""
    sheet = Sheet(sheet_path)
    if sheet_height and sheet.image.size[1] < sheet_height:
        big = Image.new("P", (256, sheet_height), 0)
        big.putpalette(sheet.image.getpalette())
        sheet.image = big
        sheet.px = big.load()
        sheet.capacity = 32 * (sheet_height // 8)
    for path, tiles in layers:
        entries = {}
        for (tx, ty), (r, idx) in tiles.items():
            entries[(tx, ty)] = sheet.add([list(map(int, row)) for row in idx]) | (rows_out[r] << 12)
        write_map(path, entries)
    sheet.save()
    print(f"{sheet_path}: {sheet.next} tiles")


def save_palettes(names, rows):
    for name in names:
        pal = Palette(f"{P}/{name}")
        for r, colors in enumerate(rows):
            pal.set_row(r, colors)
        pal.save()


def main():
    preview_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    # touch screen: info (65), moves (74), ribbons (68), the first page shown (64) and the sea (72)
    info, moves, background = touch_info(), touch_moves(), sea()
    rows, (t_info, t_moves, t_sea) = ui_tiles.quantize([info, moves, background], ROWS)
    rows_out = list(range(ROWS))
    build(f"{P}/010.png", [(f"{P}/065.nscr", t_info), (f"{P}/074.nscr", t_moves), (f"{P}/068.nscr", t_moves),
                           (f"{P}/064.nscr", t_info), (f"{P}/072.nscr", t_sea)], rows_out, rows)
    save_palettes(["001.pal", "000.pal"], rows)
    if preview_dir:
        ui_tiles.preview(rows, t_info, (256, 256)).crop((0, 0, 256, 192)).save(preview_dir / "touch_info.png")
        ui_tiles.preview(rows, t_moves, (256, 256)).crop((0, 0, 256, 192)).save(preview_dir / "touch_moves.png")
    # top screen: memo (66), stats (75), move (76), ribbons (69, 70), sea (73); tabs on BG 5 (67, 77, 78, 71)
    pages = [top_memo(), top_stats(), top_move(), top_ribbons(), top_ribbon(), sea()]
    heads = [header(0), header(1), header(2), header(3)]
    rows, tiles = ui_tiles.quantize(pages + heads, ROWS)
    build(f"{P}/012.png", [(f"{P}/066.nscr", tiles[0]), (f"{P}/075.nscr", tiles[1]), (f"{P}/076.nscr", tiles[2]),
                           (f"{P}/069.nscr", tiles[3]), (f"{P}/070.nscr", tiles[4]), (f"{P}/073.nscr", tiles[5])],
          rows_out, rows)
    build(f"{P}/011.png", [(f"{P}/067.nscr", tiles[6]), (f"{P}/077.nscr", tiles[7]), (f"{P}/078.nscr", tiles[8]),
                           (f"{P}/071.nscr", tiles[9])], rows_out, rows, sheet_height=256)
    save_palettes(["003.pal", "002.pal"], rows)
    if preview_dir:
        for name, k in (("top_memo", 0), ("top_stats", 1), ("top_move", 2)):
            im = ui_tiles.preview(rows, tiles[k], (256, 256)).crop((0, 0, 256, 192))
            im.paste(ui_tiles.preview(rows, tiles[6 + k], (256, 24)), (0, 0))
            im.save(preview_dir / f"{name}.png")
    plates()
    print("ui summary: done")


# ------------------------------------------------------------------------------------------------ sprites
def plates():
    """The move plates (017.png, 007.pal rows 0-1: normal and selected) in cream with a teal rim, and the plates'
    text (004.pal row 0, colors 1-2) in dark ink."""
    pal = Palette(f"{P}/007.pal")
    # indices of 017.png: 6 face, 7 the face's lower line, 11 accent lines, 8 edge, 3 light edge, 4, 13-14;
    # 12 the face of the selected frames, which use row 1
    normal = list(pal.row(0)[1:])
    sel = list(pal.row(1)[1:])

    def put(row, i, c):
        row[i - 1] = c
    for row, face, line, rim, rim_d, rim_l in (
            (normal, CREAM_T, (226, 208, 172), TEAL, (30, 96, 110), (150, 210, 218)),
            (sel, (255, 236, 222), (240, 190, 170), (232, 96, 76), (150, 50, 40), (250, 180, 160))):
        put(row, 6, face)
        put(row, 7, line)
        put(row, 11, rim)
        put(row, 8, rim_d)
        put(row, 3, rim_l)
        put(row, 4, rim)
        put(row, 12, face if row is normal else (255, 236, 222))
        put(row, 13, lighter(rim, 0.6))
        put(row, 14, lighter(rim, 0.3))
    pal.set_row(0, normal)
    pal.set_row(1, sel)
    pal.save()
    pal = Palette(f"{P}/004.pal")
    row = list(pal.row(0)[1:])
    row[0] = INK
    row[1] = (214, 204, 180)
    pal.set_row(0, row)
    pal.save()


if __name__ == "__main__":
    main()
