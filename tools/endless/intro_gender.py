#!/usr/bin/env python3
"""Endless Emerald: Brendan (Brice) and May (Flora) on the intro's boy or girl screen, in place of Nate and Rosa.

    python3 tools/endless/intro_gender.py POKEEMERALD_DIR

Black 2's screen is a 3D model (res/graphics/intro/22 for Black 2, 23 for White 2) whose two characters are flat
pictures: int_swan_m (the boy) and int_swan_f (the girl), 128x256 each, shown lit (.2) when chosen and dimmed (.1)
otherwise by the model's texture pattern animation. This draws them again from Emerald's trainer pictures
(graphics/trainers/front_pics/brendan.png and may.png, 64x64): Scale4x (EPX twice, outlines thinned back to one texel
after each pass, no new colors), then brought to the frame's width with a smooth filter that gives the DS's softer
edges, the head at the top as Black 2's pictures have it. The dimmed version is Black 2's: the same picture at ~30 % of its brightness.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from intro_professor import epx  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MODELS = [ROOT / "res/graphics/intro/22", ROOT / "res/graphics/intro/23"]
WIDTH, HEIGHT = 128, 256
OUTLINE = 15  # the trainer pictures' black
DIM = (0.282, 0.305, 0.307)  # Black 2's dimmed picture, channel by channel


def thin(a):
    """A doubled outline back to one texel: the inner texel of a pair takes the color inside it."""
    out = a.copy()
    h, w = a.shape
    p = np.pad(a, 1)
    for y in range(h):
        for x in range(w):
            if a[y, x] != OUTLINE:
                continue
            around = p[y, x + 1], p[y + 2, x + 1], p[y + 1, x], p[y + 1, x + 2]
            if 0 in around:
                continue
            if p[y + 1, x] == OUTLINE and p[y + 1, x + 2] not in (0, OUTLINE):
                out[y, x] = p[y + 1, x + 2]
            elif p[y, x + 1] == OUTLINE and p[y + 2, x + 1] not in (0, OUTLINE):
                out[y, x] = p[y + 2, x + 1]
    return out


def picture(path):
    source = Image.open(path)
    palette = np.array(source.getpalette()[:48], np.float64).reshape(16, 3)
    pixels = thin(epx(thin(epx(np.array(source)))))
    ys, xs = np.nonzero(pixels)
    pixels = pixels[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    rgba = np.zeros(pixels.shape + (4,))
    rgba[..., :3] = palette[pixels]
    rgba[..., 3] = (pixels != 0) * 255.0
    # Premultiplied, so that the filter doesn't bleed the transparent color into the edges
    rgba[..., :3] *= rgba[..., 3:] / 255
    scale = min((WIDTH - 4) / pixels.shape[1], (HEIGHT - 16) / pixels.shape[0])
    size = round(pixels.shape[1] * scale), round(pixels.shape[0] * scale)
    channels = [np.array(Image.fromarray(rgba[..., c].astype(np.float32), "F").resize(size, Image.LANCZOS))
                for c in range(4)]
    small = np.clip(np.stack(channels, -1), 0, 255)
    alpha = small[..., 3]
    small[..., :3] = np.where(alpha[..., None] > 0, small[..., :3] * 255 / np.maximum(alpha[..., None], 1), 0)
    small[..., 3] = np.where(alpha >= 128, 255, 0)
    small[small[..., 3] == 0] = 0
    frame = np.zeros((HEIGHT, WIDTH, 4))
    x = (WIDTH - size[0]) // 2
    y = 8  # the head where Black 2's pictures have it, the camera frames the top of the picture
    frame[y:y + size[1], x:x + size[0]] = small
    return np.clip(frame, 0, 255).astype(np.uint8)


def save(rgba, path):
    image = Image.fromarray(rgba, "RGBA")
    # At most 255 colors and a transparent one, like Black 2's pictures
    opaque = image.convert("RGB").quantize(255, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGB")
    out = np.array(opaque.convert("RGBA"))
    out[..., 3] = rgba[..., 3]
    out[rgba[..., 3] == 0] = 0
    Image.fromarray(out, "RGBA").save(path)


def main():
    pokeemerald = Path(sys.argv[1])
    for name, source in (("m", "brendan"), ("f", "may")):
        lit = picture(pokeemerald / f"graphics/trainers/front_pics/{source}.png")
        dim = lit.copy()
        for c, k in enumerate(DIM):
            dim[..., c] = (lit[..., c] * k).astype(np.uint8)
        for model in MODELS:
            save(lit, model / f"int_swan_{name}.2.png")
            save(dim, model / f"int_swan_{name}.1.png")
    print("intro gender: done")


if __name__ == "__main__":
    main()
