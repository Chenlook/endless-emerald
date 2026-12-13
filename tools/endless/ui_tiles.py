"""Endless Emerald: turns full-color screen pictures into 4-bit tiles that share a few palette rows, as a DS screen
needs: every 8x8 tile uses one 16-color row (color 0 transparent), and all the pictures of one screen share the rows.

The pictures are drawn in RGB with ui_kit (gradients, shadows, the Hoenn sea), then:
1. their tiles are grouped into as many sets as there are rows (k-means on each tile's coarse color histogram);
2. each set gets 15 colors (k-means on its pixels, then 5-bit colors);
3. each tile moves to the row that renders it best, and steps 2-3 repeat.
MAGENTA pixels are transparent (index 0).

    rows, tiles = quantize(images, row_count)
    rows: [[15 colors], ...]; tiles[i][(tx, ty)] = (row, 8x8 indices) for images[i]

Used by ui_summary.py (and later screens)."""
import numpy as np

MAGENTA = (255, 0, 255)


def q5(c):
    return tuple((int(v) >> 3) << 3 | (int(v) >> 5) for v in c[:3])


def _tiles(img):
    a = np.asarray(img.convert("RGB"), dtype=np.int32)
    h, w = a.shape[:2]
    out = {}
    for ty in range(h // 8):
        for tx in range(w // 8):
            out[(tx, ty)] = a[ty * 8:ty * 8 + 8, tx * 8:tx * 8 + 8].reshape(64, 3)
    return out


def _kmeans_colors(pixels, weights, k, iters=12, seed=1):
    """k colors for weighted pixels (unique colors with counts)."""
    if len(pixels) <= k:
        return pixels.astype(np.float64)
    rng = np.random.default_rng(seed)
    # k-means++ seeding
    centers = [pixels[np.argmax(weights)].astype(np.float64)]
    for _ in range(1, k):
        d = np.min(((pixels[:, None, :] - np.array(centers)[None]) ** 2).sum(2), axis=1) * weights
        if d.sum() == 0:
            break
        centers.append(pixels[rng.choice(len(pixels), p=d / d.sum())].astype(np.float64))
    c = np.array(centers)
    for _ in range(iters):
        lab = np.argmin(((pixels[:, None, :] - c[None]) ** 2).sum(2), axis=1)
        for j in range(len(c)):
            m = lab == j
            if m.any():
                c[j] = (pixels[m] * weights[m, None]).sum(0) / weights[m].sum()
    return c


def _row_colors(tile_list, counts, k=15):
    px = np.concatenate([t[~_transparent(t)] for t in tile_list]) if tile_list else np.zeros((0, 3))
    if len(px) == 0:
        return [(0, 0, 0)] * k
    w = np.concatenate([np.full((~_transparent(t)).sum(), c) for t, c in zip(tile_list, counts)]).astype(np.float64)
    uniq, inv = np.unique(px, axis=0, return_inverse=True)
    uw = np.bincount(inv.ravel(), weights=w)
    c = _kmeans_colors(uniq, uw, k)
    cols = sorted({q5(np.round(x)) for x in c})
    return (cols + [(0, 0, 0)] * k)[:k]


def _transparent(t):
    return (t[:, 0] == 255) & (t[:, 1] == 0) & (t[:, 2] == 255)


def _render_error(t, colors):
    m = ~_transparent(t)
    if not m.any():
        return 0.0, np.zeros(64, dtype=np.int32)
    pal = np.array(colors, dtype=np.int32)
    d = ((t[:, None, :] - pal[None]) ** 2).sum(2)
    idx = np.argmin(d, axis=1)
    err = d[np.arange(64), idx][m].sum()
    out = np.where(m, idx + 1, 0)
    return float(err), out


def quantize(images, row_count, iters=4, pinned=None):
    """pinned: optional {row: [15 colors]} rows given as they are (they still render tiles)."""
    pinned = pinned or {}
    per_image = [_tiles(im) for im in images]
    uniq = {}
    for tiles in per_image:
        for t in tiles.values():
            key = t.tobytes()
            if key in uniq:
                uniq[key][1] += 1
            else:
                uniq[key] = [t, 1]
    keys = list(uniq)
    arr = [uniq[k][0] for k in keys]
    cnt = [uniq[k][1] for k in keys]
    # features: 4x4x4 histograms
    feats = []
    for t in arr:
        m = ~_transparent(t)
        h = np.zeros(64)
        if m.any():
            b = (t[m] // 64)
            np.add.at(h, b[:, 0] * 16 + b[:, 1] * 4 + b[:, 2], 1)
            h /= h.sum()
        feats.append(h)
    feats = np.array(feats)
    free = [r for r in range(row_count) if r not in pinned]
    rng = np.random.default_rng(3)
    order = np.argsort(-np.array(cnt))
    centers = [feats[order[0]]]
    for _ in range(1, len(free)):
        d = np.min(((feats[:, None, :] - np.array(centers)[None]) ** 2).sum(2), axis=1)
        if d.sum() == 0:
            break
        centers.append(feats[rng.choice(len(feats), p=d / d.sum())])
    centers = np.array(centers)
    for _ in range(10):
        lab = np.argmin(((feats[:, None, :] - centers[None]) ** 2).sum(2), axis=1)
        for j in range(len(centers)):
            if (lab == j).any():
                centers[j] = feats[lab == j].mean(0)
    assign = np.array([free[l] for l in lab])
    rows = {}
    for it in range(iters + 1):
        for r in range(row_count):
            if r in pinned:
                rows[r] = [q5(c) for c in pinned[r]]
            else:
                sel = [i for i in range(len(arr)) if assign[i] == r]
                rows[r] = _row_colors([arr[i] for i in sel], [cnt[i] for i in sel])
        if it == iters:
            break
        for i, t in enumerate(arr):
            errs = [_render_error(t, rows[r])[0] for r in range(row_count)]
            assign[i] = int(np.argmin(errs))
    rendered = {}
    for i, k in enumerate(keys):
        r = int(assign[i])
        rendered[k] = (r, _render_error(arr[i], rows[r])[1].reshape(8, 8))
    out = []
    for tiles in per_image:
        out.append({pos: rendered[t.tobytes()] for pos, t in tiles.items()})
    return [rows[r] for r in range(row_count)], out


def preview(rows, tiles, size):
    """The RGB picture the tiles give (to check the quantization)."""
    from PIL import Image
    img = Image.new("RGB", size, MAGENTA)
    px = img.load()
    for (tx, ty), (r, idx) in tiles.items():
        for y in range(8):
            for x in range(8):
                v = idx[y][x]
                if v:
                    px[tx * 8 + x, ty * 8 + y] = rows[r][v - 1]
    return img
