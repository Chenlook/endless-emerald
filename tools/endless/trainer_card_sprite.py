#!/usr/bin/env python3
"""Endless Emerald: Brice and Flora on the trainer card, in place of Black 2's Nate and Rosa.

    python3 tools/endless/trainer_card_sprite.py POKEEMERALD_DIR

The card's player picture (trainer_card.c, TrainerCard_DrawTrainer) is BG 7: 256-color characters 36.png (88x80,
110 characters at most, as the card's back reuses the rest of BG 7), placed by map 50 (boy) or 51 (girl) in the area
columns 21-30, rows 2-12. The boy reads colors 64-79 of the card's palette, the girl 80-95. The pictures are
Emerald's trainer front pictures (graphics/trainers/front_pics/brendan.png, may.png), 64x64, in columns 21-28 and
rows 3-10: the middle of the card's portrait frame. Their colors are written in every card palette (08-14, 18-23:
by version and star count).

First pass: Emerald's pictures as they are; a redraw in the DS style is still to do (see ENDLESS.md)."""
import struct
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_screen import ROOT, git_bytes, q5, read_map  # noqa: E402

GRA = "res/graphics/trainer_card_gra"
CARD_PALETTES = [8, 9, 10, 11, 12, 13, 14, 18, 19, 20, 21, 22, 23]  # 18 is also the top screen's
COLUMN, ROW = 21, 3


def main():
    emerald = Path(sys.argv[1])
    pictures = [("brendan", 64, 50), ("may", 80, 51)]
    tiles = [tuple([0] * 64)]
    index = {tiles[0]: 0}
    maps = {}
    colors = {}
    for name, base, number in pictures:
        im = Image.open(emerald / f"graphics/trainers/front_pics/{name}.png")
        pal = im.getpalette()[:48]
        colors[base] = [q5(tuple(pal[i * 3:i * 3 + 3])) for i in range(16)]
        px = im.load()
        entries = {}
        for ty in range(8):
            for tx in range(8):
                t = tuple((base + px[tx * 8 + x, ty * 8 + y]) if px[tx * 8 + x, ty * 8 + y] else 0
                          for y in range(8) for x in range(8))
                if t not in index:
                    index[t] = len(tiles)
                    tiles.append(t)
                entries[(COLUMN + tx, ROW + ty)] = index[t]
        maps[number] = entries
    if len(tiles) > 110:
        raise SystemExit(f"{len(tiles)} characters: more than the 110 of 36.png")
    original = Image.open(__import__("io").BytesIO(git_bytes(f"{GRA}/36.png")))
    sheet = Image.new("P", original.size, 0)
    sheet.putpalette(original.getpalette())
    sp = sheet.load()
    for n, t in enumerate(tiles):
        bx, by = (n % 11) * 8, (n // 11) * 8
        for i, v in enumerate(t):
            sp[bx + i % 8, by + i // 8] = v
    sheet.save(ROOT / f"{GRA}/36.png")
    for number, entries in maps.items():
        data, o, w, h, old = read_map(f"{GRA}/{number}.nscr")
        new = [0] * len(old)
        for (tx, ty), e in entries.items():
            new[ty * 32 + tx] = e
        out = bytearray(data)
        struct.pack_into(f"<{len(new)}H", out, o + 20, *new)
        (ROOT / f"{GRA}/{number}.nscr").write_bytes(bytes(out))
    for p in CARD_PALETTES:
        path = ROOT / f"{GRA}/{p:02d}.pal"
        lines = path.read_text().splitlines()
        for base, cs in colors.items():
            for i in range(1, 16):
                lines[3 + base + i] = "{} {} {}".format(*cs[i])
        path.write_text("\n".join(lines) + "\n")
    print(f"trainer card: {len(tiles)} characters")



# ------------------------------------------------------------------------------------------- the card's colors
# The card's front (33.png on 48.nscr, 256 colors) reads colors 129-188; its text, colors 1 (ink) and 2 (shadow).
# Black 2's card is a bright blue face in a light rim, with white text; the mockup's (captures/maquettes_ui/
# carte_dresseur.png) is a pale face in a navy rim with dark text. The blues are turned over along a pale-to-navy
# ramp (light becomes dark), and the text becomes navy ink with a pale shadow.
RAMP = [(0.0, (250, 252, 255)), (0.35, (226, 236, 250)), (0.6, (170, 198, 236)), (0.8, (88, 130, 200)),
        (1.0, (34, 58, 112))]


def ramp(t):
    for (t0, c0), (t1, c1) in zip(RAMP, RAMP[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            return tuple(round(a + (b - a) * k) for a, b in zip(c0, c1))
    return RAMP[-1][1]


def card_colors():
    for p in CARD_PALETTES:
        path = ROOT / f"{GRA}/{p:02d}.pal"
        lines = path.read_text().splitlines()
        original = git_bytes(f"{GRA}/{p:02d}.pal").decode().splitlines()
        lums = []
        for i in range(129, 189):
            r, g, b = (int(v) for v in original[3 + i].split())
            lums.append(0.3 * r + 0.59 * g + 0.11 * b)
        lo, hi = min(lums), max(lums)
        for i in range(129, 189):
            r, g, b = (int(v) for v in original[3 + i].split())
            if (r, g, b) in ((0, 0, 0), (255, 16, 255)):
                continue
            lum = 0.3 * r + 0.59 * g + 0.11 * b
            lines[3 + i] = "{} {} {}".format(*q5(ramp((hi - lum) / max(1, hi - lo))))
        lines[3 + 1] = "36 52 96"
        lines[3 + 2] = "190 208 234"
        # the grid behind the card (35.png on map 47, both screens: colors 0, 7 and 8): Black 2's dark greys become
        # a pale sea
        lines[3 + 0] = "{} {} {}".format(*q5((222, 240, 240)))
        lines[3 + 7] = "{} {} {}".format(*q5((200, 228, 232)))
        lines[3 + 8] = "{} {} {}".format(*q5((178, 214, 222)))
        path.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
    card_colors()
