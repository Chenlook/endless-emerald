#!/usr/bin/env python3
"""Endless Emerald: the battle's touch screen, redrawn new from the validated mockups (ui_kit.py).

    python3 tools/endless/ui_battle_touch.py

Black 2's screen (res/graphics/btlv/, ARCID_BTLV, palette 360.pal) is a red and black Poké Ball with slanted
"futuristic" buttons. Here it becomes a Hoenn sea under bevelled cream buttons. Its layers, as view_input.c uses them
(both on the characters 358.png, 16 colors a tile):

- BG 5, maps 372-379 (512x512, four 256x192 windows): the background, the ATTAQUE button (window 0,0: the command
  screen) and the move buttons (window 256,192: the move screen; palettes 9-12, which the game reloads with each
  move's type palette, 464-480.pal, and 463.pal for no move).
- BG 4, maps 361-371: the bottom buttons (SAC, FUITE, POKéMON, RETOUR and their variants), over BG 5 (palettes 2-4).

Everything is drawn in RGB, then cut into palettes and tiles:

- the background in palettes 0, 1, 5 and 14 (its tiles grouped by the colors they use),
- the ATTAQUE button in palettes 7 (its rim) and 8 (its middle: badge and title),
- the move buttons drawn once per type: their tiles' indices come from a neutral drawing, and each type's palette is
  the average color each index takes in that type's drawing, so one set of tiles serves every type,
- the bottom buttons in palettes 2 (amber), 3 (green) and 4 (blue), over a clear background.

Tiles 0-404 of 358.png stay (the target screens 384-419 and the recorder's and rotation's maps, which keep Black 2's
art, use them); the new tiles follow. The maps keep their headers, with new entries in the 512x512 block order.
"""
import io
import math
import random
import struct
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_kit import (F, FM, FS, W, H, badge, bag_icon, darker, gloss, lighter, panel, pokeball, q5, rmask,  # noqa
                    run_icon, sparkle, stripes, vgrad, lerp)

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = "6c0346f42"
BTLV = ROOT / "res/graphics/btlv"
KEEP_TILES = 405
# the maps on 358.png that keep Black 2's art: the recorder's and rotation's, the empty one and the target screens
KEPT_MAPS = [366, 368, 376, 380] + list(range(384, 420)) + [571]

CREAM_T, CREAM_B = (255, 252, 238), (244, 230, 200)
INK = (52, 56, 64)
BG_ROWS = (0, 1, 5, 14)
ATTACK_ROW = 7
ATTACK_ROW_2 = 8  # the button's middle: its badge and title
MOVE_ROWS = (9, 10, 11, 12)
BUTTON_ROWS = {"amber": 2, "green": 3, "blue": 4}
BUTTON_COLORS = {"amber": (236, 150, 40), "green": (68, 172, 92), "blue": (66, 134, 220)}


def git_bytes(path):
    return subprocess.run(["git", "show", f"{ORIGINAL}:{path}"], cwd=ROOT, check=True, capture_output=True).stdout


# --------------------------------------------------------------------------------------------- the maps
def read_map(number):
    data = git_bytes(f"res/graphics/btlv/{number}.nscr")
    o = struct.unpack_from("<H", data, 12)[0]
    w, h = struct.unpack_from("<HH", data, o + 8)
    size = struct.unpack_from("<I", data, o + 16)[0]
    entries = list(struct.unpack_from(f"<{size // 2}H", data, o + 20))
    return data, o, w, h, entries


def entry_index(x, y, w):
    """The entry of tile (x, y) of a map w pixels wide, in the 32x32 blocks of a 512-wide text BG."""
    if w <= 256:
        return y * (w // 8) + x
    return ((y // 32) * (w // 256) + x // 32) * 1024 + (y % 32) * 32 + x % 32


def write_map(number, data, o, entries):
    out = bytearray(data)
    struct.pack_into(f"<{len(entries)}H", out, o + 20, *entries)
    (BTLV / f"{number}.nscr").write_bytes(bytes(out))


# --------------------------------------------------------------------------------------------- the tiles
class TileSet:
    def __init__(self):
        self.sheet = Image.open(io.BytesIO(git_bytes("res/graphics/btlv/358.png")))
        self.px = self.sheet.load()
        self.index = {}
        self.next = KEEP_TILES
        # tiles below KEEP_TILES that no map keeping Black 2's art reads: filled first
        used = {0}
        for number in KEPT_MAPS:
            data = git_bytes(f"res/graphics/btlv/{number}.nscr")
            o = struct.unpack_from("<H", data, 12)[0]
            size = struct.unpack_from("<I", data, o + 16)[0]
            used |= {v & 1023 for v in struct.unpack_from(f"<{size // 2}H", data, o + 20)}
        self.free = [t for t in range(KEEP_TILES) if t not in used]

    def add(self, pixels):
        """The entry bits (tile number and flips) for 64 color indices, a new tile only when no flip of it exists."""
        rows = [tuple(pixels[y * 8:y * 8 + 8]) for y in range(8)]
        variants = {
            0: rows,
            1: [r[::-1] for r in rows],
            2: rows[::-1],
            3: [r[::-1] for r in rows[::-1]],
        }
        for flip, v in variants.items():
            key = tuple(v)
            if key in self.index:
                return self.index[key] | (flip << 10)
        if self.free:
            t = self.free.pop(0)
        else:
            if self.next >= 1024:
                raise SystemExit("358.png is full")
            t = self.next
            self.next += 1
        bx, by = (t % 32) * 8, (t // 32) * 8
        for y in range(8):
            for x in range(8):
                self.px[bx + x, by + y] = rows[y][x]
        self.index[tuple(rows)] = t
        return t

    def save(self):
        self.sheet.save(BTLV / "358.png")


# --------------------------------------------------------------------------------------------- palettes
def nearest(c, pal):
    return min(range(len(pal)), key=lambda i: sum((a - b) ** 2 for a, b in zip(c, pal[i])))


def quantize(colors, n):
    """n colors for a list of RGB colors (median cut, at the DS's 5 bits)."""
    uniq = sorted(set(colors))
    if len(uniq) <= n:
        return [q5(c) for c in uniq]
    img = Image.new("RGB", (len(colors), 1))
    img.putdata(colors)
    qi = img.quantize(n, method=Image.Quantize.MEDIANCUT)
    p = qi.getpalette()[:n * 3]
    return sorted({q5(tuple(p[i * 3:i * 3 + 3])) for i in range(n)})


def tiles_of(img, x0, y0, x1, y1):
    for ty in range(y0 // 8, (y1 + 7) // 8):
        for tx in range(x0 // 8, (x1 + 7) // 8):
            yield tx, ty


def tile_colors(img, tx, ty):
    px = img.load()
    return [px[tx * 8 + x, ty * 8 + y] for y in range(8) for x in range(8)]


def pack_palettes(tile_sets, count, size=15):
    """Groups color sets into count palettes of size colors, each set inside one; None if they don't fit."""
    groups = []
    for s in sorted(tile_sets, key=len, reverse=True):
        best = None
        for g in groups:
            u = g | s
            if len(u) <= size and (best is None or len(u) < len(best[1])):
                best = (g, u)
        if best:
            groups[groups.index(best[0])] = best[1]
        elif len(groups) < count:
            groups.append(set(s))
        else:
            return None
    return groups


# --------------------------------------------------------------------------------------------- the background
def background():
    """The Hoenn sea of the mockups, repeating every 64 pixels across so that its tiles repeat."""
    random.seed(4)
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    vgrad(img, Image.new("L", (W, H), 255), (232, 248, 240), (150, 220, 226), 0, 110, bands=10)
    # the sun, its rays and two clouds
    sx, sy = 216, 30
    for rr, c in ((24, (250, 250, 222)), (18, (255, 246, 200)), (12, (255, 236, 150))):
        d.ellipse((sx - rr, sy - rr, sx + rr, sy + rr), fill=c)
    for cx, cy, s in ((40, 34, 1.0), (128, 24, 0.8)):
        for dx, dy, r in ((0, 0, 9), (10, -4, 11), (22, 0, 9), (11, 4, 8)):
            d.ellipse((cx + dx * s - r * s, cy + dy * s - r * s, cx + dx * s + r * s, cy + dy * s + r * s),
                      fill=(255, 255, 255))
        d.line((cx - 8 * s, cy + 7 * s, cx + 30 * s, cy + 7 * s), fill=(214, 238, 240))
    layers = [(100, (120, 206, 214)), (116, (92, 188, 204)), (132, (70, 168, 194)), (148, (54, 148, 182)),
              (164, (42, 126, 168)), (180, (34, 106, 150))]
    for k, (y0, c) in enumerate(layers):
        ph = k * 1.3
        amp = 2 + k * 0.5
        pts = [(x, round(y0 + amp * math.sin(2 * math.pi * x / 64 + ph))) for x in range(-2, W + 3)]
        d.polygon(pts + [(W + 2, H), (-2, H)], fill=c)
        d.line(pts, fill=lighter(c, 0.45))
        for x in range((k * 23) % 64, W, 64):
            yy = round(y0 + amp * math.sin(2 * math.pi * x / 64 + ph))
            d.arc((x - 6, yy - 1, x + 6, yy + 5), 200, 340, fill=(250, 255, 255))
    for k in range(6):
        x, y = (k * 37) % 64, 108 + k * 13
        for rep in range(0, W, 64):
            sparkle(img, x + rep, y, (255, 255, 255), 1)
    return img.point(lambda v: (v >> 3) << 3 | (v >> 5))


# --------------------------------------------------------------------------------------------- the buttons
def slash_icon(img, cx, cy):
    d = ImageDraw.Draw(img)
    for k in (-7, 0, 7):
        pts = [(cx + k - 6, cy + 11), (cx + k + 7, cy - 11)]
        d.line(pts, fill=(120, 30, 20), width=5)
        d.line(pts, fill=(255, 250, 236), width=3)
        d.line((cx + k - 5, cy + 9, cx + k + 6, cy - 9), fill=(255, 214, 150), width=1)


def attack_button(img, box):
    x0, y0, x1, y1 = box
    color = (226, 76, 58)
    panel(img, box, 12, color, CREAM_T, CREAM_B, bw=4, shadow=(20, 70, 90), inner_line=lighter(color, 0.6))
    stripes(img, (x0 + 4, y0 + 4, x1 - 4, y1 - 4), 8, darker(color, 0.1), alpha=16, step=5)
    gloss(img, (x0 + 4, y0 + 4, x1 - 4, y1 - 4), 8, alpha=70)
    cy = (y0 + y1) // 2
    badge(img, x0 + 40, cy, 22, (236, 96, 64))
    slash_icon(img, x0 + 40, cy)
    F.draw_grad(img, (x0 + 62 + x1) // 2, cy - 19, "ATTAQUE", (255, 214, 120), (232, 72, 40), (96, 24, 16),
                shadow=(150, 60, 40), scale=2, center=True)
    FM.draw(img, (x0 + 62 + x1) // 2, cy + 20, "Choisis une capacité", (150, 70, 50), (246, 214, 190), center=True)


def back_icon(img, x, y):
    ImageDraw.Draw(img).polygon([(x - 6, y), (x, y - 6), (x, y - 2), (x + 6, y - 2), (x + 6, y + 2), (x, y + 2),
                                 (x, y + 6)], fill=(250, 250, 250), outline=(24, 40, 70))


def small_button(img, box, color, label, icon, font=None):
    x0, y0, x1, y1 = box
    panel(img, box, 9, color, CREAM_T, CREAM_B, bw=3, shadow=None)
    gloss(img, (x0 + 3, y0 + 3, x1 - 3, y1 - 3), 6, alpha=60)
    cy = (y0 + y1) // 2
    badge(img, x0 + 14, cy, 8, color)
    icon(img, x0 + 14, cy)
    font = font or (F if F.width(label) <= x1 - x0 - 34 else FM)
    font.draw(img, (x0 + 26 + x1) // 2, cy - font.ch // 2, label, darker(color, 0.62), lighter(color, 0.55),
              center=True)


ICONS = {
    "SAC": lambda im, x, y: bag_icon(im, x, y, 0.7, (250, 190, 80)),
    "FUITE": lambda im, x, y: run_icon(im, x + 2, y + 1),
    "POKÉMON": lambda im, x, y: pokeball(im, x, y, 6),
    "RETOUR": back_icon,
    "SHOOTER": lambda im, x, y: pokeball(im, x, y, 5, (240, 170, 60)),
    "DÉPL.": lambda im, x, y: ImageDraw.Draw(im).polygon([(x - 6, y - 3), (x + 2, y - 3), (x + 2, y - 6), (x + 7, y),
                                                         (x + 2, y + 6), (x + 2, y + 3), (x - 6, y + 3)],
                                                        fill=(250, 250, 250), outline=(70, 40, 10)),
}


def move_button(img, box, color, enabled=True):
    x0, y0, x1, y1 = box
    if not enabled:
        panel(img, box, 10, (120, 170, 180), (214, 236, 234), (190, 220, 222), bw=4, shadow=(20, 70, 90))
        return
    panel(img, box, 10, color, CREAM_T, CREAM_B, bw=4, shadow=(20, 70, 90))
    stripes(img, (x0 + 4, y0 + 4, x1 - 4, y1 - 4), 7, darker(color, 0.1), alpha=14)
    gloss(img, (x0 + 4, y0 + 4, x1 - 4, y1 - 4), 7, alpha=55)


# --------------------------------------------------------------------------------------------- BG 5
MOVE_BOXES = [(3, 33, 124, 78), (131, 33, 252, 78), (3, 81, 124, 126), (131, 81, 252, 126)]
NEUTRAL = (150, 150, 150)


def type_colors():
    """Each move type's color, from its Black 2 palette (index 8, the frame's brightest)."""
    out = {}
    for n in range(464, 481):
        lines = git_bytes(f"res/graphics/btlv/{n}.pal").decode().splitlines()
        c = tuple(int(v) for v in lines[3 + 8].split())
        if max(c) - min(c) < 24:
            c = (196, 176, 128)
        out[n] = lighter(c, 0.05) if n != 464 else (176, 168, 128)
    return out


def build_bg5(tiles, palette):
    bg = background()
    # The command window: the background and the ATTAQUE button
    command = bg.copy()
    attack_box = (10, 22, 246, 118)
    attack_button(command, attack_box)
    # The move window, once with a neutral color (its tiles) and once per type (the type palettes)
    def moves_image(color, enabled=True):
        im = bg.copy()
        for box in MOVE_BOXES:
            move_button(im, box, color, enabled)
        return im
    neutral = moves_image(NEUTRAL)
    # Background palettes: every background tile's colors, packed into four palettes
    bg_sets = {}
    for ty in range(24):
        for tx in range(32):
            bg_sets[(tx, ty)] = frozenset(tile_colors(bg, tx, ty))
    groups = None
    for n in (60, 56, 52, 48, 44, 40, 36, 32):
        pal = quantize([c for s in bg_sets.values() for c in s], n)
        mapped = {k: frozenset(pal[nearest(c, pal)] for c in s) for k, s in bg_sets.items()}
        groups = pack_palettes(set(mapped.values()), len(BG_ROWS))
        if groups:
            break
    if not groups:
        raise SystemExit("the background doesn't fit four palettes")
    bg_pals = [sorted(g) for g in groups]
    for row, g in zip(BG_ROWS, bg_pals):
        palette[row] = [(0, 0, 0)] + g + [(0, 0, 0)] * (15 - len(g))
    # The ATTAQUE button's tiles: its own palette
    attack_tiles = set(tiles_of(command, attack_box[0] - 1, attack_box[1] - 1, attack_box[2] + 4, attack_box[3] + 5))
    middle = {t for t in attack_tiles if 3 <= t[0] <= 29 and 5 <= t[1] <= 12}
    rim = attack_tiles - middle
    attack_pal = quantize([c for t in rim for c in tile_colors(command, *t)], 15)
    middle_pal = quantize([c for t in middle for c in tile_colors(command, *t)], 15)
    palette[ATTACK_ROW] = [(0, 0, 0)] + attack_pal + [(0, 0, 0)] * (15 - len(attack_pal))
    palette[ATTACK_ROW_2] = [(0, 0, 0)] + middle_pal + [(0, 0, 0)] * (15 - len(middle_pal))
    # The move buttons: indices from the neutral drawing
    move_tiles = set()
    for box in MOVE_BOXES:
        move_tiles |= set(tiles_of(neutral, box[0] - 1, box[1] - 1, box[2] + 4, box[3] + 5))
    neutral_pal = quantize([c for t in move_tiles for c in tile_colors(neutral, *t)], 15)

    def encode(img, tx, ty, pal, row):
        idx = [nearest(c, pal) + 1 for c in tile_colors(img, tx, ty)]
        return tiles.add(idx) | (row << 12)

    def bg_entry(tx, ty):
        need = mapped[(tx, ty)]
        for row, g in zip(BG_ROWS, bg_pals):
            if need <= set(g):
                return encode(bg, tx, ty, g, row)
        raise SystemExit(f"no palette for background tile {tx}, {ty}")

    bg_entries = {(tx, ty): bg_entry(tx, ty) for ty in range(24) for tx in range(32)}
    command_entries = dict(bg_entries)
    for t in rim:
        command_entries[t] = encode(command, *t, attack_pal, ATTACK_ROW)
    for t in middle:
        command_entries[t] = encode(command, *t, middle_pal, ATTACK_ROW_2)
    move_entries = dict(bg_entries)
    move_index = {}
    for t in move_tiles:
        # which button's palette row: by the tile's position
        tx, ty = t
        k = (1 if tx * 8 + 4 >= 128 else 0) + (2 if ty * 8 + 4 >= 80 else 0)
        move_entries[t] = encode(neutral, tx, ty, neutral_pal, MOVE_ROWS[k])
        move_index[t] = [nearest(c, neutral_pal) + 1 for c in tile_colors(neutral, tx, ty)]
    # each type's palette: the mean color of each index in that type's drawing
    def type_palette(img):
        sums = [[0, 0, 0, 0] for _ in range(16)]
        for t, idx in move_index.items():
            for c, i in zip(tile_colors(img, *t), idx):
                s = sums[i]
                s[0] += c[0]; s[1] += c[1]; s[2] += c[2]; s[3] += 1
        return [q5((s[0] // s[3], s[1] // s[3], s[2] // s[3])) if s[3] else (0, 0, 0) for s in sums]
    for n, color in type_colors().items():
        write_pal16(BTLV / f"{n}.pal", type_palette(moves_image(color)))
    write_pal16(BTLV / "463.pal", type_palette(moves_image(NEUTRAL, enabled=False)))
    for k, row in enumerate(MOVE_ROWS):
        palette[row] = type_palette(moves_image((176, 168, 128)))

    windows = {"command": command_entries, "moves": move_entries, "plain": bg_entries}
    # Every BG 5 map: the command window at (0, 0), the move window at (256, 192), the background elsewhere
    for number in range(372, 380):
        data, o, w, h, entries = read_map(number)
        layout = {(0, 0): "command" if number in (372, 373, 374) else "plain", (32, 0): "plain",
                  (0, 24): "plain", (32, 24): "moves" if number in (372, 379) else "plain"}
        if number == 376:
            continue  # the rotation's screen keeps Black 2's art
        for (wx, wy), kind in layout.items():
            src = windows[kind]
            for ty in range(24):
                for tx in range(32):
                    entries[entry_index(wx + tx, wy + ty, w)] = src[(tx, ty)]
        for ty in range(48, 64):
            for tx in range(64):
                entries[entry_index(tx, ty, w)] = bg_entries[(tx % 32, ty % 24)]
        write_map(number, data, o, entries)


def write_pal16(path, colors):
    lines = ["JASC-PAL", "0100", "16"] + ["{} {} {}".format(*c) for c in colors]
    path.write_text("\n".join(lines) + "\n")


# --------------------------------------------------------------------------------------------- BG 4
def bg4_buttons(number):
    """The bottom buttons of a BG 4 map: (window x, box, color, label)."""
    shooter = number in (363, 369, 370, 371)
    back_middle = number in (364, 365, 370, 371)
    shift = number in (362, 363, 365, 371)
    out = [(0, (2, 146, 82, 188), "amber", "SHOOTER" if shooter else "SAC"),
           (0, (88, 152, 168, 190), "blue", "RETOUR" if back_middle else "FUITE")]
    if number != 367:
        out.append((0, (174, 146, 254, 188), "green", "POKÉMON"))
    out.append((256, (174, 146, 254, 188), "blue", "RETOUR"))
    if shift:
        out[2] = (0, (174, 146, 254, 188), "green", "POKÉMON")
    return out


YES_BOX, NO_BOX = (8, 36, 247, 77), (8, 84, 247, 125)


def check_icon(img, x, y):
    ImageDraw.Draw(img).line([(x - 5, y), (x - 1, y + 4), (x + 6, y - 5)], fill=(255, 252, 238), width=3)


def cross_icon(img, x, y):
    d = ImageDraw.Draw(img)
    d.line((x - 4, y - 4, x + 4, y + 4), fill=(255, 252, 238), width=3)
    d.line((x - 4, y + 4, x + 4, y - 4), fill=(255, 252, 238), width=3)


def yes_no_window():
    """The Yes / No screen (map 375, window 256,192): two wide cream buttons over the sea; the game writes the two
    choices at y 40 and 88, centered. Yes keeps Black 2's palette row 2 (amber) and No row 3 (green), the rows the
    press flash lights."""
    im = background()
    # a deep teal tray under the buttons, so that their tiles repeat across (358.png has few tiles left)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 32, 255, 127), fill=(34, 52, 60))
    for box, color, icon in ((YES_BOX, "amber", check_icon), (NO_BOX, "green", cross_icon)):
        c = BUTTON_COLORS[color]
        panel(im, box, 9, c, CREAM_T, CREAM_B, bw=3, shadow=None)
        cy = (box[1] + box[3]) // 2
        d.ellipse((box[0] + 10, cy - 12, box[0] + 34, cy + 12), fill=(34, 52, 60))
        d.ellipse((box[0] + 12, cy - 10, box[0] + 32, cy + 10), fill=c)
        icon(im, box[0] + 22, cy)
    return im


def yes_no_tiles(rows):
    """The tiles of each Yes / No button: tile rows 4-9 and 10-15 of the window, all 32 columns."""
    return {"amber": [(tx, ty) for ty in range(4, 10) for tx in range(32)],
            "green": [(tx, ty) for ty in range(10, 16) for tx in range(32)]}


def build_bg4(tiles, palette):
    yes_no = yes_no_window()
    yes_no_sets = yes_no_tiles(None)
    drawings = {}
    for number in (361, 362, 363, 364, 365, 367, 369, 370, 371):
        im = Image.new("RGB", (512, 192), (255, 0, 255))
        for wx, box, color, label in bg4_buttons(number):
            b = (wx + box[0], box[1], wx + box[2], box[3])
            small_button(im, b, BUTTON_COLORS[color], label, ICONS[label])
        drawings[number] = im
    # each color's palette from all its buttons' pixels
    pals = {}
    for color, row in BUTTON_ROWS.items():
        colors = []
        for number, im in drawings.items():
            px = im.load()
            for wx, box, c, label in bg4_buttons(number):
                if c != color:
                    continue
                for y in range(box[1], box[3] + 1):
                    for x in range(wx + box[0], wx + box[2] + 1):
                        if px[x, y] != (255, 0, 255):
                            colors.append(px[x, y])
        for t in yes_no_sets.get(color, ()):
            colors += tile_colors(yes_no, *t)
        pals[color] = quantize(colors, 15)
        palette[row] = [(0, 0, 0)] + pals[color] + [(0, 0, 0)] * (15 - len(pals[color]))
    for number, im in drawings.items():
        data, o, w, h, entries = read_map(number)
        entries = [0] * len(entries)
        for wx, box, color, label in bg4_buttons(number):
            for tx, ty in tiles_of(im, wx + box[0], box[1], wx + box[2] + 1, box[3] + 1):
                cols = tile_colors(im, tx, ty)
                pal = pals[color]
                idx = [0 if c == (255, 0, 255) else nearest(c, pal) + 1 for c in cols]
                if any(idx):
                    entries[entry_index(tx, ty, w)] = tiles.add(idx) | (BUTTON_ROWS[color] << 12)
        write_map(number, data, o, entries)
    # the Yes / No window of map 375 (already written by build_bg5 with the plain background)
    data = (BTLV / "375.nscr").read_bytes()
    o = struct.unpack_from("<H", data, 12)[0]
    w = struct.unpack_from("<H", data, o + 8)[0]
    size = struct.unpack_from("<I", data, o + 16)[0]
    entries = list(struct.unpack_from(f"<{size // 2}H", data, o + 20))
    for color, ts in yes_no_sets.items():
        for tx, ty in ts:
            idx = [nearest(c, pals[color]) + 1 for c in tile_colors(yes_no, tx, ty)]
            entries[entry_index(32 + tx, 24 + ty, w)] = tiles.add(idx) | (BUTTON_ROWS[color] << 12)
    write_map(375, data, o, entries)


# --------------------------------------------------------------------------------------------- BG 7
BALL_ROWS = (0, 1, 5, 14, 2, 3, 4, 7, 8)  # rows that stay put while the ball shows (not the move types' 9-12)


def build_ball(palette):
    """The standby ball (BG 7, 381.png 8 bits a pixel with the whole palette, map 382 512x512): a Hoenn Poké Ball,
    coral top and cream bottom like the ATTAQUE button, in a sea-blue ring. Black 2 scales it from a third of its
    size, on the backdrop, to the whole screen before the buttons show. Drawn as a left half mirrored, so the right
    half's tiles are the left's flipped. Its colors are the nearest of the palette rows above (indices 0 and 16 are
    transparent / black)."""
    S = 512
    big = Image.new("RGBA", (S * 2, S * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    c = S  # center, at 2x
    outline = (24, 58, 70)
    def disk(r, fill):
        d.ellipse((c - r, c - r, c + r, c + r), fill=fill)
    disk(470, (24, 58, 70))
    disk(462, (54, 148, 182))
    disk(440, (92, 188, 204))
    disk(428, outline)
    disk(420, (255, 252, 238))
    # coral top half with a soft vertical shade
    top = Image.new("RGBA", big.size, (0, 0, 0, 0))
    td = ImageDraw.Draw(top)
    for y in range(c - 420, c):
        t = (y - (c - 420)) / 420
        td.line((0, y, S * 2, y), fill=lerp((246, 120, 92), (214, 62, 46), t) + (255,))
    m = Image.new("L", big.size, 0)
    ImageDraw.Draw(m).pieslice((c - 420, c - 420, c + 420, c + 420), 180, 360, fill=255)
    big.paste(top, (0, 0), m)
    # cream bottom shade
    bot = Image.new("RGBA", big.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(bot)
    for y in range(c, c + 420):
        t = (y - c) / 420
        bd.line((0, y, S * 2, y), fill=lerp((255, 252, 238), (232, 216, 184), t) + (255,))
    m = Image.new("L", big.size, 0)
    ImageDraw.Draw(m).pieslice((c - 420, c - 420, c + 420, c + 420), 0, 180, fill=255)
    big.paste(bot, (0, 0), m)
    # a gloss arc on the top half
    d.arc((c - 380, c - 380, c + 380, c + 380), 200, 250, fill=(255, 190, 160), width=18)
    # the band and the button
    d.rectangle((c - 424, c - 18, c + 424, c + 18), fill=outline)
    d.line((c - 418, c - 12, c + 418, c - 12), fill=(54, 148, 182), width=4)
    disk(104, outline)
    disk(92, (54, 148, 182))
    disk(80, outline)
    disk(70, (255, 252, 238))
    disk(46, (232, 216, 184))
    disk(40, (255, 252, 238))
    d.arc((c - 62, c - 62, c + 62, c + 62), 200, 260, fill=(255, 255, 255), width=8)
    img = big.resize((S, S), Image.LANCZOS)
    # mirror the left half
    left = img.crop((0, 0, S // 2, S))
    img.paste(left.transpose(Image.FLIP_LEFT_RIGHT), (S // 2, 0))
    allowed = [(r * 16 + i, palette[r][i]) for r in BALL_ROWS for i in range(1, 16)]
    cache = {}
    def index(p):
        if p[3] < 128:
            return 0
        k = p[:3]
        if k not in cache:
            cache[k] = min(allowed, key=lambda a: sum((x - y) ** 2 for x, y in zip(k, a[1])))[0]
        return cache[k]
    px = img.load()
    ind = [[index(px[x, y]) for x in range(S)] for y in range(S)]
    sheet = Image.open(io.BytesIO(git_bytes("res/graphics/btlv/381.png")))
    out = Image.new("P", sheet.size, 0)
    out.putpalette(sheet.getpalette())
    op = out.load()
    seen, nxt, entries = {}, 0, []
    for ty in range(S // 8):
        for tx in range(S // 8):
            rows = tuple(tuple(ind[ty * 8 + y][tx * 8:tx * 8 + 8]) for y in range(8))
            var = {0: rows, 1: tuple(r[::-1] for r in rows), 2: rows[::-1], 3: tuple(r[::-1] for r in rows[::-1])}
            for f, v in var.items():
                if v in seen:
                    entries.append(seen[v] | (f << 10))
                    break
            else:
                if nxt >= 1024:
                    raise SystemExit("the ball has more than 1024 tiles")
                bx, by = (nxt % 32) * 8, (nxt // 32) * 8
                for y in range(8):
                    for x in range(8):
                        op[bx + x, by + y] = rows[y][x]
                seen[rows] = nxt
                entries.append(nxt)
                nxt += 1
    out.save(BTLV / "381.png")
    data = git_bytes("res/graphics/btlv/382.nscr")
    o = struct.unpack_from("<H", data, 12)[0]
    write_map(382, data, o, entries)
    print(f"ui battle touch: standby ball in {nxt} tiles")


def cursor_colors():
    """The key cursor's corners (OBJ characters 424.png, palette 421.pal row 0): Black 2's red (14) and pink (15)
    become the coral of the field menu's cursor."""
    lines = git_bytes("res/graphics/btlv/421.pal").decode().splitlines()
    lines[3 + 14] = "232 88 64"
    lines[3 + 15] = "255 172 140"
    (BTLV / "421.pal").write_text("\n".join(lines) + "\n")


def main():
    cursor_colors()
    tiles = TileSet()
    lines = git_bytes("res/graphics/btlv/360.pal").decode().splitlines()
    palette = {r: [tuple(int(v) for v in lines[3 + r * 16 + i].split()) for i in range(16)] for r in range(15)}
    build_bg5(tiles, palette)
    build_bg4(tiles, palette)
    tiles.save()
    build_ball(palette)
    # the backdrop (palette 0, color 0) shows only where nothing is drawn: the sea's deep blue
    palette[0][0] = (34, 106, 150)
    out = lines[:3] + ["{} {} {}".format(*palette[r][i]) for r in range(15) for i in range(16)] + lines[3 + 240:]
    (BTLV / "360.pal").write_text("\n".join(out) + "\n")
    print(f"ui battle touch: {tiles.next - KEEP_TILES} new tiles, {tiles.next} of 1024")


if __name__ == "__main__":
    main()
