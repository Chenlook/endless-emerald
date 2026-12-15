#!/usr/bin/env python3
"""Endless Emerald: the Pokédex's detail pages (pokedex_detail_*.c, pokedex_info.c) redrawn in the style of the list
(ui_pokedex.py, after captures/maquettes_ui/pokedex.png): the Hoenn sea instead of Black 2's red, orange, purple and
blue grids, cream panels with a colored rim, dark ink.

    python3 tools/endless/ui_pokedex_detail.py [PREVIEW_DIR]

What it writes in res/graphics/pokedex_gra:
- 143.png, 144.nscr, 145.nscr, 146.pal: the pages' background (PokedexDetailBackground, sBackgroundFiles in
  pokedex_detail_common.c, and the info's top screen, POKEDEX_GRAPHIC_*_EXTRA in pokedex_info.c): the list's sea in
  one row of 15 colors (row 0, copied in row 1); 145.nscr is the form page's touch screen, the sea with a sand stage
  that the Pokémon stands on.
- 026.png, 041.nscr, 032.nscr, 009.pal: the info card (also the registration after a capture): the Pokémon's card,
  the panel of its name, type, height and weight, the footprint's box, the entry's panel (041), a calm sea behind
  (032, repeating every 64 pixels across, since it scrolls). The caught and seen labels stay where
  PokedexInfo_InitLabelWindows copies them from (the first three rows of 026). Rows of 009.pal: 0 the panels and the
  sea, 1 the footprint's box (colors 1-2 glow toward row 2's, PokedexInfo_UpdateFootprintGlow).
- 014.png, 004.pal rows 0-3: the title bar of each page (PokedexDetailHeadbar), cream with the page's color.
"""
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_screen import ROOT, MAGENTA, Palette, flat_panel, q5, read_map, entry_index  # noqa: E402
import ui_battle_touch  # noqa: E402
import ui_tiles  # noqa: E402

D = ROOT / "res/graphics/pokedex_gra"
OUTLINE = (34, 52, 60)
RED, RED_LIGHT, RED_DARK = (226, 76, 58), (250, 150, 130), (160, 40, 30)
CREAM_T, CREAM_B, CREAM_LINE = (255, 252, 238), (244, 230, 200), (226, 208, 172)
WHITE = (255, 255, 255)
TEAL, TEAL_LIGHT, TEAL_DARK = (52, 150, 166), (160, 214, 222), (30, 96, 110)
CARD, CARD_LINE = (236, 250, 252), (200, 232, 240)
SEA = [(150, 220, 226), (120, 206, 214), (92, 188, 204), (70, 168, 194)]

# 009.pal row 0: the info's panels and its sea
INFO_ROW0 = [OUTLINE, RED, RED_DARK, CREAM_T, CREAM_B, CREAM_LINE, WHITE, TEAL, TEAL_DARK, CARD, CARD_LINE] + SEA
# row 1: the footprint's box; 1 and 2 glow toward row 2's
BOX_RIM, BOX_RIM_LIGHT = (60, 160, 176), (150, 210, 220)
GLOW_RIM, GLOW_RIM_LIGHT = (236, 112, 88), (250, 186, 166)
INFO_ROW1 = [BOX_RIM, BOX_RIM_LIGHT, OUTLINE, CREAM_T, CREAM_B, RED, RED_DARK, CREAM_LINE, WHITE]


# ------------------------------------------------------------------------------------------------- tiles
class Sheet:
    """A 4-bit character sheet whose first `reserved` tiles are given (drawn in `base`); new tiles follow them."""

    def __init__(self, size, reserved=1, base=None, capacity=None, skip=()):
        self.w, self.h = size
        self.image = base if base is not None else Image.new("P", size, 0)
        self.px = self.image.load()
        self.capacity = capacity or (self.w // 8) * (self.h // 8)
        self.index = {tuple([(0,) * 8] * 8): 0}
        self.next = reserved
        self.skip = set(skip)

    def add(self, rows):
        rows = tuple(tuple(int(v) for v in r) for r in rows)
        variants = {0: rows, 1: tuple(r[::-1] for r in rows), 2: rows[::-1], 3: tuple(r[::-1] for r in rows[::-1])}
        for flip, v in variants.items():
            if v in self.index:
                return self.index[v] | (flip << 10)
        while self.next in self.skip:
            self.next += 1
        if self.next >= self.capacity:
            raise SystemExit("sheet full")
        t = self.next
        self.next += 1
        cols = self.w // 8
        bx, by = (t % cols) * 8, (t // cols) * 8
        for y in range(8):
            for x in range(8):
                self.px[bx + x, by + y] = rows[y][x]
        self.index[rows] = t
        return t

    def save(self, path, preview_row, crop=False):
        if crop:
            # only the rows of tiles in use: the BG system reserves character memory for the whole file
            self.image = self.image.crop((0, 0, self.w, max(8, (self.next + self.w // 8 - 1) // (self.w // 8) * 8)))
        flat = []
        for c in [(0, 0, 0)] + list(preview_row):
            flat += list(q5(c))
        self.image.putpalette(flat + [0] * (48 - len(flat)))
        self.image.save(path, bits=4)
        print(f"{path.name}: {self.next} tiles")


def encode_rows(sheet, img, rows, force=None):
    """Map entries of an RGB drawing in exact colors: each tile takes the first row (of {row: colors}) that has all
    its colors, or force[(tx, ty)]."""
    force = force or {}
    px = img.load()
    w, h = img.size
    out = {}
    for ty in range(h // 8):
        for tx in range(w // 8):
            cols = {px[tx * 8 + x, ty * 8 + y] for y in range(8) for x in range(8)} - {MAGENTA}
            if not cols:
                continue
            choice = None
            for r, colors in rows.items():
                if force.get((tx, ty), r) != r:
                    continue
                if all(c in colors or q5(c) in [q5(k) for k in colors] for c in cols):
                    choice = r
                    break
            if choice is None:
                raise SystemExit(f"tile {tx},{ty}: colors {cols - set(rows[0])} fit no row")
            lookup = {q5(c): i + 1 for i, c in enumerate(rows[choice])}
            idx = [[0 if px[tx * 8 + x, ty * 8 + y] == MAGENTA else lookup[q5(px[tx * 8 + x, ty * 8 + y])]
                    for x in range(8)] for y in range(8)]
            out[(tx, ty)] = sheet.add(idx) | (choice << 12)
    return out


def write_screen(path, entries, template):
    data = bytearray((D / template).read_bytes())
    o = struct.unpack_from("<H", data, 12)[0]
    w, h = struct.unpack_from("<HH", data, o + 8)
    count = (w // 8) * (h // 8)
    out = [0] * count
    for (tx, ty), e in entries.items():
        if tx < w // 8 and ty < h // 8:
            out[entry_index(tx, ty, w)] = e
    struct.pack_into(f"<{count}H", data, o + 20, *out)
    path.write_bytes(bytes(data))


def write_palette(path, rows, template=None):
    if template:
        lines = (D / template).read_text().splitlines()
        colors = [tuple(int(v) for v in line.split()) for line in lines[3:259]]
    else:
        colors = [(0, 0, 0)] * 256
    for r, row in rows.items():
        for i, c in enumerate(row):
            if c is not None:
                colors[r * 16 + 1 + i] = q5(c)
    path.write_text("JASC-PAL\n0100\n256\n" + "\n".join("{} {} {}".format(*c) for c in colors) + "\n")


# ------------------------------------------------------------------------------------------ backgrounds
def stage(img):
    """The form page's stage (the band y 96-152 where Black 2 had grey chevrons): a sand bank in the sea."""
    d = ImageDraw.Draw(img)
    d.rectangle((0, 98, 255, 150), fill=(246, 230, 180))
    d.rectangle((0, 98, 255, 101), fill=(255, 250, 220))
    d.rectangle((0, 140, 255, 150), fill=(226, 204, 150))
    d.line((0, 97, 255, 97), fill=(255, 255, 255))
    d.line((0, 151, 255, 151), fill=(180, 160, 112))
    for x in range(6, 256, 16):
        for y in (110, 124):
            xx = x + (8 if y == 124 else 0)
            d.point((xx, y), fill=(226, 204, 150))
            d.point((xx + 1, y), fill=(226, 204, 150))
    return img


def backgrounds(preview_dir):
    sea = ui_battle_touch.background().convert("RGB")
    full = Image.new("RGB", (256, 256))
    full.paste(sea, (0, 0))
    full.paste(sea.crop((0, 128, 256, 192)), (0, 192))
    form = stage(full.copy())
    rows, (t_sea, t_form) = ui_tiles.quantize([full, form], 1)
    sheet = Sheet((256, 128))
    for name, tiles in (("144.nscr", t_sea), ("145.nscr", t_form)):
        write_screen(D / name, {pos: sheet.add(idx) for pos, (r, idx) in tiles.items()}, "037.nscr")
    sheet.save(D / "143.png", rows[0], crop=True)
    write_palette(D / "146.pal", {0: rows[0], 1: rows[0]})
    if preview_dir:
        ui_tiles.preview(rows, t_form, (256, 256)).save(preview_dir / "detail_form_bg.png")


# ------------------------------------------------------------------------------------------------- info
def calm_sea():
    """032: the sea behind the info card, in row 0's sea colors: bands with a crest line every 32 pixels across (it
    scrolls), few tiles since PokedexInfo loads only 128 of 026's."""
    img = Image.new("RGB", (256, 256), CARD)
    d = ImageDraw.Draw(img)
    bands = [(0, CARD), (48, CARD_LINE), (96, SEA[0]), (144, SEA[1]), (192, SEA[2]), (224, SEA[3])]
    for k, (y0, c) in enumerate(bands):
        d.rectangle((0, y0, 255, 255), fill=c)
        if k:
            for x in range(0, 256, 32):
                d.line((x + 4, y0, x + 12, y0), fill=WHITE if k > 1 else CARD)
                d.line((x + 2, y0 + 1, x + 3, y0 + 1), fill=WHITE if k > 1 else CARD)
    return img


def ball(d, cx, cy, r):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=OUTLINE)
    d.pieslice((cx - r + 1, cy - r + 1, cx + r - 1, cy + r - 1), 180, 360, fill=RED)
    d.pieslice((cx - r + 1, cy - r + 1, cx + r - 1, cy + r - 1), 0, 180, fill=WHITE)
    d.line((cx - r + 1, cy, cx + r - 1, cy), fill=OUTLINE)
    d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=OUTLINE)
    d.ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill=WHITE)
    d.point((cx - r // 2, cy - r // 2), fill=WHITE)


def labels():
    """The caught label (a Poké Ball, 32x24) and the seen one (a ring), drawn in row 0, as images."""
    caught = Image.new("RGB", (32, 24), MAGENTA)
    ball(ImageDraw.Draw(caught), 16, 12, 9)
    seen = Image.new("RGB", (32, 24), MAGENTA)
    d = ImageDraw.Draw(seen)
    d.ellipse((7, 3, 25, 21), fill=TEAL_DARK)
    d.ellipse((9, 5, 23, 19), fill=CARD)
    d.line((8, 12, 24, 12), fill=TEAL_DARK)
    d.ellipse((13, 9, 19, 15), fill=TEAL_DARK)
    d.ellipse((14, 10, 18, 14), fill=CARD)
    return caught, seen


def info_card():
    """041 (BG coordinates; the detail page shows it from y 24): the strip of the registration's message (y 0-24,
    window 2,0 28x3), the Pokémon's card (its sprite at x 52), the panel of its name (window 16,4 15x5), types (sprites
    at x 168 and 208, y 84) and size (window 18,12 13x5), the footprint's box (sprite at 120, 88) and the entry's panel
    (window 2,17 28x7). Boxes on tile edges with small corners, so that their tiles repeat (128 tiles in all)."""
    img = Image.new("RGB", (256, 256), MAGENTA)
    d = ImageDraw.Draw(img)

    def box(b, rim, face=CREAM_T, line=CREAM_LINE):
        flat_panel(img, b, 6, OUTLINE, rim, rim, RED_DARK if rim == RED else TEAL_DARK, face, face, face_line=line,
                   bw=3)

    box((8, 0, 247, 23), RED)
    box((8, 32, 95, 133), RED, CARD, None)
    for y in range(40, 128, 4):
        d.line((11, y, 92, y), fill=CARD_LINE)
    box((128, 32, 247, 133), RED)
    for y in (79, 95):
        d.line((136, y, 239, y), fill=CREAM_LINE)
    box((8, 136, 247, 191), TEAL)
    # the footprint's box, in row 1 (tiles x 13-16, y 9-12)
    flat_panel(img, (104, 72, 135, 103), 6, OUTLINE, BOX_RIM, BOX_RIM, BOX_RIM, CREAM_T, CREAM_T, bw=3)
    d.line((109, 73, 130, 73), fill=BOX_RIM_LIGHT)
    return img


def info(preview_dir):
    base = Image.new("P", (256, 64), 0)
    caught, seen = labels()
    lookup = {q5(c): i + 1 for i, c in enumerate(INFO_ROW0)}

    def put(src, box, dx, dy):
        im = src.crop(box)
        p = im.load()
        for y in range(im.height):
            for x in range(im.width):
                c = p[x, y]
                base.putpixel((dx + x, dy + y), 0 if c == MAGENTA else lookup[q5(c)])

    put(caught, (0, 0, 32, 24), 8, 0)
    # the seen label is copied in pieces (PokedexInfo_InitLabelWindows)
    put(seen, (0, 0, 32, 8), 0xa8, 8)
    put(seen, (0, 8, 8, 16), 0xf8, 8)
    put(seen, (8, 8, 32, 16), 0x28, 0x10)
    put(seen, (0, 16, 8, 24), 0x80, 0)
    put(seen, (8, 16, 32, 24), 0x58, 0x10)
    # PokedexInfo loads 0x1000 bytes of 026 (128 tiles): the labels' tiles stay, the screens' tiles go around them
    labels_tiles = {ty * 32 + tx for ty in range(3) for tx in range(32)
                    if any(base.getpixel((tx * 8 + x, ty * 8 + y)) for y in range(8) for x in range(8))}
    labels_tiles |= {1, 2, 3, 4, 33, 34, 35, 36, 65, 66, 67, 68, 16, 21, 22, 23, 24, 53, 54, 55, 56, 63, 69, 70, 71,
                     75, 76, 77}
    sheet = Sheet((256, 64), reserved=1, base=base, capacity=128, skip=labels_tiles)
    card = info_card()
    box_tiles = {(tx, ty): 1 for tx in range(13, 17) for ty in range(9, 13)}
    rows = {0: INFO_ROW0, 1: INFO_ROW1}
    write_screen(D / "041.nscr", encode_rows(sheet, card, rows, box_tiles), "041.nscr")
    print("info card:", sheet.next, "tiles")
    write_screen(D / "032.nscr", encode_rows(sheet, calm_sea(), {0: INFO_ROW0}), "032.nscr")
    sheet.save(D / "026.png", INFO_ROW0)
    glow = [GLOW_RIM, GLOW_RIM_LIGHT] + INFO_ROW1[2:5]
    write_palette(D / "009.pal", {0: INFO_ROW0, 1: INFO_ROW1, 2: glow}, template="009.pal")
    if preview_dir:
        m = Image.new("L", card.size, 0)
        cp, mp = card.load(), m.load()
        for y in range(256):
            for x in range(256):
                if cp[x, y] != MAGENTA:
                    mp[x, y] = 255
        out = calm_sea()
        out.paste(card, (0, 0), m)
        out.save(preview_dir / "detail_info.png")


# ------------------------------------------------------------------------------------------------ title bar
PAGE_COLORS = {
    0: ((226, 76, 58), (250, 150, 130), (160, 40, 30)),   # info, coral
    1: ((52, 150, 166), (160, 214, 222), (30, 96, 110)),  # cry, teal
    2: ((72, 168, 88), (168, 220, 150), (36, 110, 52)),   # area, green
    3: ((64, 124, 208), (160, 196, 240), (34, 70, 140)),  # form, blue
}


def headbar(preview_dir):
    """014.png (256x24, a bitmap that the title is printed on at 24,5 in colors 15 and 14) drawn in indices:
    1 outline, 2-4 the page's rim, 5-7 cream, 8 white, 14 the text's shadow, 15 the text."""
    img = Image.new("P", (256, 24), 0)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((-12, 1, 150, 22), 10, fill=1)
    d.rounded_rectangle((-12, 2, 149, 21), 9, fill=4)
    d.rounded_rectangle((-12, 2, 149, 19), 9, fill=2)
    d.rounded_rectangle((-12, 4, 146, 18), 7, fill=6)
    d.rounded_rectangle((-12, 4, 146, 15), 7, fill=5)
    d.line((0, 4, 138, 4), fill=7)
    # a Poké Ball on the page's color, left of the title
    d.ellipse((5, 5, 19, 19), fill=1)
    d.pieslice((6, 6, 18, 18), 180, 360, fill=2)
    d.pieslice((6, 6, 18, 18), 0, 180, fill=8)
    d.line((6, 12, 18, 12), fill=1)
    d.ellipse((10, 10, 14, 14), fill=1)
    d.point((12, 12), fill=8)
    flat = []
    for c in [(0, 0, 0), OUTLINE, *PAGE_COLORS[0], CREAM_T, CREAM_B, CREAM_LINE, WHITE]:
        flat += list(c)
    img.putpalette(flat + [0] * (48 - len(flat)))
    img.save(D / "014.png", bits=4)
    rows = {}
    for r, (rim, light, dark) in PAGE_COLORS.items():
        rows[r] = [OUTLINE, rim, light, dark, CREAM_T, CREAM_B, CREAM_LINE, WHITE] + [None] * 5 + \
            [CREAM_LINE, (52, 56, 64)]
    write_palette(D / "004.pal", rows, template="004.pal")
    if preview_dir:
        img.convert("RGB").save(preview_dir / "detail_headbar.png")


# --------------------------------------------------------------------------------------- recolored pieces
def creamify(c):
    """Black 2's slate greys become cream (darker greys the lighter face, as the mockups' panels), its yellow rims
    teal and its navy screens deep teal; other colors stay."""
    r, g, b = c
    lum = (r * 3 + g * 6 + b) / 10
    if max(c) - min(c) <= 24:
        for limit, out in ((30, OUTLINE), (80, CREAM_T), (110, (248, 240, 220)), (140, CREAM_B), (185, CREAM_LINE)):
            if lum <= limit:
                return out
        return WHITE
    if r > b + 60 and g > b + 40:  # yellows
        return TEAL_DARK if lum < 110 else TEAL if lum < 170 else TEAL_LIGHT
    if r > g + 80 and r > b + 80:  # Black 2's red grids: the sea's blues
        t = min(1, lum / 110)
        return tuple(round(x + (y - x) * t) for x, y in zip(SEA[3], SEA[0]))
    if b > r + 20 and lum < 120:  # navy
        t = lum / 120
        return tuple(round(x + (y - x) * t) for x, y in zip((16, 56, 66), (52, 124, 136)))
    return c


RECOLORED = {"008.pal": [0], "006.pal": [0, 1], "002.pal": list(range(8)), "001.pal": [5], "005.pal": [0],
             # the search (pokedex_search_main.c): its backgrounds, buttons and lists
             "075.pal": list(range(6)), "076.pal": list(range(5))}


def recolor():
    for name, rows in RECOLORED.items():
        pal = Palette(f"res/graphics/pokedex_gra/{name}")
        for r in rows:
            pal.set_row(r, [creamify(c) for c in pal.row(r)[1:]])
        pal.save()


# ------------------------------------------------------------------------------------------------ search
SEARCH_SEA = [CARD, CARD_LINE] + SEA + [WHITE]


def search():
    """The search's backgrounds: 097 (touch screen, BG 2, characters 081) and 098 (top screen, BG 6, characters
    082 after the header's 23 tiles) become the calm sea in row 0 of 075.pal and 076.pal (only these screens use
    it), instead of Black 2's grid."""
    import io
    from ui_screen import git_bytes
    sea = calm_sea()
    for chars, screen, pal, keep in (("081", "097", "075", 1), ("082", "098", "076", 23)):
        original = Image.open(io.BytesIO(git_bytes(f"res/graphics/pokedex_gra/{chars}.png")))
        base = Image.new("P", original.size, 0)
        if keep > 1:
            base.paste(original.crop((0, 0, 256, 8)), (0, 0))
        sheet = Sheet(original.size, reserved=keep, base=base)
        _, _, w, h, _ = read_map(f"res/graphics/pokedex_gra/{screen}.nscr")
        write_screen(D / f"{screen}.nscr", encode_rows(sheet, sea.crop((0, 0, w, h)), {0: SEARCH_SEA}), f"{screen}.nscr")
        sheet.save(D / f"{chars}.png", SEARCH_SEA)
        palette = Palette(f"res/graphics/pokedex_gra/{pal}.pal")
        palette.colors = [tuple(int(v) for v in line.split()) for line in
                          (D / f"{pal}.pal").read_text().splitlines()[3:259]]
        palette.set_row(0, SEARCH_SEA)
        if pal == "075":
            # the lists' rows (rows 1-3) print their items in color 15 over a shadow in 14: dark ink on the cream
            for r in (1, 2, 3):
                row = palette.row(r)[1:]
                palette.set_row(r, row[:13] + [CREAM_LINE, (52, 56, 64)])
        else:
            # the title band of 096 (rows 0-2, and the line under the message in row 6) is color 11 of row 4:
            # Black 2's near-black becomes the mockups' teal, under the white title
            row = palette.row(4)[1:]
            palette.set_row(4, row[:10] + [TEAL] + row[11:])
        palette.save()


def main():
    preview_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    backgrounds(preview_dir)
    info(preview_dir)
    headbar(preview_dir)
    recolor()
    search()
    print("ui pokedex detail: done")


if __name__ == "__main__":
    main()
