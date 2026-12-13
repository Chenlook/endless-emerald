"""Endless Emerald: helpers to redraw a whole 2D screen of the game (one character sheet, its palette, its maps) from
drawings made with exact palette colors, as the GBA's screens were: each screen script picks its palette rows, draws
each map in RGB with those colors only, and this module turns the drawings into 4-bit tiles (deduplicated with flips)
and map entries.

Used by ui_battle_bag.py and ui_battle_party.py."""
import io
import struct
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = "6c0346f42"
MAGENTA = (255, 0, 255)  # transparent in drawings: color 0 of the row


def git_bytes(path):
    return subprocess.run(["git", "show", f"{ORIGINAL}:{path}"], cwd=ROOT, check=True, capture_output=True).stdout


def q5(c):
    return tuple((v >> 3) << 3 | (v >> 5) for v in c[:3])


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


class Palette:
    """A 256-color JASC palette read from the original, whose rows a screen script replaces."""

    def __init__(self, path):
        self.path = path
        lines = git_bytes(path).decode().splitlines()
        self.header = lines[:3]
        self.colors = [tuple(int(v) for v in line.split()) for line in lines[3:]]

    def set_row(self, row, colors):
        """colors: the row's 15 colors after color 0 (shorter lists are padded with black)."""
        colors = [q5(c) for c in colors]
        if len(colors) > 15:
            raise SystemExit(f"row {row} has {len(colors)} colors")
        self.colors[row * 16 + 1:row * 16 + 16] = colors + [(0, 0, 0)] * (15 - len(colors))

    def row(self, row):
        return self.colors[row * 16:row * 16 + 16]

    def save(self):
        lines = self.header + ["{} {} {}".format(*c) for c in self.colors]
        (ROOT / self.path).write_text("\n".join(lines) + "\n")


class Sheet:
    """A fresh 256-pixel-wide sheet of 4-bit tiles; tile 0 stays empty."""

    def __init__(self, path, keep=1):
        self.path = path
        original = Image.open(io.BytesIO(git_bytes(path)))
        self.image = Image.new("P", original.size, 0)
        self.image.putpalette(original.getpalette())
        if keep > 1:
            self.image.paste(original.crop((0, 0, 256, ((keep + 31) // 32) * 8)), (0, 0))
        self.px = self.image.load()
        self.capacity = (original.size[0] // 8) * (original.size[1] // 8)
        self.index = {tuple([(0,) * 8] * 8): 0}
        self.next = keep

    def add(self, rows):
        rows = tuple(tuple(r) for r in rows)
        variants = {0: rows, 1: tuple(r[::-1] for r in rows), 2: rows[::-1], 3: tuple(r[::-1] for r in rows[::-1])}
        for flip, v in variants.items():
            if v in self.index:
                return self.index[v] | (flip << 10)
        if self.next >= self.capacity:
            raise SystemExit(f"{self.path} is full")
        t = self.next
        self.next += 1
        cols = self.image.size[0] // 8
        bx, by = (t % cols) * 8, (t // cols) * 8
        for y in range(8):
            for x in range(8):
                self.px[bx + x, by + y] = rows[y][x]
        self.index[rows] = t
        return t

    def save(self):
        self.image.save(ROOT / self.path)


def read_map(path):
    data = git_bytes(path)
    o = struct.unpack_from("<H", data, 12)[0]
    w, h = struct.unpack_from("<HH", data, o + 8)
    size = struct.unpack_from("<I", data, o + 16)[0]
    return data, o, w, h, list(struct.unpack_from(f"<{size // 2}H", data, o + 20))


def entry_index(x, y, w):
    """The entry of tile (x, y) of a map w pixels wide (512-wide maps are in 32x32 blocks)."""
    if w <= 256:
        return y * (w // 8) + x
    return ((y // 32) * (w // 256) + x // 32) * 1024 + (y % 32) * 32 + x % 32


def encode(sheet, img, row_colors, row, box=None, default_row=None):
    """The map entries of an RGB drawing: each pixel is the index of its exact color in row_colors (a row's 16
    colors; MAGENTA is 0). A tile whose colors aren't all in the row raises. Returns {(tx, ty): entry}."""
    lookup = {c: i for i, c in enumerate(row_colors) if i}
    lookup[MAGENTA] = 0
    px = img.load()
    w, h = img.size
    x0, y0, x1, y1 = box or (0, 0, w, h)
    out = {}
    for ty in range(y0 // 8, (y1 + 7) // 8):
        for tx in range(x0 // 8, (x1 + 7) // 8):
            rows = []
            for y in range(8):
                r = []
                for x in range(8):
                    c = px[tx * 8 + x, ty * 8 + y]
                    if c not in lookup:
                        c = q5(c)
                    if c not in lookup:
                        raise SystemExit(f"color {c} at {tx * 8 + x},{ty * 8 + y} isn't in row {row}")
                    r.append(lookup[c])
                rows.append(r)
            out[(tx, ty)] = sheet.add(rows) | (row << 12)
    return out


def write_map(path, entries_by_tile):
    """Writes a map with the original's header and size, entries from {(tx, ty): entry} (others 0)."""
    data, o, w, h, entries = read_map(path)
    entries = [0] * len(entries)
    for (tx, ty), e in entries_by_tile.items():
        if tx * 8 < w and ty * 8 < h:
            entries[entry_index(tx, ty, w)] = e
    out = bytearray(data)
    struct.pack_into(f"<{len(entries)}H", out, o + 20, *entries)
    (ROOT / path).write_bytes(bytes(out))


def canvas(w, h):
    return Image.new("RGB", (w, h), MAGENTA)


# ------------------------------------------------------------------------------------------- flat drawing
def flat_panel(img, box, r, outline, rim, rim_light, rim_dark, face, face_shade, face_line=None, bw=3):
    """A GBA-like bevelled panel in flat colors: outline, a rim lit on top and shaded below, a face with a shade band
    at its bottom and a line under the rim."""
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, r, fill=outline)
    d.rounded_rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), max(1, r - 1), fill=rim_dark)
    d.rounded_rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 2), max(1, r - 1), fill=rim)
    d.line((x0 + r, y0 + 1, x1 - r, y0 + 1), fill=rim_light)
    fb = (x0 + bw, y0 + bw, x1 - bw, y1 - bw)
    fr = max(1, r - bw)
    d.rounded_rectangle(fb, fr, fill=face_shade)
    d.rounded_rectangle((fb[0], fb[1], fb[2], fb[3] - max(3, (fb[3] - fb[1]) // 5)), fr, fill=face)
    if face_line:
        d.line((fb[0] + fr, fb[1], fb[2] - fr, fb[1]), fill=face_line)
