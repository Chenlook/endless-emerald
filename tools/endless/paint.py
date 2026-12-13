#!/usr/bin/env python3
"""Endless Emerald: the recreated textures, painted in code at the DS's density after Emerald's colors and designs.

Each function returns a Canvas (kit3d.py). The designs follow Emerald's (the same furniture, colors and patterns),
redrawn with twice the texels, shading, highlights and wear, as Black 2's textures are drawn.
"""
import numpy as np

from kit3d import Canvas, RNG, hexc, shade

OUTLINE = hexc("383040")


def floor_tiles(base="dcd8bc", line="b8b498", size=64, tile=32):
    """Emerald's lab floor: large light tiles in a grid, each with a soft bevel and grain."""
    c = Canvas(size, size, hexc(base))
    base = hexc(base)
    for ty in range(0, size, tile):
        for tx in range(0, size, tile):
            tone = base * (1 + RNG.uniform(-0.02, 0.02))
            c.rect(tx, ty, tile, tile, tone)
            c.noise(tx, ty, tile, tile, 2.2, 2)
            c.hline(tx + 1, ty + 1, tile - 2, shade(tone, 1.18))
            c.vline(tx + 1, ty + 1, tile - 2, shade(tone, 1.12))
            c.hline(tx + 1, ty + tile - 2, tile - 2, shade(tone, 0.93))
            c.vline(tx + tile - 2, ty + 1, tile - 2, shade(tone, 0.95))
            c.hline(tx, ty, tile, hexc(line))
            c.vline(tx, ty, tile, hexc(line))
            # A faint sheen across each tile
            for i in range(6):
                c.px(tx + 6 + i, ty + 4 + i // 2, shade(tone, 1.1))
    return c


def wood_floor(base="d8a860", size=64):
    """Planks running across, for the houses (Emerald's warm wooden floors)."""
    c = Canvas(size, size, hexc(base))
    base = hexc(base)
    plank = 8
    for row, y in enumerate(range(0, size, plank)):
        offset = (row * 23) % size
        tone = base * (1 + RNG.uniform(-0.05, 0.04))
        c.rect(0, y, size, plank, tone)
        c.noise(0, y, size, plank, 3.0, 1)
        for x in range(0, size, 3):
            if RNG.random() < 0.35:
                c.px(x, y + int(RNG.integers(1, plank - 1)), shade(tone, 0.9))
        c.hline(0, y, size, shade(tone, 1.12))
        c.hline(0, y + plank - 1, size, shade(base, 0.68))
        for joint in (offset, (offset + 37) % size):
            c.vline(joint, y, plank, shade(base, 0.7))
            c.vline((joint + 1) % size, y + 1, plank - 2, shade(tone, 1.1))
    return c


def wall(upper="f2ecd4", lower="c8d4b0", rail="9a8a68", base="6a5a48", size=64, height=64):
    """A room's back wall: light upper wall with panel seams, a rail, a darker wainscot and a baseboard."""
    c = Canvas(size, height, hexc(upper))
    up, low = hexc(upper), hexc(lower)
    split = int(height * 0.62)
    c.vgradient(0, 0, size, split, shade(up, 0.94), shade(up, 1.04))
    c.noise(0, 0, size, split, 1.6, 2)
    for x in (0, size // 2):
        c.vline(x, 4, split - 4, shade(up, 0.9))
        c.vline(x + 1, 4, split - 4, shade(up, 1.06))
    c.rect(0, 0, size, 4, shade(up, 0.8))
    c.hline(0, 4, size, shade(up, 0.72))
    c.rect(0, split, size, 3, hexc(rail))
    c.hline(0, split, size, shade(hexc(rail), 1.25))
    c.hline(0, split + 3, size, shade(hexc(rail), 0.6))
    c.vgradient(0, split + 4, size, height - split - 10, low, shade(low, 0.88))
    for x in range(0, size, 16):
        c.vline(x, split + 5, height - split - 12, shade(low, 0.82))
        c.vline(x + 1, split + 5, height - split - 12, shade(low, 1.1))
    c.rect(0, height - 6, size, 6, hexc(base))
    c.hline(0, height - 6, size, shade(hexc(base), 1.3))
    return c


def wall_cap(color="7a7468", size=32):
    c = Canvas(size, 16, hexc(color))
    c.noise(0, 0, size, 16, 2, 2)
    c.hline(0, 0, size, shade(hexc(color), 1.25))
    return c


def wood(w, h, base="e8c060", grain=True, edge=True):
    """A light wooden top (Emerald's yellow desks)."""
    c = Canvas(w, h, hexc(base))
    base = hexc(base)
    c.noise(0, 0, w, h, 2.5, 1)
    if grain:
        for y in range(2, h - 2, 3):
            x = int(RNG.integers(0, w))
            length = int(RNG.integers(w // 4, w // 2))
            c.hline(x, y, min(length, w - x), shade(base, 0.9))
    if edge:
        c.hline(0, 0, w, shade(base, 1.3))
        c.hline(0, 1, w, shade(base, 1.12))
        c.hline(0, h - 1, w, shade(base, 0.7))
        c.vline(0, 0, h, shade(base, 1.15))
        c.vline(w - 1, 0, h, shade(base, 0.8))
    return c


def drawers(w, h, base="d8a848", count=2, handle="f8f0d0"):
    """A desk or cabinet front with drawers and handles."""
    c = Canvas(w, h, shade(hexc(base), 0.8))
    base = hexc(base)
    c.hline(0, 0, w, shade(base, 1.2))
    gap = 2
    dh = (h - gap * (count + 1)) // count
    for i in range(count):
        y = gap + i * (dh + gap)
        c.bevel(gap, y, w - 2 * gap, dh, base, 1.22, 0.7)
        c.noise(gap + 1, y + 1, w - 2 * gap - 2, dh - 2, 1.8, 1)
        hw = max(4, w // 5)
        c.bevel((w - hw) // 2, y + dh // 2 - 1, hw, 2, hexc(handle), 1.1, 0.6)
    c.hline(0, h - 1, w, shade(base, 0.5))
    return c


def panel(w, h, base="f0ece0", lines=0):
    c = Canvas(w, h, hexc(base))
    base = hexc(base)
    c.vgradient(0, 0, w, h, shade(base, 1.04), shade(base, 0.9))
    c.noise(0, 0, w, h, 1.5, 2)
    c.frame(0, 0, w, h, shade(base, 0.75))
    c.hline(1, 1, w - 2, shade(base, 1.15))
    for i in range(1, lines + 1):
        y = i * h // (lines + 1)
        c.hline(1, y, w - 2, shade(base, 0.8))
        c.hline(1, y + 1, w - 2, shade(base, 1.08))
    return c


BOOKS = ["d84848", "4870c8", "48a058", "e8b040", "8858b8", "e87838", "386890", "c83878", "58b0b0", "a0a0a0"]


def shelf(w, h, frame="f0ece0", rows=3, fill=0.9):
    """A bookshelf front: a light frame and rows of books of many colors, shaded inside."""
    c = Canvas(w, h, hexc(frame))
    frame = hexc(frame)
    c.vgradient(0, 0, w, h, shade(frame, 1.04), shade(frame, 0.92))
    side, top = 3, 4
    inner = (h - top - 3) // rows
    for r in range(rows):
        y0 = top + r * inner
        sh = inner - 3
        c.rect(side, y0, w - 2 * side, sh, hexc("4a4048"))
        c.vgradient(side, y0, w - 2 * side, 3, hexc("2a2430"), hexc("4a4048"))
        x = side + 1
        while x < w - side - 2:
            bw = int(RNG.integers(2, 5))
            if RNG.random() > fill:
                x += bw
                continue
            color = hexc(BOOKS[int(RNG.integers(0, len(BOOKS)))])
            bh = int(RNG.integers(sh - 6, sh - 1))
            by = y0 + sh - bh
            c.rect(x, by, bw, bh, color)
            c.vline(x, by, bh, shade(color, 1.3))
            c.vline(x + bw - 1, by, bh, shade(color, 0.7))
            c.hline(x, by + bh // 3, bw, shade(color, 1.4))
            c.hline(x, by + 2 * bh // 3, bw, shade(color, 0.8))
            x += bw
        c.hline(side - 1, y0 + sh, w - 2 * side + 2, shade(frame, 1.15))
        c.hline(side - 1, y0 + sh + 1, w - 2 * side + 2, frame)
        c.hline(side - 1, y0 + sh + 2, w - 2 * side + 2, shade(frame, 0.78))
    c.frame(0, 0, w, h, shade(frame, 0.7))
    return c


def cardboard(w, h, top=False):
    c = Canvas(w, h, hexc("d8a868"))
    base = hexc("d8a868")
    c.noise(0, 0, w, h, 3, 1)
    c.frame(0, 0, w, h, shade(base, 0.72))
    c.hline(1, 1, w - 2, shade(base, 1.2))
    if top:
        c.hline(1, h // 2, w - 2, shade(base, 0.7))
        c.rect(w // 2 - 3, 1, 6, h - 2, hexc("e8d8a8"))
    else:
        c.rect(1, 2, w - 2, 4, hexc("e8d8a8"))
        c.rect(w // 4, h // 2, w // 2, h // 5, hexc("f8f4e8"))
        c.frame(w // 4, h // 2, w // 2, h // 5, shade(base, 0.8))
    return c


def monitor_front(w=32, h=28):
    c = Canvas(w, h, hexc("e8e4d0"))
    case = hexc("e8e4d0")
    c.bevel(0, 0, w, h, case, 1.12, 0.72)
    c.rect(3, 3, w - 6, h - 9, shade(case, 0.6))
    c.vgradient(4, 4, w - 8, h - 11, hexc("70c8e8"), hexc("2878b0"))
    for i in range(5):
        c.px(6 + i, 5 + i, hexc("d0f0ff"))
        c.px(7 + i, 5 + i, hexc("a8e0f8"))
    for y in range(6, h - 8, 3):
        c.hline(13, y, w - 19, hexc("98d8f0"))
    c.rect(w - 8, h - 5, 4, 2, hexc("58c858"))
    c.rect(4, h - 5, 10, 2, shade(case, 0.8))
    return c


def tower_front(w=24, h=48):
    c = Canvas(w, h, hexc("eceae0"))
    case = hexc("eceae0")
    c.bevel(0, 0, w, h, case, 1.1, 0.7)
    for i, y in enumerate((5, 12)):
        c.bevel(3, y, w - 6, 5, shade(case, 0.9), 1.1, 0.6)
        c.hline(5, y + 2, w - 10, hexc("504858"))
    c.rect(w // 2 - 2, h - 14, 4, 4, hexc("70d870"))
    for y in range(h - 9, h - 3, 2):
        c.hline(4, y, w - 8, shade(case, 0.75))
    return c


def metal(w, h, base="b8bcc8", seams=8, lights=True):
    """The machine's sides: brushed metal panels with seams, a dark band and lamps."""
    c = Canvas(w, h, hexc(base))
    base = hexc(base)
    c.vgradient(0, 0, w, h, shade(base, 1.12), shade(base, 0.86))
    c.noise(0, 0, w, h, 1.5, 1)
    seg = w // seams
    for i in range(seams):
        x = i * seg
        c.vline(x, 0, h, shade(base, 0.65))
        c.vline(x + 1, 0, h, shade(base, 1.18))
        if lights:
            c.rect(x + seg // 2 - 2, h // 2 - 2, 4, 3, hexc("f0f0f0"))
            c.px(x + seg // 2 - 1, h // 2 - 2, hexc("ffffff"))
            c.hline(x + 3, h // 2 + 3, seg - 6, hexc("484c60"))
    c.rect(0, 0, w, 3, hexc("686c80"))
    c.hline(0, h - 1, w, hexc("505468"))
    return c


def disk(size, base="d0d4e0", rim="707488"):
    c = Canvas(size, size, hexc(rim))
    c.ellipse(size / 2, size / 2, size / 2 - 1, size / 2 - 1, hexc(base))
    c.ellipse(size / 2 - 3, size / 2 - 3, size / 4, size / 4, shade(hexc(base), 1.12))
    return c


def gloss(w, h, base="e03838"):
    """A glossy dome's surface (u around, v up to the top): darker at the rim, a bright window highlight."""
    c = Canvas(w, h, hexc(base))
    base = hexc(base)
    for y in range(h):
        t = y / (h - 1)  # 0 top
        c.rect(0, y, w, 1, shade(base, 1.35 - 0.6 * t))
    for x in range(w // 2 - 6, w // 2 + 2):
        for y in range(3, 9):
            c.px(x, y, hexc("fff4f0") if (x + y) % 5 else shade(base, 1.5))
    return c


def fabric(w, h, base="58b048"):
    c = Canvas(w, h, hexc(base))
    base = hexc(base)
    c.vgradient(0, 0, w, h, shade(base, 1.15), shade(base, 0.85))
    for y in range(1, h, 2):
        for x in range(y % 4 // 2, w, 2):
            c.px(x, y, shade(base, 0.94))
    c.frame(0, 0, w, h, shade(base, 0.62))
    c.hline(1, 1, w - 2, shade(base, 1.3))
    return c


def leaves(size=64, base="48a840"):
    """A potted plant's leaves, transparent around them: broad leaves from the center, shaded on their lower side."""
    c = Canvas(size, size, (0, 0, 0), 0)
    base = hexc(base)
    count = 11
    for i in range(count):
        angle = np.pi * (0.08 + 0.84 * i / (count - 1)) + RNG.uniform(-0.1, 0.1)
        length = size * RNG.uniform(0.32, 0.46)
        cx = size / 2 + np.cos(angle) * length * 0.55
        cy = size * 0.92 - np.sin(angle) * length * 0.95
        ys, xs = np.mgrid[0:size, 0:size]
        dx, dy = xs + 0.5 - cx, ys + 0.5 - cy
        ca, sa = np.cos(angle), np.sin(angle)
        along = dx * ca - dy * sa
        across = dx * sa + dy * ca
        inside = (along / (length * 0.5)) ** 2 + (across / (length * 0.17)) ** 2 <= 1
        tone = shade(base, 0.85 + 0.35 * RNG.random())
        c.a[inside, :3] = tone
        c.a[inside, 3] = 255
        lower = inside & (across > 0)
        c.a[lower, :3] = shade(tone, 0.78)
        vein = inside & (np.abs(across) < 0.6)
        c.a[vein, :3] = shade(tone, 1.25)
    # Outline
    solid = c.a[..., 3] > 0
    edge = solid & ~(np.roll(solid, 1, 0) & np.roll(solid, -1, 0) & np.roll(solid, 1, 1) & np.roll(solid, -1, 1))
    c.a[edge, :3] = shade(base, 0.5)
    return c


def pot(w=32, h=16, base="c86838"):
    c = Canvas(w, h, hexc(base))
    base = hexc(base)
    c.vgradient(0, 0, w, h, shade(base, 1.1), shade(base, 0.75))
    c.rect(0, 0, w, 3, shade(base, 1.25))
    c.hline(0, 3, w, shade(base, 0.65))
    return c


def soil(size=16):
    c = Canvas(size, size, hexc("6a4a30"))
    c.noise(0, 0, size, size, 10, 1)
    return c


def mat(w=64, h=32, base="d85050"):
    c = Canvas(w, h, hexc(base))
    base = hexc(base)
    c.noise(0, 0, w, h, 3, 1)
    c.frame(0, 0, w, h, shade(base, 0.6))
    c.frame(2, 2, w - 4, h - 4, shade(base, 1.3))
    c.frame(4, 4, w - 8, h - 8, shade(base, 0.8))
    for x in range(8, w - 8, 6):
        c.vline(x, 7, h - 14, shade(base, 0.88))
    return c


def paper(w=16, h=16, lines=True, color="fcfcf4"):
    c = Canvas(w, h, hexc(color))
    c.frame(0, 0, w, h, shade(hexc(color), 0.8))
    if lines:
        for y in range(3, h - 2, 3):
            c.hline(2, y, w - 5 - (y % 4), hexc("a0a0b8"))
    return c


def poster(w=32, h=24):
    """A research chart pinned to the wall."""
    c = paper(w, h, False)
    c.rect(2, 2, w - 4, 4, hexc("58a0d8"))
    for i, v in enumerate((6, 10, 8, 13, 11)):
        c.rect(4 + i * 5, h - 3 - v, 3, v, hexc(["e87050", "58b058", "e8b840", "5878d8", "d858a0"][i]))
    c.px(w // 2, 1, hexc("e03030"))
    return c


def book(w=16, h=8, base="d84848"):
    c = Canvas(w, h, hexc(base))
    base = hexc(base)
    c.frame(0, 0, w, h, shade(base, 0.6))
    c.hline(1, 1, w - 2, shade(base, 1.3))
    c.rect(w - 4, 1, 3, h - 2, hexc("f8f4e8"))
    return c
