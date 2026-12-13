#!/usr/bin/env python3
"""Endless Emerald: Hoenn's outdoors recreated in 3D (no Black 2 asset, no GBA tile pasted), from Emerald's layouts.

    python3 tools/endless/outdoor3d.py POKEEMERALD_DIR

Builds the overworld column that holds Oldale Town (chunk overworld_2_map01_20), Route 101 (map01_21) and Littleroot
Town (map01_22, and map01_23 for the forest south of it) as one grid of tiles, so that nothing breaks where two chunks
meet, and writes each chunk's model.glb, terrain_0.csv and data.json, and the texture set hoenn_out that they all use
(textures painted by outdoor_paint.py, in res/field/maps/textures/hoenn_out/). The three zones take a new area,
AREA_HOENN_OUT (Hoenn's daylight, the new set, no Black 2 props), and Route 19's east chunk leaves the matrix, since
its models used Black 2's textures.

What it draws, after Emerald's metatiles:
- the ground: grass, and the path drawn on a dual grid (each piece spans four tiles' centers and is one of 16
  painted transitions), large even areas merged into single quads;
- trees, tall grass and flowers as panels leaning back to face the camera (as the actors are), a row of trees in one
  panel whose texture repeats, so the forests cost little;
- ledges as low rock ridges, signs as boards on posts, the sandy spot in front of each door;
- the buildings as 3D models with their own painted textures: the two houses and the lab of Littleroot, the houses,
  the Pokémon Center and the Mart of Oldale (their doors on Emerald's door tiles).

The collision is Emerald's, with Route 101's tile types (route101.py): tall grass 0x240004, ledge 0x10075, grass
0x80001f, path 0x800003, walls 0x810001.
"""
import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outdoor_paint as paint  # noqa: E402
from gba_map import render  # noqa: E402
from interior import ROOT, add_constant, read_glb_json  # noqa: E402
from kit3d import Atlas, Builder, LIGHT, Mesh, gray, write_glb  # noqa: E402

SET = "hoenn_out"
AREA = "AREA_HOENN_OUT"
TEXTURES = f"../../textures/{SET}/"
PITCH = 9688 / 65536 * 2 * math.pi  # CAMERA_SETUP_DEFAULT: panels lean back this far from upright
LEAN_UP, LEAN_BACK = math.cos(PITCH), math.sin(PITCH)
GROUND_Y = 16.0
HEIGHT_GROUND = 51
TILE_TYPES = {"grass": 0x80001f, "flower": 0x80001f, "mat": 0x80001f, "path": 0x800003, "tall": 0x240004,
              "ledge": 0x10075, "ledge_wall": 0x810001, "tree": 0x810001, "wall": 0x810001, "sign": 0x810001}

# The chunks of the column, north to south, and the grid's extent (the forest drawn beyond the chunks' sides)
CHUNKS = ["overworld_2_map01_20", "overworld_2_map01_21", "overworld_2_map01_22", "overworld_2_map01_23"]
X_RANGE = range(-8, 40)
Z_RANGE = range(-10, 32 * len(CHUNKS) + 8)

# Emerald's maps in the grid: layout, place of its north-west tile
MAPS = {"OldaleTown": (6, 12), "Route101": (6, 44), "LittlerootTown": (6, 72)}
# The ways between them (Emerald joins them directly; here they cross the forest): tiles and their kind
WAYS = ([((x, z), "path" if x < 17 else "grass") for z in range(32, 44) for x in range(14, 18)]
        + [((x, z), "grass") for z in range(64, 72) for x in (16, 17)])

# Emerald's metatiles (general tileset)
TREES = {0x1d4, 0x1d5, 0x1d6, 0x1d7, 0x1dc, 0x1dd, 0x1e4, 0x1e5, 0x1e6, 0x1e7}
PATHS = {0x1d0, 0x1d1, 0x1d2, 0x1d8, 0x1d9, 0x1da, 0x1e0, 0x1e1, 0x1e2, 0x278, 0x282, 0x283}
FLOWERS = {0x004}
SIGNS = {0x003}
LEDGE_WALLS = {0x06e, 0x0d5, 0x0d6, 0x08e}
MB_TALL_GRASS = 0x02
MB_JUMP = {0x3b, 0x3e}

# The buildings, in their map's tiles: kind, west tile, first row (the roof's top), width, rows, door tile
BUILDINGS = {
    "LittlerootTown": [("house", 2, 4, 5, 5, (5, 8)), ("house", 13, 4, 5, 5, (14, 8)),
                       ("lab", 3, 12, 7, 5, (7, 16))],
    "OldaleTown": [("small_house", 4, 4, 4, 4, (5, 7)), ("small_house", 14, 13, 4, 4, (15, 16)),
                   ("mart", 13, 3, 4, 4, (14, 6)), ("center", 5, 13, 4, 4, (6, 16))],
}


# ---------------------------------------------------------------- the grid

def build_grid(pokeemerald):
    kinds = {(x, z): "tree" for z in Z_RANGE for x in X_RANGE}
    buildings, doors = [], {}
    for name, (ox, oz) in MAPS.items():
        _, cells, width, height = render(pokeemerald, f"{name}_Layout")
        for (x, z), cell in cells.items():
            metatile = cell["metatile"]
            if cell["behavior"] == MB_TALL_GRASS:
                kind = "tall"
            elif cell["behavior"] in MB_JUMP:
                kind = "ledge"
            elif metatile in LEDGE_WALLS:
                kind = "ledge_wall"
            elif metatile in SIGNS:
                kind = "sign"
            elif metatile in TREES:
                kind = "tree"
            elif metatile in FLOWERS:
                kind = "flower"
            elif metatile in PATHS:
                kind = "path"
            elif cell["collision"]:
                kind = "wall"
            else:
                kind = "grass"
            kinds[ox + x, oz + z] = kind
        for kind, bx, bz, w, h, (dx, dz) in BUILDINGS.get(name, []):
            buildings.append((kind, ox + bx, oz + bz, w, h, (ox + dx, oz + dz)))
            doors[ox + dx, oz + dz] = kind
            # The ground in front of the door: Emerald's sandy spot
            if kinds.get((ox + dx, oz + dz + 1)) in ("grass", "mat"):
                kinds[ox + dx, oz + dz + 1] = "mat"
            # Under the building: grass (its tiles keep their collision)
            for x in range(ox + bx, ox + bx + w):
                for z in range(oz + bz, oz + bz + h):
                    if kinds[x, z] in ("flower", "path", "tall"):
                        kinds[x, z] = "grass"
    for tile, kind in WAYS:
        kinds[tile] = kind
    blocked = {tile for tile, kind in kinds.items() if kind in ("tree", "wall", "sign", "ledge_wall")}
    for kind, bx, bz, w, h, door in buildings:
        # Emerald's buildings block all their rows but the roof's top one
        for x in range(bx, bx + w):
            for z in range(bz + 1, bz + h):
                blocked.add((x, z))
    return kinds, blocked, buildings, doors


def tree_cells(kinds):
    """Covers the tree tiles with 2x2 trees, greedily in row order, at any alignment (Emerald's trees aren't all on
    even tiles); a tree tile left alone gets a tree of its own, centered on it."""
    covered, trees = set(), []
    for z in Z_RANGE:
        for x in X_RANGE:
            block = [(x + i, z + j) for j in (0, 1) for i in (0, 1)]
            if all(kinds.get(tile) == "tree" and tile not in covered for tile in block):
                trees.append((x, z, 2))
                covered.update(block)
    for (x, z), kind in kinds.items():
        if kind == "tree" and (x, z) not in covered:
            trees.append((x, z, 1))
    return trees


def runs(values):
    result = []
    for value in sorted(values):
        if result and result[-1][1] == value - 1:
            result[-1][1] = value
        else:
            result.append([value, value])
    return result


# ---------------------------------------------------------------- textures

def textures():
    """Paints the set's textures and returns the atlas (buildings, signs, flowers, decals)."""
    folder = ROOT / "res/field/maps/textures" / SET
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.png"):
        old.unlink()
    plain = {"o_grass": paint.grass(), "o_path": paint.path(), "o_trans": paint.path_transitions(),
             "o_tree": paint.tree(), "o_tall": paint.tall_grass(), "o_ledge": paint.ledge(),
             "o_roof_or": paint.roof_tiles("e8884a"), "o_roof_br": paint.roof_tiles("c87848"),
             "o_roof_ol": paint.roof_ribs("a8b46a"), "o_roof_rd": paint.roof_ribs("e05050"),
             "o_roof_bl": paint.roof_ribs("4c88d8")}
    for name, canvas in plain.items():
        canvas.image().save(folder / f"{name}.png")
    atlas = Atlas(256, 512)
    pieces = {
        "lab_front": paint.lab_front(4, 7), "house_front_r": paint.house_front(3), "house_front_l": paint.house_front(1),
        "small_front": paint.house_front(1, 4), "plaster": paint.plaster(64, 60, band_height=14),
        "lab_side": paint.plaster(64, 60, base="e6e8d0", band="b8bca8", band_height=6),
        "fascia": paint.fascia(), "vent_side": paint.vent_side(), "vent_top": paint.vent_top(),
        "flower": paint.flowers(), "mat": paint.door_mat(), "shadow": paint.shadow(),
        "sign": paint.sign_face(), "metal": paint.metal(), "parapet": paint.fascia(64, 8),
        "center_front": paint.service_front(1, "P.C", "e05050"), "mart_front": paint.service_front(1, "MART", "4c88d8"),
        "center_emblem": paint.emblem(color="e05050"), "mart_emblem": paint.emblem(color="4c88d8"),
        "service_side": paint.plaster(64, 60, base="f4f6fa", band="a8c4e8", band_height=10),
    }
    for name, piece in sorted(pieces.items(), key=lambda item: -item[1].h):
        atlas.add(name, piece)
    atlas.canvas.image().save(folder / "o_atlas.png")
    materials = {name: f"{name}.png" for name in plain}
    materials["o_atlas"] = "o_atlas.png"
    return atlas, materials


# ---------------------------------------------------------------- geometry

class ChunkMeshes:
    """One mesh per chunk; geometry is given in world units (a tile is 16, the grid's tile (0, 0) at the origin) and
    goes to the chunk of the tile row it stands on, moved to the chunk's own units (its center at 0)."""

    def __init__(self):
        self.meshes = [Mesh() for _ in CHUNKS]

    def at(self, z_tile):
        index = min(len(CHUNKS) - 1, max(0, z_tile // 32))
        return Shifted(self.meshes[index], -256, -256 - index * 512)


class Shifted:
    def __init__(self, mesh, dx, dz):
        self.mesh, self.dx, self.dz = mesh, dx, dz

    def quad(self, material, corners, uvs, colors):
        # Repeating textures: the UVs moved by whole repeats toward 0, within Nitro's range
        du, dv = math.floor(min(u for u, _ in uvs)), math.floor(min(v for _, v in uvs))
        uvs = [(u - du, v - dv) for u, v in uvs]
        self.mesh.quad(material, [(x + self.dx, y, z + self.dz) for x, y, z in corners], uvs, colors)


def panel(mesh, material, x0, x1, z, length, uv, light=1.0, y=GROUND_Y):
    """A panel standing on the ground line z, from x0 to x1, leaning back to face the camera, length units long."""
    top_y, top_z = y + length * LEAN_UP, z - length * LEAN_BACK
    (u0, v0), (u1, v1) = uv
    mesh.quad(material, [(x0, top_y, top_z), (x0, y, z), (x1, y, z), (x1, top_y, top_z)],
              [(u0, v0), (u0, v1), (u1, v1), (u1, v0)], [gray(light)] * 2 * 2)


def flat(mesh, material, x0, x1, z0, z1, uv, y=GROUND_Y, light=1.0):
    (u0, v0), (u1, v1) = uv
    mesh.quad(material, [(x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0)],
              [(u0, v0), (u0, v1), (u1, v1), (u1, v0)], [gray(light)] * 4)


def ground(chunks, kinds):
    """The ground on the dual grid: piece (x, z) spans the centers of tiles (x, z) to (x + 1, z + 1). Pieces all
    grass or all path are merged, row by row, into quads with the repeating texture (one repeat a tile); the others
    take their transition from o_trans."""
    def is_path(tile):
        return kinds.get(tile) == "path"

    xs = range(X_RANGE.start, X_RANGE.stop - 1)
    for z in range(Z_RANGE.start, Z_RANGE.stop - 1):
        mesh = chunks.at(z)
        pieces = {}
        for x in xs:
            bits = (is_path((x, z)) | is_path((x + 1, z)) << 1 | is_path((x, z + 1)) << 2
                    | is_path((x + 1, z + 1)) << 3)
            pieces[x] = bits
        for bits, material in ((0, "o_grass"), (15, "o_path")):
            for start, end in runs(x for x in xs if pieces[x] == bits):
                x0, x1 = start * 16 + 8, end * 16 + 24
                z0, z1 = z * 16 + 8, z * 16 + 24
                flat(mesh, material, x0, x1, z0, z1, ((x0 / 16, z0 / 16), (x1 / 16, z1 / 16)))
        for x in xs:
            bits = pieces[x]
            if bits in (0, 15):
                continue
            col, row = bits % 4, bits // 4
            inset = 0.25 / 128
            uv = ((col / 4 + inset, row / 4 + inset), ((col + 1) / 4 - inset, (row + 1) / 4 - inset))
            flat(mesh, "o_trans", x * 16 + 8, x * 16 + 24, z * 16 + 8, z * 16 + 24, uv)


def trees(chunks, kinds):
    """The trees: each row of 2x2 trees whose tiles touch is one panel, its texture repeating once a tree."""
    cells = tree_cells(kinds)
    by_row = {}
    for x, z, size in cells:
        by_row.setdefault((z, size), []).append(x)
    v_top = 1 - 84 / 128
    for (z, size), xs in sorted(by_row.items()):
        groups = []
        for x in sorted(xs):
            if groups and groups[-1][1] == x - size:
                groups[-1][1] = x
            else:
                groups.append([x, x])
        for start, end in groups:
            count = (end - start) // size + 1
            if size == 2:
                x0, x1 = start * 16, end * 16 + 32
                base = z * 16 + 30
                length = 42
            else:
                x0, x1 = start * 16 - 4, end * 16 + 20
                base = z * 16 + 15
                length = 32
            panel(chunks.at(z + size - 1), "o_tree", x0, x1, base, length, ((0, v_top), (count, 1)))


def small_things(chunks, kinds, atlas, doors):
    for z in Z_RANGE:
        mesh = chunks.at(z)
        row = [x for x in X_RANGE if kinds[x, z] == "tall"]
        for start, end in runs(row):
            panel(mesh, "o_tall", start * 16, end * 16 + 16, z * 16 + 15, 17, ((0, 0), (end - start + 1, 1)))
        for start, end in runs(x for x in X_RANGE if kinds[x, z] in ("ledge", "ledge_wall")):
            # A ridge of rocks facing the camera, at the tile's south part, as Emerald draws it
            panel(mesh, "o_ledge", start * 16, end * 16 + 16, z * 16 + 13, 16, ((0, 0), (end - start + 1, 1)))
        for x in X_RANGE:
            kind = kinds[x, z]
            if kind == "flower":
                face(mesh, atlas, "flower", lambda m, mat, uv: panel(m, mat, x * 16, x * 16 + 16, z * 16 + 14, 15,
                                                                     uv))
            elif kind == "mat":
                face(mesh, atlas, "mat", lambda m, mat, uv: flat(m, mat, x * 16, x * 16 + 16, z * 16 - 2,
                                                                 z * 16 + 12, uv, GROUND_Y + 0.25))
            elif kind == "sign":
                sign(Builder(mesh, "o_atlas", atlas), x * 16 + 8, z * 16 + 10)


def face(mesh, atlas, piece, draw):
    (u0, v0), (u1, v1) = atlas.uv(piece, 0, 0), atlas.uv(piece, 1, 1)
    draw(mesh, "o_atlas", ((u0, v0), (u1, v1)))


def sign(builder, cx, cz):
    """A board on two short posts, leaning back a little to face the camera as Emerald's signs face the player."""
    y = GROUND_Y
    for px in (cx - 6, cx + 4.5):
        builder.box(px, px + 1.5, cz - 1, cz + 0.5, y, y + 7, front="metal", left="metal", right="metal")
    (u0, v0), (u1, v1) = builder.atlas.uv("sign", 0, 0), builder.atlas.uv("sign", 1, 1)
    panel(builder.mesh, "o_atlas", cx - 8, cx + 8, cz, 12, ((u0, v0), (u1, v1)), y=y + 4)


# ---------------------------------------------------------------- buildings

def roof(mesh, material, x0, x1, z0, z1, y0, y1, inset_x, inset_z, light=1.0):
    """A hip roof over the rectangle (x0..x1, z0..z1) from eaves at y0 to a top rectangle inset by inset_x and inset_z
    at y1 (a ridge when inset_z is half the depth). Its texture runs down each slope, one repeat every 16 units."""
    ix0, ix1, iz0, iz1 = x0 + inset_x, x1 - inset_x, z0 + inset_z, z1 - inset_z
    slope_z = math.hypot(inset_z, y1 - y0) / 16
    slope_x = math.hypot(inset_x, y1 - y0) / 16
    front_light = LIGHT["top"] * 0.95
    # Front (south) and back (north)
    mesh.quad(material, [(ix0, y1, iz1), (x0, y0, z1), (x1, y0, z1), (ix1, y1, iz1)],
              [(ix0 / 16, 0), (x0 / 16, slope_z), (x1 / 16, slope_z), (ix1 / 16, 0)],
              [gray(front_light), gray(front_light * 0.92), gray(front_light * 0.92), gray(front_light)])
    mesh.quad(material, [(ix1, y1, iz0), (x1, y0, z0), (x0, y0, z0), (ix0, y1, iz0)],
              [(ix1 / 16, 0), (x1 / 16, slope_z), (x0 / 16, slope_z), (ix0 / 16, 0)], [gray(0.78 * light)] * 4)
    # West and east
    mesh.quad(material, [(ix0, y1, iz0), (x0, y0, z0), (x0, y0, z1), (ix0, y1, iz1)],
              [(iz0 / 16, 0), (z0 / 16, slope_x), (z1 / 16, slope_x), (iz1 / 16, 0)], [gray(0.88 * light)] * 4)
    mesh.quad(material, [(ix1, y1, iz1), (x1, y0, z1), (x1, y0, z0), (ix1, y1, iz0)],
              [(iz1 / 16, 0), (z1 / 16, slope_x), (z0 / 16, slope_x), (iz0 / 16, 0)], [gray(0.72 * light)] * 4)
    if iz1 > iz0 and ix1 > ix0:
        mesh.quad(material, [(ix0, y1, iz0), (ix0, y1, iz1), (ix1, y1, iz1), (ix1, y1, iz0)],
                  [(ix0 / 16, 0), (ix0 / 16, (iz1 - iz0) / 16), (ix1 / 16, (iz1 - iz0) / 16), (ix1 / 16, 0)],
                  [gray(1.0)] * 4)


def walls(builder, x0, x1, z0, z1, height, front, side):
    y = GROUND_Y
    builder.box(x0, x1, z0, z1, y, y + height, front=front, left=side, right=side, back=side)


def building(chunks, atlas, kind, bx, bz, w, h, door):
    """One of Emerald's buildings on its tiles: (bx, bz) its north-west tile, the roof's top row; the walls stand on
    the rows it blocks."""
    mesh = chunks.at(bz + h - 1)
    b = Builder(mesh, "o_atlas", atlas)
    x0, x1 = bx * 16 + 1, (bx + w) * 16 - 1
    z1 = (bz + h) * 16 - 2
    if kind == "house":
        z0 = (bz + 2) * 16
        front = "house_front_r" if door[0] - bx >= w // 2 else "house_front_l"
        walls(b, x0, x1, z0, z1, 30, front, "plaster")
        y = GROUND_Y + 30
        roof(mesh, "o_roof_or", x0 - 5, x1 + 5, z0 - 6, z1 + 6, y, y + 10, 14, 12)
        # The upper storey's white band and roof, set back, as Emerald's two-tier roof
        ux0, ux1, uz0, uz1 = x0 + 12, x1 - 12, z0 + 2, z1 - 20
        b.box(ux0, ux1, uz0, uz1, y + 10, y + 16, front="fascia", left="fascia", right="fascia")
        roof(mesh, "o_roof_or", ux0 - 6, ux1 + 6, uz0 - 6, uz1 + 6, y + 16, y + 32, 10, (uz1 - uz0 + 12) / 2)
    elif kind == "small_house":
        z0 = (bz + 1) * 16 + 8
        walls(b, x0, x1, z0, z1, 28, "small_front", "plaster")
        y = GROUND_Y + 28
        roof(mesh, "o_roof_br", x0 - 5, x1 + 5, z0 - 6, z1 + 6, y, y + 22, 12, (z1 - z0 + 12) / 2)
    elif kind == "lab":
        z0 = (bz + 2) * 16 + 4
        walls(b, x0, x1, z0, z1, 40, "lab_front", "lab_side")
        y = GROUND_Y + 40
        roof(mesh, "o_roof_ol", x0 - 4, x1 + 4, z0 - 10, z1 + 5, y, y + 10, 6, 14)
        # The light coping along the back of the roof and the round vent
        b.box(x0 - 4, x1 + 4, z0 - 14, z0 - 6, y, y + 4, top="parapet", front="parapet", left="parapet",
              right="parapet")
        cx, cz = (bx + 2) * 16 + 4, z0 + 8
        b.prism(cx, cz, 9, y + 6, y + 15, 12, "vent_side", top="vent_top")
    else:
        # The Pokémon Center and the Mart: white walls, a ribbed roof in their color with the Poké Ball emblem
        z0 = (bz + 1) * 16 + 8
        walls(b, x0, x1, z0, z1, 30, f"{kind}_front", "service_side")
        y = GROUND_Y + 30
        material = "o_roof_rd" if kind == "center" else "o_roof_bl"
        ex0, ex1, ez0, ez1, rise = x0 - 4, x1 + 4, z0 - 4, z1 + 5, 20
        vault(mesh, material, ex0, ex1, ez0, ez1, y, rise)
        # The emblem stands on the vault's front, over the door, leaning like the roof there
        cx = (door[0] + 0.5) * 16
        (u0, v0), (u1, v1) = atlas.uv(f"{kind}_emblem", 0, 0), atlas.uv(f"{kind}_emblem", 1, 1)
        depth = ez1 - ez0
        def front(t, dx):
            a = math.pi / 2 * t  # t 0: the eave, 1: the top
            return (cx + dx, y + rise * math.sin(a) + 1.0 * math.cos(a), ez1 - depth / 2 * (1 - math.cos(a)) + 1.0)
        # In strips that follow the curve (a single quad would sink under the roof)
        strips = 4
        for i in range(strips):
            ta, tb = 0.85 - 0.7 * i / strips, 0.85 - 0.7 * (i + 1) / strips
            va, vb = v0 + (v1 - v0) * i / strips, v0 + (v1 - v0) * (i + 1) / strips
            mesh.quad("o_atlas", [front(ta, -11), front(tb, -11), front(tb, 11), front(ta, 11)],
                      [(u0, va), (u0, vb), (u1, vb), (u1, va)], [gray(1.0)] * 4)


def vault(mesh, material, x0, x1, z0, z1, y, rise, steps=6):
    """A rounded roof (a half ellipse across z, its ribs running down it), with its two ends closed."""
    depth = z1 - z0
    points = []
    for i in range(steps + 1):
        a = math.pi * i / steps
        points.append((z1 - depth / 2 * (1 - math.cos(a)), y + rise * math.sin(a)))
    length = 0.0
    for i in range(steps):
        (za, ya), (zb, yb) = points[i], points[i + 1]
        step = math.hypot(zb - za, yb - ya) / 16
        light = 0.75 + 0.27 * (1 - i / steps)
        mesh.quad(material, [(x0, yb, zb), (x0, ya, za), (x1, ya, za), (x1, yb, zb)],
                  [(x0 / 16, length + step), (x0 / 16, length), (x1 / 16, length), (x1 / 16, length + step)],
                  [gray(light)] * 4)
        length += step
    for x, light in ((x0, 0.86), (x1, 0.7)):
        zc = (z0 + z1) / 2
        for i in range(steps):
            (za, ya), (zb, yb) = points[i], points[i + 1]
            mesh.quad(material, [(x, y, zc), (x, ya, za), (x, yb, zb), (x, y, zc)],
                      [(zc / 16, 0), (za / 16, (ya - y) / 16), (zb / 16, (yb - y) / 16), (zc / 16, 0)],
                      [gray(light)] * 4)


# ---------------------------------------------------------------- output

def write_terrain(path, kinds, blocked, z_base):
    with path.open("w", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["x", "z", "shape", "slope", "offset", "tile_type", "diagonal"])
        for z in range(32):
            for x in range(32):
                tile = (x, z + z_base)
                kind = kinds[tile]
                tile_type = TILE_TYPES["wall"] if tile in blocked and kind not in ("ledge",) else TILE_TYPES.get(
                    kind, TILE_TYPES["grass"])
                writer.writerow([x, z, 0, 0, HEIGHT_GROUND, tile_type, 0])


def setup_area():
    set_constant = "MAP_TEXTURE_SET_" + SET.upper()
    add_constant(ROOT / "generated/map_texture_sets.txt", set_constant)
    add_constant(ROOT / "generated/areas.txt", AREA)
    area = json.loads((ROOT / "res/field/areas/aspertia_city.json").read_text())
    area.update({"texture_set": set_constant, "srt_animation": 0, "pattern_animation": None,
                 "lights": "FIELD_LIGHTS_HOENN"})
    (ROOT / "res/field/areas" / f"{SET}.json").write_text(json.dumps(area, indent=4) + "\n")
    for zone_name in ("aspertia_city", "route_19", "floccesy_town"):
        path = ROOT / "res/field/zones" / f"{zone_name}.json"
        zone = json.loads(path.read_text())
        zone["area"] = AREA
        path.write_text(json.dumps(zone, indent=4, ensure_ascii=False) + "\n")
    # Route 19's east chunk (Black 2's model and textures) leaves the matrix: nothing of it can be reached
    matrix_path = ROOT / "res/field/matrices/overworld.json"
    matrix = json.loads(matrix_path.read_text())
    for key in ("maps", "zones"):
        matrix[key][21][2] = None
    matrix_path.write_text(json.dumps(matrix, indent=4) + "\n")
    return set_constant


def main():
    pokeemerald = Path(sys.argv[1])
    kinds, blocked, buildings, doors = build_grid(pokeemerald)
    atlas, materials = textures()
    chunks = ChunkMeshes()
    ground(chunks, kinds)
    trees(chunks, kinds)
    small_things(chunks, kinds, atlas, doors)
    for kind, bx, bz, w, h, door in buildings:
        building(chunks, atlas, kind, bx, bz, w, h, door)
    set_constant = setup_area()
    for index, chunk in enumerate(CHUNKS):
        model_dir = ROOT / "res/field/maps/models" / chunk
        mesh = chunks.meshes[index]
        doc = read_glb_json(model_dir / "model.glb")
        node_name = next(node["name"] for node in doc["nodes"] if "mesh" in node)
        write_glb(model_dir / "model.glb", node_name, mesh, materials, TEXTURES)
        write_terrain(model_dir / "terrain_0.csv", kinds, blocked, index * 32)
        data = json.loads((model_dir / "data.json").read_text())
        data.update({"texture_set": set_constant, "written": True})
        (model_dir / "data.json").write_text(json.dumps(data, indent=4) + "\n")
        print(f"{chunk}: {mesh.count()} triangles")


if __name__ == "__main__":
    main()
