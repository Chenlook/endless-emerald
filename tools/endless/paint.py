#!/usr/bin/env python3
"""Endless Emerald: the recreated textures, painted in code at the DS's density after Emerald's colors and designs.

Each function returns a Canvas (kit3d.py). The designs follow Emerald's (the same furniture, colors and patterns),
redrawn with twice the texels, shading, highlights and wear, as Black 2's textures are drawn.
"""
import numpy as np

from kit3d import Canvas, RNG, hexc, shade

OUTLINE = hexc("383040")


def floor_tiles(base="dcd8bc", line="c4c0a2", size=64, tile=32):
    """Emerald's lab floor: large light tiles in a grid, all alike so that the pattern repeats without a seam: soft
    grout, a lit top-left edge and a shaded bottom-right one, the same small sheen mark on each tile (as Emerald's)."""
    c = Canvas(size, size, hexc(base))
    base = hexc(base)
    for ty in range(0, size, tile):
        for tx in range(0, size, tile):
            c.vgradient(tx, ty, tile, tile, shade(base, 1.03), shade(base, 0.985))
            c.hline(tx + 1, ty + 1, tile - 1, shade(base, 1.07))
            c.vline(tx + 1, ty + 1, tile - 1, shade(base, 1.05))
            c.hline(tx + 1, ty + tile - 1, tile - 1, shade(base, 0.95))
            c.vline(tx + tile - 1, ty + 1, tile - 1, shade(base, 0.96))
            c.hline(tx, ty, tile, hexc(line))
            c.vline(tx, ty, tile, hexc(line))
            for i in range(4):
                c.px(tx + 7 + i, ty + 10 - i, shade(base, 1.08))
    return c


def wood_floor(base="d8b868", size=64, plank=16):
    """Wooden planks running across (Emerald's warm house floors), soft: low-contrast joints with a lit edge, a gentle
    grain and a slightly different tone for each plank, a nail at each plank's end."""
    c = Canvas(size, size, hexc(base))
    base = hexc(base)
    tones = [1.0, 0.965, 1.02, 0.985]
    for row, y in enumerate(range(0, size, plank)):
        tone = base * tones[row % len(tones)]
        c.rect(0, y, size, plank, tone)
        for gy in range(y + 3, y + plank - 2, 4):
            start = (row * 17 + gy * 7) % size
            for i in range(size // 2):
                c.px((start + i) % size, gy, shade(tone, 0.975))
        c.hline(0, y, size, shade(tone, 1.06))
        c.hline(0, y + plank - 1, size, shade(base, 0.86))
        joint = (row * 37 + 11) % size
        c.vline(joint, y + 1, plank - 2, shade(base, 0.86))
        c.vline((joint + 1) % size, y + 1, plank - 2, shade(tone, 1.04))
        for nail in ((joint + 4) % size, (joint - 4) % size):
            c.px(nail, y + 3, shade(base, 0.78))
            c.px(nail, y + plank - 4, shade(base, 0.78))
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


def fridge(w=32, h=64):
    """Emerald's white fridge: two doors, chrome handles."""
    c = Canvas(w, h, hexc("f4f4f0"))
    body = hexc("f4f4f0")
    c.vgradient(0, 0, w, h, shade(body, 1.02), shade(body, 0.88))
    split = h * 2 // 5
    c.hline(1, split, w - 2, shade(body, 0.62))
    c.hline(1, split + 1, w - 2, shade(body, 1.05))
    for y0, y1 in ((4, split - 4), (split + 5, h - 8)):
        c.rect(w - 6, y0, 2, y1 - y0, hexc("a8b0c0"))
        c.vline(w - 6, y0, y1 - y0, hexc("e8f0ff"))
    c.rect(4, split + 6, 9, 6, hexc("f0d060"))  # a note on the door
    c.frame(4, split + 6, 9, 6, hexc("c8a040"))
    c.frame(0, 0, w, h, shade(body, 0.66))
    c.rect(1, h - 4, w - 2, 3, hexc("70707c"))
    return c


def counter_top(w=64, h=32, sink=True):
    c = Canvas(w, h, hexc("e8e4dc"))
    top = hexc("e8e4dc")
    c.noise(0, 0, w, h, 1.5, 1)
    c.hline(0, 0, w, shade(top, 1.15))
    c.hline(0, h - 1, w, shade(top, 0.7))
    if sink:
        c.rect(6, 6, 26, 18, hexc("a8b0bc"))
        c.rect(8, 8, 22, 14, hexc("c8d0dc"))
        c.vgradient(9, 9, 20, 12, hexc("8890a0"), hexc("b8c4d4"))
        c.rect(17, 2, 4, 6, hexc("c0c8d8"))
        c.px(18, 2, hexc("ffffff"))
        # A cutting board and a pot
        c.bevel(38, 7, 16, 11, hexc("d8a860"), 1.2, 0.7)
        c.rect(40, 20, 10, 8, hexc("707884"))
        c.hline(40, 20, 10, hexc("a0a8b8"))
    return c


def cupboard(w=64, h=28, base="c89050", glass=False):
    """A counter's or cabinet's front: wooden doors with knobs (glass doors with plates behind)."""
    c = Canvas(w, h, shade(hexc(base), 0.75))
    base = hexc(base)
    doors = max(1, w // 16)
    dw = (w - 2) // doors
    for i in range(doors):
        x = 1 + i * dw
        c.bevel(x + 1, 2, dw - 2, h - 4, base, 1.2, 0.68)
        if glass:
            c.vgradient(x + 3, 4, dw - 6, h - 8, hexc("c8e8f0"), hexc("88b8d0"))
            for y in range(6, h - 6, 7):
                c.hline(x + 4, y + 3, dw - 8, hexc("f8f8f0"))
                c.ellipse(x + dw / 2, y + 1.5, dw / 2 - 4, 2, hexc("f8f8ff"))
            c.px(x + 4, 5, hexc("ffffff"))
        knob_x = x + dw - 5 if i % 2 == 0 else x + 3
        c.rect(knob_x, h // 2 - 1, 2, 3, hexc("f0e0a0"))
    c.hline(0, 0, w, shade(base, 1.25))
    c.hline(0, h - 1, w, shade(base, 0.45))
    return c


def window(w=32, h=24, curtains="f8f0f0"):
    """A window: frame, sky with a cloud, panes, side curtains."""
    c = Canvas(w, h, hexc("f0ece0"))
    c.vgradient(3, 3, w - 6, h - 6, hexc("88c8f0"), hexc("c8ecff"))
    c.ellipse(w * 0.4, h * 0.45, 5, 2.2, hexc("ffffff"))
    c.vline(w // 2, 3, h - 6, hexc("f0ece0"))
    c.hline(3, h // 2, w - 6, hexc("f0ece0"))
    c.frame(2, 2, w - 4, h - 4, hexc("b8b0a0"))
    c.frame(0, 0, w, h, hexc("8a8070"))
    cur = hexc(curtains)
    for x in (3, w - 7):
        c.rect(x, 3, 4, h - 6, cur)
        c.vline(x + 1, 3, h - 6, shade(cur, 0.85))
    c.rect(1, h - 3, w - 2, 2, hexc("d8d0c0"))
    return c


def tv_front(w=32, h=24):
    c = Canvas(w, h, hexc("9898a8"))
    case = hexc("9898a8")
    c.bevel(0, 0, w, h, case, 1.3, 0.7)
    c.vgradient(3, 3, w - 9, h - 6, hexc("405878"), hexc("182030"))
    for i in range(4):
        c.px(5 + i, 4 + i, hexc("8098c0"))
    c.rect(w - 5, 4, 2, 2, hexc("e04040"))
    for y in range(8, h - 4, 3):
        c.hline(w - 5, y, 3, shade(case, 0.6))
    return c


def tablecloth(w=32, h=32, base="f8c0d8"):
    c = Canvas(w, h, hexc(base))
    base = hexc(base)
    for y in range(0, h, 8):
        for x in range(0, w, 8):
            if (x // 8 + y // 8) % 2 == 0:
                c.rect(x, y, 8, 8, shade(base, 1.12))
    c.noise(0, 0, w, h, 1.5, 1)
    c.frame(0, 0, w, h, shade(base, 0.75))
    return c


def rug(w=48, h=48, base="5890d8", border="a8c8f0", corner="f0f0f8"):
    """A rug, drawn as nine parts (Room.rug stretches the middle): a light border, its corner studs."""
    c = Canvas(w, h, hexc(base))
    base = hexc(base)
    c.noise(0, 0, w, h, 2, 1)
    c.frame(0, 0, w, h, shade(base, 0.7))
    c.frame(2, 2, w - 4, h - 4, hexc(border))
    c.frame(3, 3, w - 6, h - 6, hexc(border))
    c.frame(5, 5, w - 10, h - 10, shade(base, 0.85))
    for x, y in ((0, 0), (w - 8, 0), (0, h - 8), (w - 8, h - 8)):
        c.bevel(x + 1, y + 1, 6, 6, hexc(corner), 1.1, 0.75)
    return c


def bed_top(w=32, h=64):
    """The bed seen from above: a pillow at the head, the blanket with an orange stripe."""
    c = Canvas(w, h, hexc("f8f8f8"))
    c.bevel(0, 0, w, h, hexc("c08850"), 1.2, 0.6)
    c.bevel(3, 3, w - 6, 13, hexc("fcfcff"), 1.05, 0.78)
    c.vgradient(2, 18, w - 4, h - 20, hexc("fcfcf8"), hexc("e8e8f0"))
    c.rect(2, 26, w - 4, 6, hexc("f0a040"))
    c.hline(2, 26, w - 4, hexc("f8c870"))
    c.hline(2, 31, w - 4, hexc("c87828"))
    for y in range(36, h - 4, 6):
        c.hline(4, y, w - 8, hexc("e0e0e8"))
    return c


def console(w=16, h=16, base="7060c8"):
    """A small purple game console's front (Emerald's bedroom has one)."""
    c = Canvas(w, h, hexc(base))
    base = hexc(base)
    c.bevel(0, 0, w, h, base, 1.25, 0.65)
    c.ellipse(w / 2, h / 2, 4, 4, shade(base, 0.7))
    c.rect(2, h - 4, 3, 2, hexc("e8e8f0"))
    c.rect(w - 5, h - 4, 3, 2, hexc("e8e8f0"))
    return c


def clock(size=24, rim="5878b8"):
    c = Canvas(size, size, (0, 0, 0), 0)
    c.ellipse(size / 2, size / 2, size / 2 - 0.5, size / 2 - 0.5, hexc(rim))
    c.ellipse(size / 2, size / 2, size / 2 - 3, size / 2 - 3, hexc("fcfcf4"))
    m = size // 2
    c.vline(m, 5, m - 5, hexc("303040"))
    c.hline(m, m, size // 3, hexc("303040"))
    for x, y in ((m, 3), (m, size - 4), (3, m), (size - 4, m)):
        c.px(x, y, hexc("303040"))
    return c


def picture(w=32, h=24, kind="map"):
    """A framed picture: Hoenn's map in the bedroom."""
    c = Canvas(w, h, hexc("c89858"))
    c.frame(0, 0, w, h, hexc("805830"))
    c.rect(3, 3, w - 6, h - 6, hexc("68b8e8"))
    c.ellipse(w * 0.35, h * 0.5, w * 0.2, h * 0.25, hexc("70c060"))
    c.ellipse(w * 0.68, h * 0.42, w * 0.13, h * 0.2, hexc("70c060"))
    c.ellipse(w * 0.35, h * 0.52, w * 0.08, h * 0.1, hexc("b89858"))
    c.px(int(w * 0.32), int(h * 0.6), hexc("e04040"))
    return c


def stairs_steps(w=32, h=32, base="b88850"):
    """The treads of a staircase: lit edges, dark risers (Room.stairs gives each step its own band)."""
    c = Canvas(w, h, hexc(base))
    base = hexc(base)
    c.noise(0, 0, w, h, 2.5, 1)
    c.hline(0, 0, w, shade(base, 1.3))
    c.hline(0, h - 1, w, shade(base, 0.6))
    return c


def dark(w=16, h=16, color="282028"):
    c = Canvas(w, h, hexc(color))
    return c


def hatched(w, h, base="f0c840", line="d8a828"):
    """Emerald's lab desks: a yellow top with diagonal hatching."""
    c = Canvas(w, h, hexc(base))
    base = hexc(base)
    for y in range(h):
        for x in range(w):
            if (x + y) % 6 == 0:
                c.px(x, y, hexc(line))
    c.noise(0, 0, w, h, 1.2, 1)
    c.hline(0, 0, w, shade(base, 1.25))
    c.vline(0, 0, h, shade(base, 1.15))
    c.hline(0, h - 1, w, shade(base, 0.62))
    c.vline(w - 1, 0, h, shade(base, 0.7))
    return c


def taped_box(w=32, h=32, top=False, base="e8c048"):
    """Emerald's yellow cardboard boxes, a brown tape down the middle."""
    c = Canvas(w, h, hexc(base))
    base = hexc(base)
    c.vgradient(0, 0, w, h, shade(base, 1.08), shade(base, 0.92))
    c.noise(0, 0, w, h, 2, 1)
    tape = hexc("b88830")
    if top:
        c.rect(w // 2 - 3, 0, 6, h, tape)
        c.vline(w // 2 - 3, 0, h, shade(tape, 1.2))
        c.hline(1, h // 2, w - 2, shade(base, 0.8))
    else:
        c.rect(w // 2 - 3, 0, 6, h // 2, tape)
        c.vline(w // 2 - 3, 0, h // 2, shade(tape, 1.2))
    c.frame(0, 0, w, h, shade(base, 0.6))
    c.hline(1, 1, w - 2, shade(base, 1.25))
    return c


def binder_rack(w=24, h=32):
    """A document rack: a white wire frame on a red base, a blue binder in it (top right of Emerald's lab)."""
    c = Canvas(w, h, (0, 0, 0), 0)
    c.rect(2, 2, w - 6, h - 8, hexc("4058c0"))
    c.vgradient(3, 3, w - 8, h - 10, hexc("6880e0"), hexc("3848a8"))
    c.vline(4, 3, h - 10, hexc("98a8f0"))
    c.rect(5, 8, w - 12, 4, hexc("f0f0f8"))
    c.frame(1, 1, w - 4, h - 6, hexc("f4f4f8"))
    c.frame(0, 0, w - 2, h - 4, hexc("a0a0b0"))
    c.rect(0, h - 5, w - 2, 5, hexc("e04848"))
    c.hline(0, h - 5, w - 2, hexc("f88080"))
    c.hline(0, h - 1, w - 2, hexc("902828"))
    c.rect(w - 2, 4, 2, 4, hexc("f0f0f8"))
    return c


def glass_shelf(w=64, h=48):
    """The lab's low bookcases: a white frame, two glass-fronted shelves of books, gray drawers at the foot."""
    c = Canvas(w, h, hexc("f4f4f0"))
    frame = hexc("f4f4f0")
    inner = Canvas(w - 6, 28)
    books = shelf(w - 6, 28, "e8e8f0", rows=2)
    c.paste(books, 3, 3)
    for y in (3, 16):
        for x in range(5, w - 5, 9):
            c.px(x, y + 1, hexc("ffffff"))
    c.rect(2, 33, w - 4, h - 35, hexc("8890a0"))
    for x in range(3, w - 4, (w - 6) // 2):
        c.bevel(x + 1, 35, (w - 6) // 2 - 3, h - 39, hexc("a0a8b8"), 1.2, 0.7)
        c.hline(x + 6, 35 + (h - 39) // 2, 8, hexc("606878"))
    c.frame(0, 0, w, h, shade(frame, 0.6))
    return c


def mug(size=16):
    c = Canvas(size, size, (0, 0, 0), 0)
    c.ellipse(size / 2, size / 2, size / 2 - 1, size / 2 - 1, hexc("f8f8f8"))
    c.ellipse(size / 2, size / 2, size / 2 - 3, size / 2 - 3, hexc("8a5830"))
    c.rect(size - 3, size // 2 - 1, 3, 3, hexc("f0f0f0"))
    return c


def box_front(w=32, h=16, base="e0b840"):
    """The front of a flat yellow box in a stack: its tape's end hanging down the middle."""
    c = Canvas(w, h, hexc(base))
    base = hexc(base)
    c.vgradient(0, 0, w, h, shade(base, 1.04), shade(base, 0.86))
    c.noise(0, 0, w, h, 2, 1)
    c.rect(w // 2 - 3, 0, 6, h // 2 + 1, hexc("b88830"))
    c.vline(w // 2 - 3, 0, h // 2 + 1, hexc("d0a048"))
    c.frame(0, 0, w, h, shade(base, 0.55))
    c.hline(1, 1, w - 2, shade(base, 1.22))
    return c


def coffee(size=16):
    """A cup seen from above: white rim around dark coffee, a lighter glint."""
    c = Canvas(size, size, (0, 0, 0), 0)
    c.ellipse(size / 2, size / 2, size / 2 - 0.5, size / 2 - 0.5, hexc("f4f4f8"))
    c.ellipse(size / 2, size / 2, size / 2 - 2.5, size / 2 - 2.5, hexc("5a3418"))
    c.ellipse(size / 2 - 1.5, size / 2 - 1.5, 1.5, 1, hexc("9a6a40"))
    return c


def saucer(size=16):
    c = Canvas(size, size, (0, 0, 0), 0)
    c.ellipse(size / 2, size / 2, size / 2 - 0.5, size / 2 - 0.5, hexc("d8d8e4"))
    c.ellipse(size / 2, size / 2, size / 2 - 2, size / 2 - 2, hexc("f8f8fc"))
    return c


def porcelain(w=32, h=8):
    c = Canvas(w, h, hexc("f4f4f8"))
    c.vgradient(0, 0, w, h, hexc("ffffff"), hexc("d0d0dc"))
    c.hline(0, 0, w, hexc("ffffff"))
    c.hline(0, 2, w, hexc("4a5a90"))
    return c


def switch2(w=32, h=16):
    """A Nintendo Switch 2 standing in its dock, seen from the front: dark dock, the console's screen between its two
    controllers (dark, with blue and red accents)."""
    c = Canvas(w, h, hexc("303038"))
    dock = hexc("303038")
    c.vgradient(0, 0, w, h, shade(dock, 1.2), shade(dock, 0.8))
    c.rect(0, 0, 5, h - 5, hexc("2a2a34"))
    c.vline(4, 0, h - 5, hexc("4878e0"))
    c.rect(w - 5, 0, 5, h - 5, hexc("2a2a34"))
    c.vline(w - 5, 0, h - 5, hexc("e04848"))
    c.rect(5, 0, w - 10, h - 5, hexc("101018"))
    c.vgradient(6, 1, w - 12, h - 7, hexc("3a5a90"), hexc("182038"))
    for i in range(4):
        c.px(8 + i, 2 + i, hexc("90b0e0"))
    c.px(2, 3, hexc("a0a0b0"))
    c.px(w - 3, 5, hexc("a0a0b0"))
    c.rect(0, h - 5, w, 5, dock)
    c.hline(0, h - 5, w, shade(dock, 1.5))
    c.rect(w // 2 - 3, h - 3, 6, 1, hexc("707080"))
    return c


def switch2_top(w=64, h=28):
    """A Nintendo Switch 2 lying flat, seen from above: its two controllers (dark, a blue and a red accent, sticks
    and buttons) on each side of a lit screen showing a bright game (sky, hills, a path)."""
    c = Canvas(w, h, hexc("24242c"))
    jw = 10
    for x0, accent in ((0, "38a8f0"), (w - jw, "f04848")):
        c.rect(x0, 0, jw, h, hexc("2c2c36"))
        c.vline(x0 if x0 == 0 else x0 + jw - 1, 2, h - 4, hexc("50505c"))
        inner = x0 + jw - 2 if x0 == 0 else x0 + 1
        c.vline(inner, 1, h - 2, hexc(accent))
        stick_y = 8 if x0 == 0 else 18
        c.ellipse(x0 + jw / 2, stick_y, 3, 3, hexc("101016"))
        c.ellipse(x0 + jw / 2 - 0.5, stick_y - 0.5, 1.6, 1.6, hexc("484854"))
        by = 19 if x0 == 0 else 9
        for dx, dy in ((0, -3), (0, 3), (-3, 0), (3, 0)):
            c.px(int(x0 + jw / 2 + dx), by + dy, hexc("9090a0"))
    c.rect(jw, 0, w - 2 * jw, h, hexc("101014"))
    sx, sy, sw, sh = jw + 2, 2, w - 2 * jw - 4, h - 4
    c.vgradient(sx, sy, sw, sh // 2, hexc("68b8f8"), hexc("b8e4ff"))
    c.ellipse(sx + sw * 0.3, sy + sh * 0.95, sw * 0.45, sh * 0.45, hexc("58c048"))
    c.ellipse(sx + sw * 0.8, sy + sh, sw * 0.4, sh * 0.5, hexc("48a840"))
    c.rect(sx, sy + sh - 3, sw, 3, hexc("58c048"))
    c.ellipse(sx + sw * 0.55, sy + sh * 0.8, 2, 3, hexc("f04040"))
    c.ellipse(sx + sw * 0.18, sy + 3, 2.5, 1.2, hexc("ffffff"))
    c.frame(sx - 1, sy - 1, sw + 2, sh + 2, hexc("000000"))
    for i in range(3):
        c.px(sx + sw - 3 - i, sy + 1 + i, hexc("ffffff"))
    return c


def bed_sheet(w=32, h=16):
    c = Canvas(w, h, hexc("f8f8fc"))
    c.vgradient(0, 0, w, h, hexc("ffffff"), hexc("dcdcec"))
    c.hline(0, 0, w, hexc("ffffff"))
    for x in range(3, w, 8):
        c.vline(x, 2, h - 3, hexc("e8e8f4"))
    return c


def blanket(w=32, h=48, stripe="f09838"):
    """The duvet from above: white with Emerald's stripe across its top (orange in Brendan's bed, lilac in May's),
    soft folds."""
    c = Canvas(w, h, hexc("fafafc"))
    c.vgradient(0, 0, w, h, hexc("ffffff"), hexc("e4e4f0"))
    base = hexc(stripe)
    c.rect(0, 4, w, 6, base)
    c.hline(0, 4, w, shade(base, 1.15))
    c.hline(0, 9, w, shade(base, 0.8))
    c.rect(0, 12, w, 2, shade(base, 1.1))
    for y in (22, 33, 42):
        c.hline(2, y, w - 4, hexc("dcdcea"))
        c.hline(2, y + 1, w - 4, hexc("ffffff"))
    c.frame(0, 0, w, h, hexc("c8c8d8"))
    return c


def blanket_side(w=32, h=8, stripe="f09838"):
    c = Canvas(w, h, hexc("ececf4"))
    c.vgradient(0, 0, w, h, hexc("ffffff"), hexc("d0d0e0"))
    c.rect(0, 0, 6, h, hexc(stripe))
    return c


def pillow(w=32, h=16):
    c = Canvas(w, h, hexc("ffffff"))
    c.ellipse(w / 2, h / 2, w / 2 - 0.5, h / 2 - 0.5, hexc("f4f4fa"))
    c.ellipse(w / 2 - 2, h / 2 - 2, w / 2 - 6, h / 2 - 5, hexc("ffffff"))
    c.hline(4, h - 3, w - 8, hexc("d8d8e8"))
    return c
