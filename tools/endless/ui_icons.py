#!/usr/bin/env python3
"""Endless Emerald: the field menu's item icons, redrawn in full color for Hoenn.

    python3 tools/endless/ui_icons.py

Black 2's icons are neon outlines; these are small, round, shaded objects with a dark outline, like the items of
Emerald's bag but drawn for the DS: the Poké Ball (Pokémon), Hoenn's red Pokédex, Brendan's and May's bags, the
Trainer Card, the save journal, the options gear and the retire flag. Each icon file (res/graphics/field_menu/06.png
to 14.png, 32x64) holds two frames: the icon, then its selected frame, brighter with a light rim (the game bobs it).
Each icon gets its own sprite palette in 02.pal (0 to 8; 10 stays the cursor's), and its cells (21.ncer to 30.ncer,
turned into JSON with nitro_cells.py) are pointed at it for both frames.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "res/graphics/field_menu"

OUTLINE = (36, 40, 56)
RIM = (255, 250, 214)


def shade(color, amount):
    if amount >= 0:
        return tuple(int(c + (255 - c) * amount) for c in color)
    return tuple(int(c * (1 + amount)) for c in color)


class Icon:
    def __init__(self):
        self.colors = [OUTLINE]
        self.pixels = np.zeros((32, 32), np.uint8)
        self.yy, self.xx = np.mgrid[0:32, 0:32]

    def color(self, rgb):
        if rgb not in self.colors:
            self.colors.append(rgb)
        assert len(self.colors) <= 13, len(self.colors)
        return self.colors.index(rgb) + 1

    def fill(self, mask, base, light=0.35, dark=-0.25, flat=False):
        """Three tones: lit at the top left, shaded at the bottom right of the shape."""
        if flat:
            self.pixels[mask] = self.color(base)
            return
        ys, xs = np.nonzero(mask)
        if len(xs) == 0:
            return
        t = (self.xx - xs.min()) / max(1, np.ptp(xs)) + (self.yy - ys.min()) / max(1, np.ptp(ys))
        tones = np.where(t < 0.55, 0, np.where(t > 1.45, 2, 1))
        for tone, amount in ((0, light), (1, 0), (2, dark)):
            self.pixels[mask & (tones == tone)] = self.color(shade(base, amount) if amount else base)

    def circle(self, cx, cy, r):
        return (self.xx - cx) ** 2 + (self.yy - cy) ** 2 <= r * r

    def rect(self, x0, y0, x1, y1, radius=0):
        m = (self.xx >= x0) & (self.xx <= x1) & (self.yy >= y0) & (self.yy <= y1)
        if radius:
            for cx, cy in ((x0 + radius, y0 + radius), (x1 - radius, y0 + radius), (x0 + radius, y1 - radius),
                           (x1 - radius, y1 - radius)):
                corner = ((self.xx < x0 + radius) | (self.xx > x1 - radius)) & \
                         ((self.yy < y0 + radius) | (self.yy > y1 - radius))
                near = (np.abs(self.xx - cx) <= radius) & (np.abs(self.yy - cy) <= radius)
                m &= ~(corner & near & ((self.xx - cx) ** 2 + (self.yy - cy) ** 2 > radius * radius + 0.5))
        return m

    def line(self, x0, y0, x1, y1, rgb):
        n = max(abs(x1 - x0), abs(y1 - y0)) + 1
        for i in range(n):
            x = round(x0 + (x1 - x0) * i / max(1, n - 1))
            y = round(y0 + (y1 - y0) * i / max(1, n - 1))
            self.pixels[y, x] = self.color(rgb)

    def outlined(self):
        """The icon with its dark outline around every shape (index 1)."""
        out = self.pixels.copy()
        solid = out > 0
        grown = solid.copy()
        grown[1:] |= solid[:-1]
        grown[:-1] |= solid[1:]
        grown[:, 1:] |= solid[:, :-1]
        grown[:, :-1] |= solid[:, 1:]
        out[grown & ~solid] = 1
        return out


def poke_ball():
    icon = Icon()
    ball = icon.circle(16, 16, 11)
    icon.fill(ball & (icon.yy < 15), (232, 56, 48))
    icon.fill(ball & (icon.yy > 17), (240, 240, 236), light=0.4, dark=-0.18)
    icon.fill(ball & (icon.yy >= 15) & (icon.yy <= 17), OUTLINE, flat=True)
    icon.fill(icon.circle(16, 16, 4.5), OUTLINE, flat=True)
    icon.fill(icon.circle(16, 16, 3), (250, 250, 246), flat=True)
    icon.fill(icon.circle(11, 9, 1.5), (255, 190, 180), flat=True)
    return icon


def pokedex(body=(214, 52, 48)):
    icon = Icon()
    icon.fill(icon.rect(6, 4, 25, 28, 3), body)
    icon.fill(icon.rect(9, 12, 22, 21, 1), OUTLINE, flat=True)
    icon.fill(icon.rect(10, 13, 21, 20), (150, 226, 214), flat=True)
    icon.fill(icon.circle(11, 8, 2.6), (240, 246, 250), flat=True)
    icon.fill(icon.circle(11, 8, 1.8), (64, 150, 230), flat=True)
    icon.pixels[7, 10] = icon.color((240, 246, 250))
    icon.fill(icon.circle(16, 8, 1), (255, 214, 64), flat=True)
    icon.fill(icon.circle(19, 8, 1), (120, 220, 120), flat=True)
    icon.fill(icon.rect(10, 23, 14, 25), OUTLINE, flat=True)
    icon.fill(icon.rect(11, 23, 13, 25) | icon.rect(10, 24, 14, 24), (70, 70, 84), flat=True)
    icon.fill(icon.circle(20, 24, 1.5), (255, 214, 64), flat=True)
    icon.line(13, 15, 16, 15, (220, 250, 244))
    return icon


def bag(body, flap, strap):
    icon = Icon()
    icon.fill(icon.rect(7, 10, 24, 28, 4), body)
    icon.fill(icon.rect(7, 10, 24, 18, 4) & (icon.yy <= 18), flap)
    icon.fill(icon.rect(13, 16, 18, 20, 1), (250, 214, 80))
    icon.fill(icon.rect(14, 17, 17, 19), (255, 240, 160), flat=True)
    handle = icon.circle(16, 10, 5) & ~icon.circle(16, 10, 3) & (icon.yy < 10)
    icon.fill(handle, strap, flat=True)
    icon.fill(icon.rect(9, 22, 22, 23), shade(body, -0.3), flat=True)
    return icon


def trainer_card():
    icon = Icon()
    icon.fill(icon.rect(3, 8, 28, 25, 2), (78, 140, 224))
    icon.fill(icon.rect(3, 8, 28, 11, 2) & (icon.yy <= 11), (252, 206, 72), light=0.3, dark=-0.15)
    icon.fill(icon.rect(6, 14, 13, 22, 1), (244, 236, 214), flat=True)
    icon.fill(icon.circle(9.5, 16.5, 1.8), (232, 140, 96), flat=True)
    icon.fill(icon.rect(7, 19, 12, 22) & ~icon.rect(7, 22, 12, 22), (64, 120, 96), flat=True)
    for y in (15, 18, 21):
        icon.line(16, y, 25, y, (220, 236, 252))
    return icon


def journal():
    icon = Icon()
    icon.fill(icon.rect(6, 5, 25, 28, 2), (54, 112, 196))
    icon.fill(icon.rect(9, 6, 25, 27) & (icon.xx >= 23), (246, 242, 228), light=0.1, dark=-0.12)
    icon.fill(icon.rect(6, 5, 9, 28), (40, 84, 160), flat=True)
    icon.fill(icon.rect(12, 9, 21, 14, 1), (240, 236, 214), flat=True)
    icon.line(14, 11, 19, 11, (140, 150, 170))
    icon.line(14, 13, 18, 13, (140, 150, 170))
    icon.fill(icon.rect(18, 20, 20, 30) & ~(icon.yy == 30) | ((icon.yy == 30) & ((icon.xx == 18) | (icon.xx == 20))),
              (232, 64, 56), flat=True)
    icon.fill(icon.circle(16, 21, 2.2), (255, 214, 64), flat=True)
    return icon


def gear():
    icon = Icon()
    angle = np.arctan2(icon.yy - 15.5, icon.xx - 15.5)
    radius = np.sqrt((icon.yy - 15.5) ** 2 + (icon.xx - 15.5) ** 2)
    teeth = np.cos(angle * 8) > 0.2
    body = (radius <= 9.5) | ((radius <= 12.5) & teeth)
    icon.fill(body & (radius > 4.5), (120, 196, 204), light=0.35, dark=-0.3)
    icon.fill((radius <= 6.8) & (radius > 4.5), (80, 150, 166), flat=True)
    return icon


def flag():
    icon = Icon()
    icon.fill(icon.rect(8, 4, 10, 28), (170, 120, 80), light=0.3, dark=-0.2)
    wave = (icon.xx >= 11) & (icon.xx <= 26) & (icon.yy >= 5 + np.round(np.sin((icon.xx - 11) / 3.0))) & \
           (icon.yy <= 17 + np.round(np.sin((icon.xx - 11) / 3.0)))
    icon.fill(wave, (250, 250, 246), light=0.0, dark=-0.15)
    icon.fill(icon.rect(5, 27, 13, 29, 1), (120, 180, 96))
    return icon


# Each icon: the characters file, its cells file, the drawing, its sprite palette.
ICONS = [
    ("09.png", "25.ncer", poke_ball, 0),
    ("13.png", "29.ncer", pokedex, 1),
    ("14.png", "30.ncer", lambda: pokedex((236, 84, 120)), 2),
    ("07.png", "23.ncer", lambda: bag((64, 156, 92), (44, 120, 70), (40, 60, 52)), 3),
    ("08.png", "24.ncer", lambda: bag((236, 112, 56), (214, 72, 52), (120, 60, 40)), 4),
    ("12.png", "28.ncer", trainer_card, 5),
    ("10.png", "26.ncer", journal, 6),
    ("06.png", "22.ncer", gear, 7),
    ("11.png", "27.ncer", flag, 8),
]


def write_icon(png, icon, palette):
    normal = icon.outlined()
    rim_index = len(icon.colors) + 1
    selected = normal.copy()
    solid = normal > 0
    grown = solid.copy()
    grown[1:] |= solid[:-1]
    grown[:-1] |= solid[1:]
    grown[:, 1:] |= solid[:, :-1]
    grown[:, :-1] |= solid[:, 1:]
    selected[grown & ~solid] = rim_index
    sheet = np.vstack([normal, selected])
    colors = icon.colors + [RIM]
    out = Image.fromarray(sheet, "P")
    flat = [0, 0, 0]
    for rgb in colors:
        flat += list(rgb)
    out.putpalette(flat + [0] * (768 - len(flat)))
    out.save(FOLDER / png, transparency=0)
    return colors


def main():
    lines = (FOLDER / "02.pal").read_text().splitlines()
    for png, cells, draw, palette in ICONS:
        colors = write_icon(png, draw(), palette)
        for index in range(1, 16):
            r, g, b = colors[index - 1] if index - 1 < len(colors) else (0, 0, 0)
            lines[3 + palette * 16 + index] = f"{r} {g} {b}"
        source = FOLDER / cells
        target = FOLDER / f"{cells}.json"
        if source.exists():
            subprocess.run([sys.executable, str(ROOT / "tools/data/nitro_cells.py"), "edit", str(source)], check=True)
        data = json.loads(target.read_text())
        for cell in data["cells"]:
            for oam in cell["oams"]:
                oam["palette"] = palette
        target.write_text(json.dumps(data, indent=1) + "\n")
    (FOLDER / "02.pal").write_text("\n".join(lines) + "\n")
    print("ui icons: done")


if __name__ == "__main__":
    main()
