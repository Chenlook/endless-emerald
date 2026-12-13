"""Endless Emerald: the toolkit of the new interface (validated by Shaïn on 13/12 from the mockups): the game's own fonts,
panels with volume (outline, a rim lit from the top, a cream face, gloss), Hoenn backgrounds and icons. The screens
are drawn in RGB with it, then cut into tiles and palettes by each screen's script."""
import json, math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageChops

ROOT = Path(__file__).resolve().parents[2]
W, H = 256, 192

def lerp(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))

def q5(c):
    return tuple((v >> 3) << 3 | (v >> 5) for v in c[:3])

def darker(c, t):
    return lerp(c, (0, 0, 0), t)

def lighter(c, t):
    return lerp(c, (255, 255, 255), t)

# ---------------------------------------------------------------------------------------------- the game's fonts
class Font:
    def __init__(self, name='00'):
        d = json.load(open(ROOT / f'res/fonts/font/{name}/font.json'))
        self.cw, self.ch = d['cellWidth'], d['cellHeight']
        sheet = Image.open(ROOT / f'res/fonts/font/{name}/glyphs.png')
        self.px = sheet.load()
        self.cols = (sheet.size[0] - 1) // (self.cw + 1)
        self.glyphs = {}
        for i, g in enumerate(d['glyphs']):
            if g['char'] not in self.glyphs:
                self.glyphs[g['char']] = (i, g)
        self.line = d['lineFeed']

    def width(self, s, scale=1):
        return sum(self.glyphs.get(c, self.glyphs['?'])[1]['advance'] for c in s) * scale

    def draw(self, img, x, y, s, color, shadow=None, scale=1, outline=None, center=False):
        if center:
            x = x - self.width(s, scale) // 2
        px = img.load()
        def plot(xx, yy, c):
            for dy in range(scale):
                for dx in range(scale):
                    X, Y = xx + dx, yy + dy
                    if 0 <= X < img.size[0] and 0 <= Y < img.size[1]:
                        px[X, Y] = c
        pts = []
        cx = x
        for ch in s:
            i, g = self.glyphs.get(ch, self.glyphs['?'])
            gx, gy = 1 + (i % self.cols) * (self.cw + 1), 1 + (i // self.cols) * (self.ch + 1)
            for yy in range(self.ch):
                for xx in range(self.cw):
                    v = self.px[gx + xx, gy + yy]
                    if v == 1:
                        pts.append((cx + (g['left'] + xx) * scale - g['left'] * scale + g['left'] * scale, y + yy * scale, 1))
                    elif v == 2 and shadow is not None and outline is None:
                        pts.append((cx + g['left'] * scale + xx * scale, y + yy * scale, 2))
            cx += g['advance'] * scale
        if outline is not None:
            letters = [(a, b) for a, b, k in pts if k == 1]
            for a, b in letters:
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                    plot(a + dx * scale, b + dy * scale, outline)
            if shadow is not None:
                for a, b in letters:
                    plot(a + scale, b + 2 * scale, shadow)
                    plot(a, b + 2 * scale, shadow)
                for a, b in letters:
                    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                        plot(a + dx * scale, b + dy * scale, outline)
            for a, b in letters:
                plot(a, b, color)
            return
        for a, b, k in pts:
            if k == 2:
                plot(a, b, shadow)
        for a, b, k in pts:
            if k == 1:
                plot(a, b, color)

    def draw_grad(self, img, x, y, s, top, bottom, outline, shadow=None, scale=1, center=False):
        """Letters with a vertical gradient, an outline and a drop shadow, for titles."""
        tmp = Image.new('RGBA', img.size, (0, 0, 0, 0))
        self.draw(tmp, x, y, s, (255, 255, 255, 255), shadow=(1, 1, 1, 255) if shadow else None, scale=scale,
                  outline=(0, 0, 0, 255), center=center)
        tp = tmp.load(); ip = img.load()
        h = self.ch * scale
        for yy in range(max(0, y - 3 * scale), min(img.size[1], y + h + 3 * scale)):
            for xx in range(img.size[0]):
                p = tp[xx, yy]
                if p[3] == 0:
                    continue
                if p[:3] == (255, 255, 255):
                    t = min(1, max(0, (yy - y - 2 * scale) / (h * 0.75)))
                    ip[xx, yy] = lerp(top, bottom, t)
                elif p[:3] == (1, 1, 1):
                    ip[xx, yy] = shadow
                else:
                    ip[xx, yy] = outline

F = Font('00')
FS = Font('01')
FM = Font('02')

# ---------------------------------------------------------------------------------------------- shapes
def rmask(size, box, r):
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).rounded_rectangle(box, r, fill=255)
    return m

def vgrad(img, mask, top, bottom, y0, y1, bands=None):
    """Fills mask with a vertical gradient (5-bit steps, as the DS shows it)."""
    g = Image.new('RGB', img.size)
    d = ImageDraw.Draw(g)
    for y in range(img.size[1]):
        t = min(1, max(0, (y - y0) / max(1, y1 - y0)))
        if bands:
            t = round(t * bands) / bands
        d.line([0, y, img.size[0], y], fill=q5(lerp(top, bottom, t)))
    img.paste(g, (0, 0), mask)

def panel(img, box, r, border, face_top, face_bottom, outline=(34, 52, 60), bw=3, shadow=(0, 0, 0, 70),
          shine=True, inner_line=None):
    """A bevelled panel: drop shadow, dark outline, a colored rim lit from the top, a face with a gradient."""
    x0, y0, x1, y1 = box
    if shadow:
        sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((x0 + 2, y0 + 3, x1 + 2, y1 + 3), r, fill=shadow)
        img.paste(sh, (0, 0), sh)
    img.paste(outline, (0, 0), rmask(img.size, box, r))
    rim = rmask(img.size, (x0 + 1, y0 + 1, x1 - 1, y1 - 1), r - 1)
    vgrad(img, rim, lighter(border, 0.35), darker(border, 0.25), y0, y1)
    face = rmask(img.size, (x0 + bw, y0 + bw, x1 - bw, y1 - bw), max(1, r - bw))
    # the face's inner edge: a darker line on top, as if the face sat inside the rim
    edge = rmask(img.size, (x0 + bw - 1, y0 + bw - 1, x1 - bw + 1, y1 - bw + 1), max(1, r - bw + 1))
    img.paste(darker(border, 0.45), (0, 0), edge)
    vgrad(img, face, face_top, face_bottom, y0 + bw, y1 - bw)
    if shine:
        d = ImageDraw.Draw(img)
        d.line((x0 + r, y0 + 1, x1 - r, y0 + 1), fill=lighter(border, 0.6))
        d.line((x0 + bw + r // 2, y0 + bw, x1 - bw - r // 2, y0 + bw), fill=lighter(face_top, 0.6))
    if inner_line:
        ImageDraw.Draw(img).rounded_rectangle((x0 + bw + 2, y0 + bw + 2, x1 - bw - 2, y1 - bw - 2),
                                              max(1, r - bw - 2), outline=inner_line)

def gloss(img, box, r, alpha=60):
    """A soft glossy band over the upper half of a shape."""
    x0, y0, x1, y1 = box
    g = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle((x0 + 2, y0 + 2, x1 - 2, y0 + (y1 - y0) // 2), max(1, r - 2),
                                        fill=(255, 255, 255, alpha))
    img.paste(g, (0, 0), g)

def stripes(img, box, r, color, alpha=24, step=4):
    """Diagonal fine stripes inside a rounded box, a subtle texture."""
    x0, y0, x1, y1 = box
    t = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(t)
    for k in range(-200, 400, step):
        d.line((x0 + k, y1, x0 + k + (y1 - y0), y0), fill=color + (alpha,))
    m = rmask(img.size, box, r)
    t.putalpha(ImageChops.multiply(t.getchannel('A'), m))
    img.paste(t, (0, 0), t)

def badge(img, cx, cy, rad, color, outline=(34, 52, 60)):
    d = ImageDraw.Draw(img)
    d.ellipse((cx - rad - 1, cy - rad - 1, cx + rad + 1, cy + rad + 1), fill=outline)
    m = Image.new('L', img.size, 0)
    ImageDraw.Draw(m).ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=255)
    vgrad(img, m, lighter(color, 0.45), darker(color, 0.2), cy - rad, cy + rad)
    d.arc((cx - rad + 2, cy - rad + 2, cx + rad - 2, cy + rad - 2), 200, 320, fill=lighter(color, 0.75))

# ---------------------------------------------------------------------------------------------- icons
def pokeball(img, cx, cy, r, top=(232, 64, 56)):
    d = ImageDraw.Draw(img)
    o = (34, 40, 48)
    d.ellipse((cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1), fill=o)
    d.pieslice((cx - r, cy - r, cx + r, cy + r), 180, 360, fill=top)
    d.pieslice((cx - r, cy - r, cx + r, cy + r), 0, 180, fill=(246, 246, 240))
    d.arc((cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2), 200, 260, fill=lighter(top, 0.6))
    d.line((cx - r, cy, cx + r, cy), fill=o, width=2 if r > 6 else 1)
    k = max(2, r // 3)
    d.ellipse((cx - k - 1, cy - k - 1, cx + k + 1, cy + k + 1), fill=o)
    d.ellipse((cx - k + 1, cy - k + 1, cx + k - 1, cy + k - 1), fill=(250, 250, 250))

def bag_icon(img, cx, cy, s=1.0, color=(236, 150, 48)):
    d = ImageDraw.Draw(img)
    o = (60, 40, 24)
    w, h = int(9 * s), int(8 * s)
    d.rounded_rectangle((cx - w, cy - h + 3, cx + w, cy + h), int(4 * s), fill=color, outline=o)
    d.arc((cx - 5 * s, cy - h - 3 * s, cx + 5 * s, cy - h + 7 * s), 180, 360, fill=o, width=2)
    d.rectangle((cx - w + 2, cy - 1, cx + w - 2, cy + 1), fill=darker(color, 0.25))
    d.rectangle((cx - 2, cy - 2, cx + 2, cy + 3), fill=(250, 226, 120), outline=o)
    d.line((cx - w + 3, cy - h + 5, cx - 2, cy - h + 5), fill=lighter(color, 0.5))

def run_icon(img, cx, cy, color=(80, 150, 230)):
    d = ImageDraw.Draw(img)
    o = (24, 40, 70)
    # a running shoe
    d.polygon([(cx - 9, cy + 1), (cx - 6, cy - 6), (cx + 1, cy - 6), (cx + 3, cy - 1), (cx + 9, cy + 1), (cx + 10, cy + 5),
               (cx - 9, cy + 5)], fill=color, outline=o)
    d.line((cx - 9, cy + 3, cx + 9, cy + 3), fill=(246, 246, 240))
    d.line((cx - 3, cy - 4, cx + 1, cy - 2), fill=lighter(color, 0.6))
    for k in range(3):
        d.line((cx - 15 - k * 2, cy - 4 + k * 3, cx - 11 - k * 2, cy - 4 + k * 3), fill=lighter(color, 0.3))

def fist_icon(img, cx, cy):
    d = ImageDraw.Draw(img)
    o = (80, 24, 20)
    c = (250, 214, 176)
    d.rounded_rectangle((cx - 8, cy - 6, cx + 7, cy + 7), 4, fill=c, outline=o)
    for k in range(4):
        d.line((cx - 7, cy - 3 + k * 3, cx + 3, cy - 3 + k * 3), fill=darker(c, 0.25))
    d.rounded_rectangle((cx + 2, cy - 7, cx + 9, cy + 1), 3, fill=lighter(c, 0.2), outline=o)
    # spark
    for a in range(0, 360, 45):
        r0, r1 = 11, 15
        d.line((cx + r0 * math.cos(math.radians(a)), cy + r0 * math.sin(math.radians(a)),
                cx + r1 * math.cos(math.radians(a)), cy + r1 * math.sin(math.radians(a))), fill=(255, 236, 120))

def emerald(img, cx, cy, s=6, color=(64, 200, 120)):
    d = ImageDraw.Draw(img)
    pts = [(cx, cy - s), (cx + s * 0.7, cy - s * 0.3), (cx + s * 0.7, cy + s * 0.3), (cx, cy + s),
           (cx - s * 0.7, cy + s * 0.3), (cx - s * 0.7, cy - s * 0.3)]
    d.polygon(pts, fill=color, outline=darker(color, 0.5))
    d.polygon([(cx, cy - s + 2), (cx + s * 0.4, cy - s * 0.2), (cx, cy), (cx - s * 0.4, cy - s * 0.2)],
              fill=lighter(color, 0.45))

def sparkle(img, x, y, c=(255, 255, 255), s=2):
    d = ImageDraw.Draw(img)
    d.line((x - s, y, x + s, y), fill=c)
    d.line((x, y - s, x, y + s), fill=c)

# ---------------------------------------------------------------------------------------------- backgrounds
SEA_SKY = ((236, 250, 244), (168, 226, 230))

def hoenn_background(variant='sea', seed=3):
    """A bright Hoenn scene: sky with sun and soft clouds, layered sea with foam and sparkles, palm fronds."""
    random.seed(seed)
    img = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(img)
    full = Image.new('L', (W, H), 255)
    vgrad(img, full, (232, 248, 240), (150, 220, 226), 0, 110, bands=14)
    # sun with rays
    sx, sy = 214, 26
    rays = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rays)
    for a in range(0, 360, 20):
        a0, a1 = math.radians(a - 4), math.radians(a + 4)
        rd.polygon([(sx, sy), (sx + 140 * math.cos(a0), sy + 140 * math.sin(a0)),
                    (sx + 140 * math.cos(a1), sy + 140 * math.sin(a1))], fill=(255, 255, 236, 46))
    img.paste(rays, (0, 0), rays)
    for rr, c in ((22, (255, 252, 226)), (16, (255, 246, 196)), (11, (255, 236, 150))):
        d.ellipse((sx - rr, sy - rr, sx + rr, sy + rr), fill=c)
    # clouds
    for cx, cy, s in ((40, 30, 1.0), (120, 18, 0.8), (88, 46, 0.6)):
        for dx, dy, r in ((0, 0, 9), (10, -4, 11), (22, 0, 9), (11, 4, 8)):
            d.ellipse((cx + dx * s - r * s, cy + dy * s - r * s, cx + dx * s + r * s, cy + dy * s + r * s),
                      fill=(255, 255, 255))
        d.line((cx - 8 * s, cy + 7 * s, cx + 30 * s, cy + 7 * s), fill=(214, 238, 240))
    # sea layers
    layers = [(96, (120, 206, 214)), (112, (92, 188, 204)), (128, (70, 168, 194)), (146, (54, 148, 182)),
              (164, (42, 126, 168)), (180, (34, 106, 150))]
    for k, (y0, c) in enumerate(layers):
        ph = random.random() * 6
        amp = 2 + k * 0.6
        pts = [(x, y0 + amp * math.sin(x / (16 + k * 3) + ph)) for x in range(-2, W + 3, 2)]
        d.polygon(pts + [(W + 2, H), (-2, H)], fill=c)
        d.line(pts, fill=lighter(c, 0.45))
        # foam caps
        for x in range(random.randint(0, 30), W, 38 + k * 6):
            yy = y0 + amp * math.sin(x / (16 + k * 3) + ph)
            d.arc((x - 6, yy - 1, x + 6, yy + 5), 200, 340, fill=(250, 255, 255))
    for _ in range(26):
        x, y = random.randint(0, W), random.randint(100, H)
        sparkle(img, x, y, (255, 255, 255), random.choice((1, 1, 2)))
    # sun reflection
    for k in range(10):
        y = 100 + k * 9
        w = 18 - k
        d.line((sx - w, y, sx + w, y), fill=(255, 250, 214))
    # palm fronds in the corners
    def frond(ox, oy, ang, length, flip=1):
        for i in range(9):
            t = i / 8
            a = math.radians(ang + flip * (-30 + t * 70))
            ex, ey = ox + math.cos(a) * length, oy + math.sin(a) * length * 0.8 + t * 10
            d.line((ox, oy, ex, ey), fill=(46, 128, 76), width=3)
            d.line((ox, oy, ex, ey - 1), fill=(84, 172, 96), width=1)
    frond(-6, 4, 20, 46)
    frond(-10, 20, 0, 40)
    return img

def status_bar(img, text_left='10:24'):
    d = ImageDraw.Draw(img)
    vgrad(img, rmask(img.size, (0, 0, W - 1, 15), 0), (40, 110, 128), (22, 74, 92), 0, 15)
    d.line((0, 15, W, 15), fill=(250, 230, 160))
    FS.draw(img, 6, 3, text_left, (246, 250, 240), (16, 50, 62))
    # battery
    d.rounded_rectangle((232, 4, 248, 11), 2, outline=(236, 246, 240))
    d.rectangle((234, 6, 244, 9), fill=(120, 230, 150))
    d.rectangle((249, 6, 250, 9), fill=(236, 246, 240))
    emerald(img, 128, 8, 5)

def finish(img):
    return img.convert('RGB').point(lambda v: (v >> 3) << 3 | (v >> 5))

def sprite(path, pal=None):
    im = Image.open(path)
    if im.mode == 'P':
        if pal:
            cols = [tuple(map(int, l.split())) for l in open(pal).read().splitlines()[3:19]]
            flat = [v for c in cols for v in c]
            im.putpalette(flat + [0] * (768 - len(flat)))
        im = im.convert('RGBA')
        px = im.load()
        bg = px[0, 0]
        for y in range(im.size[1]):
            for x in range(im.size[0]):
                if px[x, y] == bg:
                    px[x, y] = (0, 0, 0, 0)
    return im

def mon(name, which='front_single'):
    return sprite(ROOT / f'res/pokemon/{name}/{which}.png', ROOT / f'res/pokemon/{name}/normal.pal')

def mon_icon(name):
    im = Image.open(ROOT / f'res/pokemon/{name}/icon.png').convert('RGBA')
    px = im.load()
    bg = px[0, 0]
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            if px[x, y] == bg:
                px[x, y] = (0, 0, 0, 0)
    return im.crop((0, 0, 32, 32))

def item_icon(name):
    if not (ROOT / f'res/items/{name}/icon.png').exists():
        name = 'potion'
    return sprite(ROOT / f'res/items/{name}/icon.png', ROOT / f'res/items/{name}/icon.pal')

TYPE_COLORS = {'NORMAL': (176, 168, 128), 'PLANTE': (110, 196, 82), 'FEU': (240, 120, 48), 'EAU': (88, 140, 236),
               'INSECTE': (166, 184, 32), 'ÉLECTRIK': (246, 206, 48), 'VOL': (156, 140, 236),
               'POISON': (162, 72, 160), 'SOL': (222, 190, 104), 'ROCHE': (184, 160, 56), 'PSY': (246, 88, 136),
               'GLACE': (150, 216, 216), 'DRAGON': (112, 56, 248), 'TÉNÈBRES': (112, 88, 72), 'ACIER': (184, 184, 208),
               'COMBAT': (192, 48, 40), 'SPECTRE': (112, 88, 152)}

def type_pill(img, x, y, t, w=None):
    c = TYPE_COLORS[t]
    w = w or max(40, FS.width(t) + 10)
    panel(img, (x, y, x + w, y + 11), 5, c, lighter(c, 0.15), darker(c, 0.1), outline=darker(c, 0.6), bw=1,
          shadow=None, shine=False)
    FS.draw(img, x + w // 2 + 1, y + 1, t, (255, 255, 255), darker(c, 0.55), center=True)
    return w
