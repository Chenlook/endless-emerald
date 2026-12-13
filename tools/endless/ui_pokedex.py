#!/usr/bin/env python3
"""Endless Emerald: the Pokédex's list (pokedex_list_*.c) redrawn after the validated mockup
(captures/maquettes_ui/pokedex.png): the Hoenn sea, a card for the Pokémon, a cream list panel with a red rim whose
rows are cream pills, the cursor's row in coral, dark ink.

    python3 tools/endless/ui_pokedex.py [PREVIEW_DIR]

The list's resources are new members of the archive (res/graphics/pokedex_gra/131-142), so the Pokédex's other
screens (habitat, area list, search), which share Black 2's members, keep theirs:
- 131.pal (touch screen) and 132.pal (top screen);
- 133.png and 137.nscr: the touch screen's background (BG 3): the sea, the Pokémon's card, the list's panel;
- 134.png: the top screen's characters, shared by its background (BG 7, 138.nscr) and the header (BG 5, 139.nscr);
- 135.png and 136.png (the same tiles): the rows' frames (BG 2 and BG 6), 140-142.nscr for a caught Pokémon, a
  seen one and an unknown one (FrameList_LoadScreen), drawn in palette indices.
Rows of 131.pal: 1 the rows, 3 the cursor's row (FrameList's blink goes from row 12 to row 13), the others the
background's (ui_tiles.quantize); 14 and 15 are the bar's and the font's. Rows of 132.pal: 1 the rows, 4 the header
(its text windows copy the header's tiles with palette 4, PokedexListBmp_LoadWindowBG), the others the background's.
Text: the rows and the title print in colors 14 and 15, the counts in 12 and 13."""
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_kit import panel  # noqa: E402
from ui_screen import ROOT, encode, flat_panel, git_bytes, q5  # noqa: E402
import ui_battle_touch  # noqa: E402
import ui_tiles  # noqa: E402

D = ROOT / "res/graphics/pokedex_gra"
CREAM_T, CREAM_B = (255, 252, 238), (244, 230, 200)
RED = (226, 76, 58)
INK = (52, 56, 64)
SHADOW = (214, 204, 180)
OUTLINE = (34, 52, 60)


def sea():
    return ui_battle_touch.background().convert("RGB")


def touch_background():
    img = sea()
    # the selected Pokémon's card (its sprite stands in the band y 16-88; the corners and "Info" are sprites)
    panel(img, (3, 12, 116, 98), 10, RED, (236, 250, 252), (200, 232, 240), bw=4)
    d = ImageDraw.Draw(img)
    for y in range(20, 92, 4):
        d.line((10, y, 109, y), fill=(214, 238, 244))
    # the list's panel, behind the rows (x 128-248)
    panel(img, (119, -12, 254, 172), 10, RED, (246, 236, 212), (236, 222, 190), bw=4)
    return img


def top_background():
    img = sea()
    panel(img, (119, 50, 254, 204), 10, RED, (246, 236, 212), (236, 222, 190), bw=4)
    return img


# ---------------------------------------------------------------------------------------------- the rows
FRAME_ROW = [None, (200, 182, 150), (255, 252, 240), (246, 236, 212), (255, 255, 255), (226, 64, 56),
             (160, 40, 36), (250, 250, 250), INK, (170, 176, 180), (255, 252, 240), RED, (0, 0, 0), (0, 0, 0),
             INK, SHADOW]


def cursor_row(bright):
    row = list(FRAME_ROW)
    row[1] = (200, 70, 54)
    row[2] = (255, 232, 220) if bright else (255, 222, 208)
    row[3] = (250, 206, 190) if bright else (246, 196, 178)
    row[4] = (255, 244, 238)
    row[15] = (240, 190, 176)
    return row


def frame(kind):
    """A row's frame, 192x24 in indices (the frame starts at x 64 on the screen): a pill (x 61-178), the ball of a
    caught Pokémon or the ring of a seen one. The cursor's Pokémon icon is a sprite."""
    img = Image.new("P", (192, 24), 0)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((61, 1, 178, 22), 9, fill=1)
    d.rounded_rectangle((62, 2, 177, 21), 8, fill=3)
    d.rounded_rectangle((62, 2, 177, 18), 8, fill=2)
    d.line((69, 2, 170, 2), fill=4)
    cx, cy = 77, 12
    if kind == "caught":
        d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=8)
        d.pieslice((cx - 5, cy - 5, cx + 5, cy + 5), 180, 360, fill=5)
        d.pieslice((cx - 5, cy - 5, cx + 5, cy + 5), 0, 180, fill=7)
        d.line((cx - 5, cy, cx + 5, cy), fill=8)
        d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=8)
        d.point((cx, cy), fill=7)
        d.point((cx - 3, cy - 3), fill=7)
    elif kind == "seen":
        d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=9)
        d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=2)
        d.line((cx - 5, cy, cx + 5, cy), fill=9)
        d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=9)
    return img


# --------------------------------------------------------------------------------------------- the header
HEADER_ROW = [OUTLINE, CREAM_T, CREAM_B, (226, 208, 172), RED, (250, 150, 130), (160, 40, 30), (255, 255, 255),
              (52, 150, 166), (160, 214, 222), (30, 96, 110), INK, SHADOW, INK, SHADOW]


def header():
    """BG 5's band (y 0-47) in row 4 alone: the title (window 8,0 136x24) and the counts (16,24 and 128,24)."""
    from ui_screen import canvas
    img = canvas(256, 48)
    flat_panel(img, (1, 1, 254, 23), 8, OUTLINE, RED, (250, 150, 130), (160, 40, 30), CREAM_T, CREAM_B,
               face_line=(226, 208, 172), bw=3)
    flat_panel(img, (1, 25, 254, 47), 8, OUTLINE, (52, 150, 166), (160, 214, 222), (30, 96, 110), CREAM_T, CREAM_B,
               face_line=(226, 208, 172), bw=3)
    return img


# ------------------------------------------------------------------------------------------------ output
class NewSheet:
    def __init__(self, tiles=1024):
        self.rows = {tuple([(0,) * 8] * 8): 0}
        self.tiles = [None]
        self.capacity = tiles

    def add(self, rows):
        rows = tuple(tuple(int(v) for v in r) for r in rows)
        variants = {0: rows, 1: tuple(r[::-1] for r in rows), 2: rows[::-1], 3: tuple(r[::-1] for r in rows[::-1])}
        for flip, v in variants.items():
            if v in self.rows:
                return self.rows[v] | (flip << 10)
        self.rows[rows] = len(self.tiles)
        self.tiles.append(rows)
        if len(self.tiles) > self.capacity:
            raise SystemExit("sheet full")
        return len(self.tiles) - 1

    def save(self, path, preview_palette):
        n = len(self.tiles)
        h = max(8, ((n + 31) // 32) * 8)
        img = Image.new("P", (256, h), 0)
        px = img.load()
        for t, rows in enumerate(self.tiles):
            if rows is None:
                continue
            bx, by = (t % 32) * 8, (t // 32) * 8
            for y in range(8):
                for x in range(8):
                    px[bx + x, by + y] = rows[y][x]
        flat = []
        for c in preview_palette[:16]:
            flat += list(c)
        # 16 colors: the packer makes a 4bpp resource of a PNG whose palette has 16 colors or fewer
        img.putpalette(flat + [0] * (48 - len(flat)))
        img.save(path, bits=4)
        print(f"{path.name}: {n} tiles")


def write_screen(path, entries, w=256, h=256, template="064.nscr"):
    data = bytearray((D / template).read_bytes()) if w == 256 else None
    if data is None:
        data = bytearray((D / "068.nscr").read_bytes())
    o = struct.unpack_from("<H", data, 12)[0]
    ow, oh = struct.unpack_from("<HH", data, o + 8)
    assert (ow, oh) == (w, h), (path, ow, oh)
    count = (w // 8) * (h // 8)
    out = [0] * count
    for (tx, ty), e in entries.items():
        if tx < w // 8 and ty < h // 8:
            out[ty * (w // 8) + tx] = e
    struct.pack_into(f"<{count}H", data, o + 20, *out)
    path.write_bytes(bytes(data))


def write_palette(path, rows):
    colors = []
    for r in range(16):
        row = rows.get(r)
        if row is None:
            colors += [(0, 0, 0)] * 16
        else:
            colors += [(0, 0, 0)] + [q5(c) for c in row] + [(0, 0, 0)] * (15 - len(row))
    path.write_text("JASC-PAL\n0100\n256\n" + "\n".join("{} {} {}".format(*c) for c in colors) + "\n")


def tiles_entries(sheet, tiles, rows_map):
    return {pos: sheet.add(idx) | (rows_map[r] << 12) for pos, (r, idx) in tiles.items()}


def sprites():
    """The list's sprites (053.pal row 3: the cursor's corners and "Info"): Black 2's yellows become the coral red of
    the panels."""
    from ui_screen import Palette
    pal = Palette("res/graphics/pokedex_gra/053.pal")
    row = list(pal.row(3)[1:])
    row[0:4] = [(250, 150, 126), (226, 76, 58), (168, 48, 38), (116, 34, 28)]
    pal.set_row(3, row)
    pal.save()


def main():
    preview_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    frame_row = [c or (0, 0, 0) for c in FRAME_ROW[1:]]
    # frames: one sheet, written for both screens
    fsheet = NewSheet()
    frames = {}
    for kind in ("caught", "seen", "unknown"):
        img = frame(kind)
        px = img.load()
        frames[kind] = {(tx, ty): fsheet.add([[px[tx * 8 + x, ty * 8 + y] for x in range(8)] for y in range(8)])
                        | (1 << 12) for ty in range(3) for tx in range(24)}
    for name, kind in (("140.nscr", "caught"), ("141.nscr", "seen"), ("142.nscr", "unknown")):
        write_screen(D / name, frames[kind], 192, 24)
    fsheet.save(D / "135.png", [(0, 0, 0)] + frame_row)
    fsheet.save(D / "136.png", [(0, 0, 0)] + frame_row)
    # touch screen: rows 0, 2, 4-11 for the background
    bg_rows = [0, 2, 4, 5, 6, 7, 8, 9, 10, 11]
    touch = touch_background()
    rows, (t_touch,) = ui_tiles.quantize([touch], len(bg_rows))
    sheet = NewSheet()
    write_screen(D / "137.nscr", tiles_entries(sheet, t_touch, bg_rows))
    sheet.save(D / "133.png", [(0, 0, 0)] + rows[0])
    main_rows = {bg_rows[k]: rows[k] for k in range(len(bg_rows))}
    main_rows[1] = frame_row
    main_rows[3] = [c or (0, 0, 0) for c in cursor_row(False)[1:]]
    main_rows[12] = main_rows[3]
    main_rows[13] = [c or (0, 0, 0) for c in cursor_row(True)[1:]]
    write_palette(D / "131.pal", main_rows)
    # top screen: rows 0, 2, 3, 5-13 for the background, 4 the header
    top_rows = [0, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13]
    top = top_background()
    rows, (t_top,) = ui_tiles.quantize([top], len(top_rows))
    sheet = NewSheet()
    write_screen(D / "138.nscr", tiles_entries(sheet, t_top, top_rows))
    head = header()
    head_entries = encode(sheet, head, [(255, 0, 255)] + HEADER_ROW, 4)
    write_screen(D / "139.nscr", head_entries)
    sheet.save(D / "134.png", [(0, 0, 0)] + rows[0])
    sub_rows = {top_rows[k]: rows[k] for k in range(len(top_rows))}
    sub_rows[1] = frame_row
    sub_rows[4] = HEADER_ROW
    write_palette(D / "132.pal", sub_rows)
    sprites()
    if preview_dir:
        ui_tiles.preview(rows, t_top, (256, 256)).crop((0, 0, 256, 192)).save(preview_dir / "dex_top.png")
    print("ui pokedex: done")


if __name__ == "__main__":
    main()
