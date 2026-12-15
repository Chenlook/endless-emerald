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
- trees as panels facing the camera, each textured with a tree rendered in 3D by tree_paint.py (one quad a tree);
  tall grass and flowers;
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

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outdoor_paint as paint  # noqa: E402
import tree_paint  # noqa: E402
from gba_map import render  # noqa: E402
from interior import ROOT, add_constant, read_glb_json  # noqa: E402
from kit3d import Atlas, Builder, LIGHT, MATERIAL_ALPHA, MATERIAL_POLYGON_ID, Mesh, gray, halve, write_glb  # noqa: E402

SET = "hoenn_out"
B2_TEXTURES = ROOT / "res/field/maps/textures/shared_dansa01a_183"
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
    plain = {"o_grass": paint.grass(), "o_sand": paint.sand(), "o_trans": paint.path_edges(),
             "o_trees": tree_paint.tree_strip(),
             "o_tshadow": tree_paint.tree_shadow(), "o_shadow": paint.shadow(), "o_shade": paint.shade_tile(),
             "o_plaster": paint.plaster_tile(), "o_planks": paint.wood_tile("d8b07c"),
             "o_wood": paint.wood_tile("a8743e"), "o_trim": paint.plaster_tile("fcfaf2"),
             "o_stone": paint.stone_tile(), "o_clay_or": paint.clay_tile("e8844a"),
             "o_clay_br": paint.clay_tile("b8744a"), "o_ridge": paint.clay_tile("b05a34"),
             "o_labwall": paint.stone_tile("e4e6d2"), "o_green": paint.plaster_tile("78b848"),
             "o_metal": paint.wood_tile("a8acb8"), "o_white": paint.plaster_tile("f6f8fa"),
             "o_red": paint.plaster_tile("e05050"), "o_blue": paint.plaster_tile("4c88d8"),
             "o_bluebase": paint.stone_tile("a8c0e0"), "o_concrete": paint.plaster_tile("c4c8d0"),
             "o_roof_ol": paint.lab_roof_tile(), "o_deck": paint.lab_roof_tile("d8dca0"), "o_roof_rd": paint.ribs_tile("e05050"),
             "o_roof_bl": paint.ribs_tile("4c88d8"),
             # v0.15: the Pokémon Center and Mart redone in Emerald's colors, softer (SERVICE)
             "o_seam_rd": paint.seam_roof_tile("ee7a5a"), "o_seam_bl": paint.seam_roof_tile("5c98e0"),
             "o_seam_rl": paint.seam_roof_tile("f8a070"), "o_seam_bll": paint.seam_roof_tile("88b8f0"),
             "o_stripes": paint.stripe_roof_tile(), "o_stripes_lo": paint.stripe_roof_tile("f09060", "d85840"),
             "o_band_rd": paint.plaster_tile("e2584e"), "o_band_bl": paint.plaster_tile("3e78c8"),
             "o_stripe": paint.plaster_tile("b4cbea"), "o_wallsv": paint.plaster_tile("f4f6fb"),
             # The moving truck (v0.24): Emerald's indigo cargo box, white cab, dark glass and tyres
             "o_truck": paint.plaster_tile("4e58ae"), "o_trucktop": paint.plaster_tile("7c88d8"),
             "o_cab": paint.plaster_tile("e8ecf4"), "o_glass": paint.plaster_tile("38486e"),
             "o_tire": paint.plaster_tile("3c3e48")}
    for name, canvas in plain.items():
        # Painted at 2 texels a unit, mapped at Black 2's 1 (kit3d.halve), except the trees (a texel a screen pixel
        # already) and the flat shade
        if name not in ("o_trees", "o_shade"):
            canvas = halve(canvas)
        canvas.image().save(folder / f"{name}.png")
    # Black 2's tall grass (three stacked planes) and ledge face, which Shaïn chose to keep (same use, same look),
    # lightened toward Emerald's brighter greens
    for name, source, amount in (("o_kusa1", "kusa_ec1", 0.18), ("o_kusa2", "kusa_ec2", 0.14),
                                 ("o_kusa3", "kusa_ec3", 0.0), ("o_dansa", "dansa01a", 0.08)):
        image = Image.open(B2_TEXTURES / f"{source}.png").convert("RGBA")
        pixels = np.array(image).astype(float)
        pixels[..., :3] += (np.array([236, 255, 220]) - pixels[..., :3]) * amount
        Image.fromarray(pixels.round().astype(np.uint8), "RGBA").save(folder / f"{name}.png")
        plain[name] = None
    atlas = Atlas(256, 512)
    pieces = {
        "fascia": paint.fascia(), "vent_side": paint.concrete(), "vent_top": paint.stack_top(),
        "flower": paint.flowers(), "mat": paint.door_mat(), "door": paint.door_piece(),
        "window": paint.window_piece(), "window_green": paint.window_piece(frame="e8f4e0"),
        "glass_door": paint.glass_door_piece(), "plate_pc": paint.pc_sign("P.C", "e2584e"),
        "plate_mart": paint.name_plate("MART", "3e78c8"),
        "sign": paint.sign_board(), "metal": paint.metal(), "parapet": paint.fascia(64, 8),
        "truck_logo": paint.truck_logo(),
        "center_emblem": paint.emblem(color="e2584e"), "mart_emblem": paint.emblem(color="3e78c8"),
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

    def prop(self, prop_id, position, angle=0):
        x, y, z = position
        self.mesh.prop(prop_id, (x + self.dx, y, z + self.dz), angle)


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


PATH_Y = GROUND_Y + 1.0
SHADOW_Y = GROUND_Y + 1.6
MATERIAL_ALPHA["o_shadow"] = 0.38
MATERIAL_ALPHA["o_shade"] = 0.13  # under the trees' shadows, which now darken it too (polygon IDs)
MATERIAL_ALPHA["o_tshadow"] = 0.3  # 0.39 over the shade, as dark as one layer was
# Each translucent ground layer its own polygon ID (kit3d.MATERIAL_POLYGON_ID): with one ID, the forest's shade and the
# trees' shadows hid each other in an order that changed with the camera, and the forest floor flickered
MATERIAL_POLYGON_ID.update({"o_shade": 60, "o_tshadow": 61, "o_shadow": 62})


def ground(chunks, kinds):
    """The ground: the grass everywhere, in blocks of 4x2 tiles (its texture repeats every two tiles), then the paths
    drawn over it on the dual grid (piece (x, z) spans the centers of tiles (x, z) to (x + 1, z + 1)): pieces all path
    are the earth, merged along their row; the others take their edge from o_trans, transparent on the grass side,
    with the turf's blades leaning over the earth."""
    def is_path(tile):
        return kinds.get(tile) == "path"

    for z in range(Z_RANGE.start, Z_RANGE.stop, 2):
        for x in range(X_RANGE.start, X_RANGE.stop, 4):
            x0, x1 = x * 16, min(X_RANGE.stop, x + 4) * 16
            z0, z1 = z * 16, min(Z_RANGE.stop, z + 2) * 16
            flat(chunks.at(z), "o_grass", x0, x1, z0, z1, ((x0 / 32, z0 / 32), (x1 / 32, z1 / 32)))
    xs = range(X_RANGE.start, X_RANGE.stop - 1)
    for z in range(Z_RANGE.start, Z_RANGE.stop - 1):
        mesh = chunks.at(z)
        pieces = {}
        for x in xs:
            pieces[x] = (is_path((x, z)) | is_path((x + 1, z)) << 1 | is_path((x, z + 1)) << 2
                         | is_path((x + 1, z + 1)) << 3)
        for start, end in runs(x for x in xs if pieces[x] == 15):
            for a in range(start, end + 1, 4):
                b = min(end, a + 3)
                x0, x1 = a * 16 + 8, b * 16 + 24
                z0, z1 = z * 16 + 8, z * 16 + 24
                flat(mesh, "o_sand", x0, x1, z0, z1, ((x0 / 16, z0 / 16), (x1 / 16, z1 / 16)), y=PATH_Y)
        for x in xs:
            bits = pieces[x]
            if bits in (0, 15):
                continue
            col, row = bits % 4, bits // 4
            inset = 0.25 / 128
            uv = ((col / 4 + inset, row / 4 + inset), ((col + 1) / 4 - inset, (row + 1) / 4 - inset))
            flat(mesh, "o_trans", x * 16 + 8, x * 16 + 24, z * 16 + 8, z * 16 + 24, uv, y=PATH_Y)


def ground_shadow(mesh, cx, cz, width, depth):
    flat(mesh, "o_shadow", cx - width / 2, cx + width / 2, cz - depth / 2, cz + depth / 2, ((0, 0), (1, 1)),
         y=SHADOW_Y)


def trees(chunks, kinds):
    """The trees (v0.18): each tree is one panel facing the camera, textured with Emerald's tree rendered in 3D by
    tree_paint.py (an egg-shaped crown covered with diamond leaves, four variants), over a lumpy shadow. The trunk
    stands in the middle of its 2x2 tiles; the panel stands LIFT units toward the camera from it, so that the crown's
    front never dips under the ground. Neighbors sit a hair apart toward the camera, alternately, so that their
    crowns never fight. The forest's floor is shaded under every tree tile."""
    cells = tree_cells(kinds)
    for z in Z_RANGE:
        for start, end in runs(x for x in X_RANGE if kinds[x, z] == "tree"):
            flat(chunks.at(z), "o_shade", start * 16, end * 16 + 16, z * 16, z * 16 + 16, ((0, 0), (1, 1)), y=SHADOW_Y)
    sink = (tree_paint.SIZE - tree_paint.BASE_ROW - 0.5) / tree_paint.SCALE
    inset = 0.5 / (tree_paint.SIZE * tree_paint.VARIANTS)
    for x, z, size in sorted(cells, key=lambda cell: (cell[1], cell[0])):
        s = 1.0 if size == 2 else 0.62
        mesh = chunks.at(z + size - 1)
        cx = x * 16 + 8 * size
        foot = z * 16 + 8 * size  # the trunk stands in the middle of its tiles
        # The shadow: the crown's outline seen from above, under it, a little toward the south east (the sun is at
        # the north west)
        half = tree_paint.SHADOW_SPAN / 2 * s
        sx, sz = cx + 3.5 * s, foot + 3 * s
        mesh.quad("o_tshadow", [(sx - half, SHADOW_Y + 0.2, sz - half), (sx - half, SHADOW_Y + 0.2, sz + half),
                                (sx + half, SHADOW_Y + 0.2, sz + half), (sx + half, SHADOW_Y + 0.2, sz - half)],
                  [(0, 0), (0, 1), (1, 1), (1, 0)], [gray(1.0)] * 4)
        variant = (x // 2 + 2 * (z // 2) + (z // 2) // 2) % tree_paint.VARIANTS
        width, length = tree_paint.PANEL * s, tree_paint.PANEL * s
        nudge = tree_paint.LIFT * s + 0.8 * ((x // size) % 2) + 0.4 * ((z // size) % 2)
        # The panel's bottom edge sinks below the ground line by the texture's margin under the trunk's foot
        y0 = GROUND_Y - sink * s * LEAN_UP + nudge * LEAN_BACK
        z0 = foot + sink * s * LEAN_BACK + nudge * LEAN_UP
        y1, z1 = y0 + length * LEAN_UP, z0 - length * LEAN_BACK
        u0, u1 = variant / tree_paint.VARIANTS + inset, (variant + 1) / tree_paint.VARIANTS - inset
        mesh.quad("o_trees", [(cx - width / 2, y1, z1), (cx - width / 2, y0, z0), (cx + width / 2, y0, z0),
                              (cx + width / 2, y1, z1)],
                  [(u0, inset * 4), (u0, 1 - inset * 4), (u1, 1 - inset * 4), (u1, inset * 4)], [gray(1.0)] * 4)


def small_things(chunks, kinds, atlas, doors):
    for z in Z_RANGE:
        mesh = chunks.at(z)
        row = [x for x in X_RANGE if kinds[x, z] == "tall"]
        for start, end in runs(row):
            # Black 2's tall grass: three planes over the run, its shadow (kusa_ec3) low, the blades above
            x0, x1, z0, z1 = start * 16, end * 16 + 16, z * 16, z * 16 + 16
            for material, y in (("o_kusa3", GROUND_Y + 1.5), ("o_kusa2", GROUND_Y + 6), ("o_kusa1", GROUND_Y + 8)):
                flat(mesh, material, x0, x1, z0, z1, ((x0 / 16, z0 / 16), (x1 / 16, z1 / 16)), y=y)
        for start, end in runs(x for x in X_RANGE if kinds[x, z] in ("ledge", "ledge_wall")):
            # Black 2's ledge: the grass raised a little over the tile, its dirt face (dansa01a) toward the south,
            # where the player jumps down
            x0, x1, top = start * 16, end * 16 + 16, GROUND_Y + 9
            za, zb = z * 16 + 1, z * 16 + 11
            flat(mesh, "o_grass", x0, x1, za, zb, ((x0 / 32, za / 32), (x1 / 32, zb / 32)), y=top)
            # The north side, a slope back down to the ground
            mesh.quad("o_grass", [(x0, GROUND_Y, za - 5), (x0, top, za), (x1, top, za), (x1, GROUND_Y, za - 5)],
                      [(x0 / 32, 0), (x0 / 32, 0.3), (x1 / 32, 0.3), (x1 / 32, 0)], [gray(0.9)] * 4)
            mesh.quad("o_dansa", [(x0, top + 2, zb), (x0, GROUND_Y, zb + 4), (x1, GROUND_Y, zb + 4),
                                  (x1, top + 2, zb)],
                      [(0, 0), (0, 1), (end - start + 1, 1), (end - start + 1, 0)], [gray(1.0)] * 4)
        for x in X_RANGE:
            kind = kinds[x, z]
            if kind == "flower":
                face(mesh, atlas, "flower", lambda m, mat, uv: panel(m, mat, x * 16, x * 16 + 16, z * 16 + 14, 15,
                                                                     uv))
            elif kind == "mat":
                face(mesh, atlas, "mat", lambda m, mat, uv: flat(m, mat, x * 16, x * 16 + 16, z * 16 - 2,
                                                                 z * 16 + 12, uv, GROUND_Y + 1.3))
            elif kind == "sign":
                sign(Builder(mesh, "o_atlas", atlas), x * 16 + 8, z * 16 + 10)


def face(mesh, atlas, piece, draw):
    (u0, v0), (u1, v1) = atlas.uv(piece, 0, 0), atlas.uv(piece, 1, 1)
    draw(mesh, "o_atlas", ((u0, v0), (u1, v1)))


def sign(builder, cx, cz):
    """Emerald's town sign as a small metal board on two legs: the board has thickness (its top and sides in the
    frame's metal), its face the painted panel, a shadow on the ground under it."""
    mesh = builder.mesh
    ground_shadow(mesh, cx, cz + 1, 18, 7)
    for px in (cx - 6, cx + 4):
        tbox(mesh, "o_metal", px, px + 2, cz - 1, cz + 1, 0, 6, ("front", "left", "right"))
    # The board leans back, so that its face looks at the camera as Emerald's signs face the player
    x0, x1, zb, yb, lean, height, thick = cx - 8, cx + 8, cz + 1.5, GROUND_Y + 5, 7, 11, 2
    zt, yt = zb - lean, yb + height
    atlas_quad(mesh, builder.atlas, "sign", [(x0, yt, zt), (x0, yb, zb), (x1, yb, zb), (x1, yt, zt)], 1.0, 0.92)
    tquad(mesh, "o_metal", [(x0, yt + 0.8, zt - thick), (x0, yt, zt), (x1, yt, zt), (x1, yt + 0.8, zt - thick)], 16, 2,
          1.0, 0.9)
    for xa, light in ((x0, 0.8), (x1, 0.62)):
        tquad(mesh, "o_metal", [(xa, yt, zt), (xa, yb, zb), (xa, yb, zb - thick), (xa, yt + 0.8, zt - thick)], 2, height,
              light, 0.9)


# ---------------------------------------------------------------- buildings

# The walls' heights: Emerald squashes its buildings (a house's wall is barely the player's height); in 3D they stand
# at Black 2's scale, a storey and a half, so that the player is a third of the house as in Black and White
WALL = {"house": 48, "small_house": 44, "lab": 56, "service": 46}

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
    if kind in ("house", "small_house"):
        return house_v2(chunks, atlas, kind, bx, bz, w, h, door)
    if kind == "lab":
        return lab_v2(chunks, atlas, bx, bz, w, h, door)
    return service_v3(chunks, atlas, kind, bx, bz, w, h, door)
    mesh = chunks.at(bz + h - 1)
    b = Builder(mesh, "o_atlas", atlas)
    x0, x1 = bx * 16 + 1, (bx + w) * 16 - 1
    z1 = (bz + h) * 16 - 2
    if kind == "house":
        z0 = (bz + 2) * 16
        front = "house_front_r" if door[0] - bx >= w // 2 else "house_front_l"
        walls(b, x0, x1, z0, z1, WALL["house"], front, "plaster")
        y = GROUND_Y + WALL["house"]
        roof(mesh, "o_roof_or", x0 - 5, x1 + 5, z0 - 6, z1 + 6, y, y + 14, 14, 12)
        # The upper storey's white band and roof, set back, as Emerald's two-tier roof
        ux0, ux1, uz0, uz1 = x0 + 12, x1 - 12, z0 + 2, z1 - 20
        b.box(ux0, ux1, uz0, uz1, y + 14, y + 22, front="fascia", left="fascia", right="fascia")
        roof(mesh, "o_roof_or", ux0 - 6, ux1 + 6, uz0 - 6, uz1 + 6, y + 22, y + 44, 10, (uz1 - uz0 + 12) / 2)
    elif kind == "small_house":
        z0 = (bz + 1) * 16 + 8
        walls(b, x0, x1, z0, z1, WALL["small_house"], "small_front", "plaster")
        y = GROUND_Y + WALL["small_house"]
        roof(mesh, "o_roof_br", x0 - 5, x1 + 5, z0 - 6, z1 + 6, y, y + 30, 12, (z1 - z0 + 12) / 2)
    elif kind == "lab":
        z0 = (bz + 2) * 16 + 4
        walls(b, x0, x1, z0, z1, WALL["lab"], "lab_front", "lab_side")
        y = GROUND_Y + WALL["lab"]
        roof(mesh, "o_roof_ol", x0 - 4, x1 + 4, z0 - 10, z1 + 5, y, y + 10, 6, 14)
        # The light coping along the back of the roof and the round vent
        b.box(x0 - 4, x1 + 4, z0 - 14, z0 - 6, y, y + 4, top="parapet", front="parapet", left="parapet",
              right="parapet")
        cx, cz = (bx + 2) * 16 + 4, z0 + 8
        b.prism(cx, cz, 9, y + 6, y + 15, 12, "vent_side", top="vent_top")
    else:
        # The Pokémon Center and the Mart: white walls, a ribbed roof in their color with the Poké Ball emblem
        z0 = (bz + 1) * 16 + 8
        walls(b, x0, x1, z0, z1, WALL["service"], f"{kind}_front", "service_side")
        y = GROUND_Y + WALL["service"]
        material = "o_roof_rd" if kind == "center" else "o_roof_bl"
        ex0, ex1, ez0, ez1, rise = x0 - 4, x1 + 4, z0 - 4, z1 + 5, 26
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



# ---------------------------------------------------------------- buildings, v0.14: modelled parts

FACE_LIGHT = {"front": 0.96, "left": 0.84, "right": 0.7, "top": 1.0}


def tquad(mesh, material, corners, width, height, light=1.0, ao=0.82, u0=0.0, v0=0.0):
    """A quad with a tileable material (one repeat every 16 units): corners top-left, bottom-left, bottom-right,
    top-right; width and height in units; lit light at the top and light * ao at the bottom."""
    u1, v1 = u0 + width / 16, v0 + height / 16
    mesh.quad(material, corners, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)],
              [gray(light), gray(light * ao), gray(light * ao), gray(light)])


def tbox(mesh, material, x0, x1, z0, z1, y0, y1, faces=("front", "left", "right", "top"), ao=0.82, top_material=None):
    """A box with a tileable material on the faces the camera sees, from y0 to y1 above the ground."""
    a, b = GROUND_Y + y0, GROUND_Y + y1
    if "front" in faces:
        tquad(mesh, material, [(x0, b, z1), (x0, a, z1), (x1, a, z1), (x1, b, z1)], x1 - x0, y1 - y0,
              FACE_LIGHT["front"], ao, x0 / 16, -y1 / 16)
    if "left" in faces:
        tquad(mesh, material, [(x0, b, z0), (x0, a, z0), (x0, a, z1), (x0, b, z1)], z1 - z0, y1 - y0,
              FACE_LIGHT["left"], ao, z0 / 16, -y1 / 16)
    if "right" in faces:
        tquad(mesh, material, [(x1, b, z1), (x1, a, z1), (x1, a, z0), (x1, b, z0)], z1 - z0, y1 - y0,
              FACE_LIGHT["right"], ao, -z1 / 16, -y1 / 16)
    if "top" in faces:
        tquad(mesh, top_material or material, [(x0, b, z0), (x0, b, z1), (x1, b, z1), (x1, b, z0)], x1 - x0,
              z1 - z0, FACE_LIGHT["top"], 1.0, x0 / 16, z0 / 16)


def atlas_quad(mesh, atlas, piece, corners, light=1.0, ao=0.9):
    (u0, v0), (u1, v1) = atlas.uv(piece, 0, 0), atlas.uv(piece, 1, 1)
    mesh.quad("o_atlas", corners, [(u0, v0), (u0, v1), (u1, v1), (u1, v0)],
              [gray(light), gray(light * ao), gray(light * ao), gray(light)])


def front_wall(mesh, material, x0, x1, z, y0, y1, holes):
    """A front wall from x0 to x1 at z, from y0 to y1, with rectangular holes (hx0, hx1, hy0, hy1) cut out: drawn as
    vertical strips between the holes, and the pieces above and below each hole."""
    edges = sorted({x0, x1, *[h[0] for h in holes], *[h[1] for h in holes]})
    for a, b in zip(edges, edges[1:]):
        spans = [(y0, y1)]
        for hx0, hx1, hy0, hy1 in holes:
            if hx0 <= a and b <= hx1:
                spans = [part for lo, hi in spans for part in ((lo, min(hi, hy0)), (max(lo, hy1), hi)) if part[1] > part[0]]
        for lo, hi in spans:
            ya, yb = GROUND_Y + lo, GROUND_Y + hi
            t = (hi - y0) / (y1 - y0)
            u = (lo - y0) / (y1 - y0)
            light = FACE_LIGHT["front"]
            mesh.quad(material, [(a, yb, z), (a, ya, z), (b, ya, z), (b, yb, z)],
                      [(a / 16, -hi / 16), (a / 16, -lo / 16), (b / 16, -lo / 16), (b / 16, -hi / 16)],
                      [gray(light * (0.82 + 0.18 * t))] + [gray(light * (0.82 + 0.18 * u))] * 2
                      + [gray(light * (0.82 + 0.18 * t))])


# The doors: field props of Aspertia's bundle (the area's), repainted and refitted by doors.py, with Black 2's opening
# animations: the houses' swinging door (door01, hinged on its right edge) and the sliding glass doors (door_pc).
# Offsets put the prop's origin where its geometry fills the opening
DOOR_PROP, DOOR_PROP_X, DOOR_PROP_Y, DOOR_PROP_Z = 101, 10, 4, -2
GLASS_PROP, GLASS_PROP_Y, GLASS_PROP_Z = 93, 6, -3.5


def glass_doors(mesh, cx, z, half, bottom, top):
    """Sliding glass doors in the wall at z, from bottom to top: the prop (GLASS_PROP), the dark hall behind."""
    tquad(mesh, "o_wood", [(cx - half, GROUND_Y + top, z - 6), (cx - half, GROUND_Y + bottom, z - 6),
                           (cx + half, GROUND_Y + bottom, z - 6), (cx + half, GROUND_Y + top, z - 6)],
          2 * half, top - bottom, 0.18, 0.12)
    mesh.prop(GLASS_PROP, (cx, GROUND_Y + GLASS_PROP_Y, z + GLASS_PROP_Z))


def door_and_porch(mesh, atlas, cx, z, top=38, porch=True, roof_material="o_clay_or"):
    """A recessed front door at cx in the wall at z: its jambs and lintel in wood, the door 2 units in, a stone step,
    and a small tiled porch roof over it."""
    half = 10
    recess = 3
    # The door is a field prop that opens when the player goes in or comes out (DOOR_PROP); behind it, the dark hall
    tquad(mesh, "o_wood", [(cx - half, GROUND_Y + top - 4, z - recess - 4), (cx - half, GROUND_Y + 5, z - recess - 4),
                             (cx + half, GROUND_Y + 5, z - recess - 4), (cx + half, GROUND_Y + top - 4, z - recess - 4)],
          2 * half, top - 9, 0.18, 0.12)
    mesh.prop(DOOR_PROP, (cx + DOOR_PROP_X, GROUND_Y + DOOR_PROP_Y, z - recess + DOOR_PROP_Z))
    # The recess's sides (shaded) and the jambs
    for xa, light in ((cx - half, 0.6), (cx + half, 0.5)):
        tquad(mesh, "o_wood", [(xa, GROUND_Y + top, z - recess), (xa, GROUND_Y + 5, z - recess),
                               (xa, GROUND_Y + 5, z), (xa, GROUND_Y + top, z)], recess, top - 5, light, 0.85)
    tbox(mesh, "o_wood", cx - half - 3, cx - half, z - 1, z + 1.5, 5, top, ("front", "left", "top"))
    tbox(mesh, "o_wood", cx + half, cx + half + 3, z - 1, z + 1.5, 5, top, ("front", "right", "top"))
    tbox(mesh, "o_wood", cx - half - 3, cx + half + 3, z - 1, z + 1.5, top - 4, top, ("front", "top"))
    # The step
    tbox(mesh, "o_stone", cx - half - 2, cx + half + 2, z - recess, z + 5, 0, 3, ("front", "left", "right", "top"))
    if porch:
        # A little tiled roof over the door, on two brackets
        y0, y1, depth = GROUND_Y + top + 6, GROUND_Y + top + 1, 10
        mesh.quad(roof_material, [(cx - half - 6, y0, z), (cx - half - 6, y1, z + depth), (cx + half + 6, y1, z + depth),
                                  (cx + half + 6, y0, z)],
                  [(0, 0), (0, depth / 16), ((2 * half + 12) / 16, depth / 16), ((2 * half + 12) / 16, 0)],
                  [gray(1.0), gray(0.92), gray(0.92), gray(1.0)])
        tquad(mesh, "o_trim", [(cx - half - 6, y1, z + depth), (cx - half - 6, y1 - 2, z + depth),
                               (cx + half + 6, y1 - 2, z + depth), (cx + half + 6, y1, z + depth)], 2 * half + 12, 2,
              0.95, 0.9)
        for xa in (cx - half - 5, cx + half + 5):
            tquad(mesh, "o_wood", [(xa, y1 - 2, z + depth - 1), (xa, y1 - 2, z), (xa, y1 - 8, z), (xa, y1 - 2, z + depth - 1)],
                  depth, 6, 0.8, 0.8)


def window3d(mesh, atlas, cx, z, y0, w=30, h=17):
    """A window in the wall at z: the glass (a texture), a light frame standing out, a wooden sill under it."""
    atlas_quad(mesh, atlas, "window", [(cx - w / 2, GROUND_Y + y0 + h, z + 0.3), (cx - w / 2, GROUND_Y + y0, z + 0.3),
                                       (cx + w / 2, GROUND_Y + y0, z + 0.3), (cx + w / 2, GROUND_Y + y0 + h, z + 0.3)],
               1.0, 0.92)
    tbox(mesh, "o_trim", cx - w / 2 - 1.5, cx + w / 2 + 1.5, z, z + 1.2, y0 + h, y0 + h + 1.5, ("front", "top"))
    tbox(mesh, "o_wood", cx - w / 2 - 2.5, cx + w / 2 + 2.5, z, z + 3, y0 - 2, y0, ("front", "left", "right", "top"))


def eave_fascia(mesh, x0, x1, z0, z1, y, height=2.5):
    """The boards along the roof's eaves (front and sides), white, so that the roof reads thick."""
    for corners, length, light in (
            ([(x0, y, z1), (x0, y - height, z1), (x1, y - height, z1), (x1, y, z1)], x1 - x0, 0.95),
            ([(x0, y, z0), (x0, y - height, z0), (x0, y - height, z1), (x0, y, z1)], z1 - z0, 0.82),
            ([(x1, y, z1), (x1, y - height, z1), (x1, y - height, z0), (x1, y, z0)], z1 - z0, 0.68)):
        tquad(mesh, "o_trim", corners, length, height, light, 0.9)


# Emerald's buildings fill their tiles, and at Black 2's height they need all of it to keep their proportions: the
# walls stand SPREAD units past the tiles' edges (the collision stays on Emerald's tiles; a character walking alongside
# still clears them) and the eaves reach EAVE units past the walls.
SPREAD = 2
EAVE = 11


def house_v2(chunks, atlas, kind, bx, bz, w, h, door):
    """Emerald's houses as modelled buildings at Black 2's scale: a stone base, plastered (Littleroot) or planked
    (Oldale) walls with wooden corner posts and a beam under the eaves, a recessed door under a small porch roof, a
    framed window, and a clay tile roof with thick eaves (two tiers for Littleroot's, as Emerald draws them)."""
    mesh = chunks.at(bz + h - 1)
    x0, x1 = bx * 16 - SPREAD, (bx + w) * 16 + SPREAD
    z1 = (bz + h) * 16 - 3
    big = kind == "house"
    z0 = (bz + 2) * 16 if big else (bz + 1) * 16 + 8
    height = WALL[kind]
    wall_material = "o_plaster" if big else "o_planks"
    roof_material = "o_clay_or" if big else "o_clay_br"
    cx = (door[0] + 0.5) * 16
    # Base, walls (the front with the door's and the window's openings), posts and beam
    tbox(mesh, "o_stone", x0 - 1.5, x1 + 1.5, z0 - 1, z1 + 1.5, 0, 5)
    tbox(mesh, wall_material, x0, x1, z0, z1, 5, height, ("left", "right"))
    front_wall(mesh, wall_material, x0, x1, z1, 5, height, [(cx - 10, cx + 10, 5, 38)])
    for px in (x0 - 1, x1 - 3):
        tbox(mesh, "o_wood", px, px + 4, z1 - 2, z1 + 1.5, 5, height, ("front", "left", "right"))
    tbox(mesh, "o_wood", x0 - 1, x1 + 1, z1 - 1, z1 + 2, height - 6, height, ("front", "left", "right"))
    door_and_porch(mesh, atlas, cx, z1, porch=True, roof_material=roof_material)
    # The window on the wider side of the door
    left_space, right_space = (cx - 13) - x0, x1 - (cx + 13)
    wx = (x0 + 3 + cx - 13) / 2 if left_space > right_space else (cx + 13 + x1 - 3) / 2
    window3d(mesh, atlas, wx, z1, 18, min(34, max(left_space, right_space) - 12))
    if big:
        # A side window too
        tquad(mesh, "o_trim", [(x0 - 0.3, GROUND_Y + 36, z0 + 14), (x0 - 0.3, GROUND_Y + 20, z0 + 14),
                               (x0 - 0.3, GROUND_Y + 20, z0 + 30), (x0 - 0.3, GROUND_Y + 36, z0 + 30)], 16, 16, 0.8, 0.9)
    y = GROUND_Y + height
    if big:
        roof(mesh, roof_material, x0 - EAVE, x1 + EAVE, z0 - 6, z1 + 9, y, y + 14, 16, 12)
        eave_fascia(mesh, x0 - EAVE, x1 + EAVE, z0 - 6, z1 + 9, y)
        # The upper storey: a white band with small windows, its own roof with a ridge
        ux0, ux1, uz0, uz1 = x0 + 12, x1 - 12, z0 + 2, z1 - 20
        tbox(mesh, "o_trim", ux0, ux1, uz0, uz1, height + 14, height + 23, ("front", "left", "right"))
        roof(mesh, roof_material, ux0 - 8, ux1 + 8, uz0 - 6, uz1 + 6, y + 23, y + 42, 10, (uz1 - uz0 + 12) / 2)
        eave_fascia(mesh, ux0 - 8, ux1 + 8, uz0 - 6, uz1 + 6, y + 23)
        rz = (uz0 + uz1) / 2
        tbox(mesh, "o_ridge", ux0 + 4 - 1, ux1 - 4 + 1, rz - 2, rz + 2, height + 42, height + 45)
    else:
        roof(mesh, roof_material, x0 - EAVE, x1 + EAVE, z0 - 6, z1 + 9, y, y + 30, 14, (z1 - z0 + 15) / 2)
        eave_fascia(mesh, x0 - EAVE, x1 + EAVE, z0 - 6, z1 + 9, y)
        rz = (z0 - 6 + z1 + 7) / 2
        tbox(mesh, "o_ridge", x0 + 6 - 1, x1 - 6 + 1, rz - 2, rz + 2, height + 30, height + 33)


def lab_v2(chunks, atlas, bx, bz, w, h, door):
    """Professor Birch's lab: a stone base, light stone walls with a green band under the roof, grey pilasters at the
    corners and around the glass doors, two green-framed windows, the olive ribbed roof with its coping and round
    vent."""
    mesh = chunks.at(bz + h - 1)
    b = Builder(mesh, "o_atlas", atlas)
    x0, x1 = bx * 16 - SPREAD, (bx + w) * 16 + SPREAD
    z1 = (bz + h) * 16 - 3
    z0 = (bz + 2) * 16 + 4
    height = WALL["lab"]
    cx = (door[0] + 0.5) * 16
    tbox(mesh, "o_stone", x0 - 1.5, x1 + 1.5, z0 - 1, z1 + 1.5, 0, 5)
    tbox(mesh, "o_labwall", x0, x1, z0, z1, 5, height - 8, ("left", "right"))
    front_wall(mesh, "o_labwall", x0, x1, z1, 5, height - 8, [(cx - 12, cx + 12, 5, 40)])
    tbox(mesh, "o_green", x0 - 1, x1 + 1, z0 - 1, z1 + 1, height - 8, height, ("front", "left", "right"))
    for px in (x0 - 1.5, x1 - 4.5, cx - 17, cx + 12):
        tbox(mesh, "o_metal", px, px + 5, z1 - 1, z1 + 2, 5, height - 8, ("front", "left", "right"))
    glass_doors(mesh, cx, z1, 12, 5, 40)
    tbox(mesh, "o_metal", cx - 12, cx + 12, z1 - 2, z1 + 0.5, 40, 43, ("front", "top"))
    tbox(mesh, "o_stone", cx - 14, cx + 14, z1 - 2, z1 + 5, 0, 3, ("front", "left", "right", "top"))
    span = (cx - 17) - x0
    for i in range(2):
        window3d(mesh, atlas, x0 + span * (i + 0.5) / 2 + 2, z1, 20, min(26, span / 2 - 8), 16)
    y = GROUND_Y + height
    # Emerald's lab roof: a low tiled slope toward the front, and at the back a flat light deck behind a white edge
    deck_z = z0 + 6
    mesh.quad("o_roof_ol", [(x0 - EAVE, y + 12, deck_z), (x0 - EAVE, y, z1 + 6), (x1 + EAVE, y, z1 + 6), (x1 + EAVE, y + 12, deck_z)],
              [(x0 / 16, deck_z / 16), (x0 / 16, (z1 + 6) / 16 + 0.6), (x1 / 16, (z1 + 6) / 16 + 0.6),
               (x1 / 16, deck_z / 16)], [gray(1.0), gray(0.88), gray(0.88), gray(1.0)])
    for xa, light, sign in ((x0 - EAVE, 0.82, 1), (x1 + EAVE, 0.66, -1)):
        mesh.quad("o_roof_ol", [(xa, y + 12, deck_z), (xa, y, deck_z), (xa, y, z1 + 6), (xa, y, z1 + 6)],
                  [(0, 0), (0, 0.8), (2, 0.8), (2, 0.8)], [gray(light)] * 4)
    eave_fascia(mesh, x0 - EAVE, x1 + EAVE, z0 - 10, z1 + 6, y)
    tbox(mesh, "o_deck", x0 - EAVE, x1 + EAVE, z0 - 10, deck_z, height, height + 12, ("left", "right", "top"))
    tbox(mesh, "o_trim", x0 - EAVE, x1 + EAVE, deck_z - 1.5, deck_z + 0.5, height + 12, height + 14, ("front", "left", "right", "top"))
    # The chimney: a square concrete base sloping into the roof, and a round stack with a ring top
    vx, vz = (bx + 2) * 16 + 6, deck_z + 10
    tbox(mesh, "o_concrete", vx - 11, vx + 11, vz - 8, vz + 9, 6, 14, ("front", "left", "right", "top"))
    b.prism(vx, vz, 9, y + 14, y + 22, 14, "vent_side", top="vent_top")


def service_v2(chunks, atlas, kind, bx, bz, w, h, door):
    """The Pokémon Center and the Mart: a pale blue base, white walls with a band of the building's color under a
    rounded roof of that color, sliding glass doors under a canopy, the name plate, wide windows, the emblem."""
    mesh = chunks.at(bz + h - 1)
    x0, x1 = bx * 16 + 2, (bx + w) * 16 - 2
    z1 = (bz + h) * 16 - 3
    z0 = (bz + 1) * 16 + 8
    height = WALL["service"]
    cx = (door[0] + 0.5) * 16
    color = "o_red" if kind == "center" else "o_blue"
    tbox(mesh, "o_bluebase", x0 - 1.5, x1 + 1.5, z0 - 1, z1 + 1.5, 0, 7)
    tbox(mesh, "o_white", x0, x1, z0, z1, 7, height - 9, ("left", "right"))
    front_wall(mesh, "o_white", x0, x1, z1, 7, height - 9, [(cx - 13, cx + 13, 7, 38)])
    tbox(mesh, color, x0 - 1, x1 + 1, z0 - 1, z1 + 1, height - 9, height, ("front", "left", "right"))
    glass_doors(mesh, cx, z1, 13, 7, 38)
    # The canopy over the doors, in the building's color
    tbox(mesh, color, cx - 17, cx + 17, z1, z1 + 8, 38, 41, ("front", "left", "right", "top"))
    tbox(mesh, "o_bluebase", cx - 15, cx + 15, z1 - 2, z1 + 5, 0, 3, ("front", "left", "right", "top"))
    # The name plate on the other side, and a wide window
    left_space, right_space = (cx - 17) - x0, x1 - (cx + 17)
    plate_x = (cx + 17 + x1) / 2 if right_space >= left_space else (x0 + cx - 17) / 2
    plate_w = min(32, max(left_space, right_space) - 6)
    atlas_quad(mesh, atlas, f"plate_{'pc' if kind == 'center' else 'mart'}",
               [(plate_x - plate_w / 2, GROUND_Y + 34, z1 + 0.4), (plate_x - plate_w / 2, GROUND_Y + 34 - plate_w / 4, z1 + 0.4),
                (plate_x + plate_w / 2, GROUND_Y + 34 - plate_w / 4, z1 + 0.4), (plate_x + plate_w / 2, GROUND_Y + 34, z1 + 0.4)],
               1.0, 0.95)
    window_x = (x0 + cx - 17) / 2 if right_space >= left_space else (cx + 17 + x1) / 2
    window_w = min(left_space, right_space) - 8
    if window_w >= 10:
        window3d(mesh, atlas, window_x, z1, 14, window_w, 14)
    y = GROUND_Y + height
    material = "o_roof_rd" if kind == "center" else "o_roof_bl"
    ex0, ex1, ez0, ez1, rise = x0 - 4, x1 + 4, z0 - 4, z1 + 5, 26
    vault(mesh, material, ex0, ex1, ez0, ez1, y, rise)
    (u0, v0), (u1, v1) = atlas.uv(f"{kind}_emblem", 0, 0), atlas.uv(f"{kind}_emblem", 1, 1)
    depth = ez1 - ez0

    def front(t, dx):
        a = math.pi / 2 * t
        return (cx + dx, y + rise * math.sin(a) + 1.0 * math.cos(a), ez1 - depth / 2 * (1 - math.cos(a)) + 1.0)
    strips = 4
    for i in range(strips):
        ta, tb = 0.85 - 0.7 * i / strips, 0.85 - 0.7 * (i + 1) / strips
        va, vb = v0 + (v1 - v0) * i / strips, v0 + (v1 - v0) * (i + 1) / strips
        mesh.quad("o_atlas", [front(ta, -11), front(tb, -11), front(tb, 11), front(ta, 11)],
                  [(u0, va), (u0, vb), (u1, vb), (u1, va)], [gray(1.0)] * 4)


# The Pokémon Center and the Mart (v0.15), after Emerald's: a footprint with cut front corners, a pale blue stone
# base, white walls with a pale blue stripe, a band of the building's color (red, blue) carrying the Poké Ball emblem,
# a low standing-seam roof with a flat top, raised in the middle for the Pokémon Center; colors softened
SERVICE = {"center": {"band": "o_band_rd", "roof": "o_stripes_lo", "top": "o_stripes", "crown": True},
           "mart": {"band": "o_band_bl", "roof": "o_seam_bl", "top": "o_seam_bll", "crown": False}}


def octagon_ring(mesh, material, x0, x1, z0, z1, cut, y0, y1, holes=(), light=1.0):
    """The walls of a box whose two front corners are cut by `cut`, from y0 to y1 above the ground: the front (with
    holes), the two cut faces and the two sides."""
    front_wall(mesh, material, x0 + cut, x1 - cut, z1, y0, y1, holes)
    a, b = GROUND_Y + y0, GROUND_Y + y1
    diagonal = math.hypot(cut, cut)
    for (xa, za), (xb, zb), face in (((x0, z1 - cut), (x0 + cut, z1), 0.9), ((x1 - cut, z1), (x1, z1 - cut), 0.8)):
        tquad(mesh, material, [(xa, b, za), (xa, a, za), (xb, a, zb), (xb, b, zb)], diagonal, y1 - y0,
              face * light, 0.85, (xa + za) / 16 / 1.4142, -y1 / 16)
    tquad(mesh, material, [(x0, b, z0), (x0, a, z0), (x0, a, z1 - cut), (x0, b, z1 - cut)], z1 - cut - z0, y1 - y0,
          FACE_LIGHT["left"] * light, 0.85, z0 / 16, -y1 / 16)
    tquad(mesh, material, [(x1, b, z1 - cut), (x1, a, z1 - cut), (x1, a, z0), (x1, b, z0)], z1 - cut - z0, y1 - y0,
          FACE_LIGHT["right"] * light, 0.85, z0 / 16, -y1 / 16)


def octagon_roof(mesh, material, x0, x1, z0, z1, cut, y0, y1, inset):
    """A low roof over the cut footprint, its slopes rising `inset` inwards from the eaves at y0 to a flat top at y1;
    its seams run down each slope."""
    ix0, ix1, iz0, iz1 = x0 + inset, x1 - inset, z0 + inset, z1 - inset
    a, b = GROUND_Y + y0, GROUND_Y + y1
    slope = math.hypot(inset, y1 - y0) / 16
    # Front, cut corners (each a triangle folded into a quad), sides; the back is out of sight
    mesh.quad(material, [(ix0, b, iz1), (x0 + cut, a, z1), (x1 - cut, a, z1), (ix1, b, iz1)],
              [(ix0 / 16, 0), ((x0 + cut) / 16, slope), ((x1 - cut) / 16, slope), (ix1 / 16, 0)],
              [gray(1.0), gray(0.9), gray(0.9), gray(1.0)])
    for (xa, za), (xb, zb), (px, pz), light in (((x0, z1 - cut), (x0 + cut, z1), (ix0, iz1), 0.9),
                                                 ((x1 - cut, z1), (x1, z1 - cut), (ix1, iz1), 0.8)):
        u = lambda x, z: (x + z) / 16 / 1.4142  # noqa: E731
        mesh.quad(material, [(px, b, pz), (xa, a, za), (xb, a, zb), (px, b, pz)],
                  [(u(px, pz), 0), (u(xa, za), slope), (u(xb, zb), slope), (u(px, pz), 0)], [gray(light)] * 4)
    mesh.quad(material, [(ix0, b, iz0), (x0, a, z0), (x0, a, z1 - cut), (ix0, b, iz1)],
              [(iz0 / 16, 0), (z0 / 16, slope), ((z1 - cut) / 16, slope), (iz1 / 16, 0)], [gray(0.84)] * 4)
    mesh.quad(material, [(ix1, b, iz1), (x1, a, z1 - cut), (x1, a, z0), (ix1, b, iz0)],
              [(iz1 / 16, 0), ((z1 - cut) / 16, slope), (z0 / 16, slope), (iz0 / 16, 0)], [gray(0.72)] * 4)
    mesh.quad(material, [(ix0, b, iz0), (ix0, b, iz1), (ix1, b, iz1), (ix1, b, iz0)],
              [(ix0 / 16, 0), (ix0 / 16, (iz1 - iz0) / 16), (ix1 / 16, (iz1 - iz0) / 16), (ix1 / 16, 0)],
              [gray(1.02)] * 4)


def service_v3(chunks, atlas, kind, bx, bz, w, h, door):
    """The Pokémon Center and the Mart (SERVICE)."""
    style = SERVICE[kind]
    mesh = chunks.at(bz + h - 1)
    x0, x1 = bx * 16 - SPREAD, (bx + w) * 16 + SPREAD
    z1 = (bz + h) * 16 - 3
    z0 = (bz + 1) * 16 + 6
    cut = 9
    cx = (door[0] + 0.5) * 16
    wall_top, band_top, roof_top = 40, 54, 62
    # The stone base, the walls (the doors' opening), the pale stripe along their foot
    octagon_ring(mesh, "o_bluebase", x0 - 1.5, x1 + 1.5, z0 - 1.5, z1 + 1.5, cut + 0.6, 0, 6)
    tbox(mesh, "o_bluebase", x0, x1, z0, z1, 5.9, 6, ("top",))
    octagon_ring(mesh, "o_wallsv", x0, x1, z0, z1, cut, 15, wall_top, [(cx - 13, cx + 13, 15, 38)])
    octagon_ring(mesh, "o_stripe", x0 + 0.3, x1 - 0.3, z0, z1 + 0.3, cut, 6, 15, [(cx - 13, cx + 13, 6, 15)])
    glass_doors(mesh, cx, z1, 13, 7, 38)
    # A grey frame around the doors and a step before them
    for xa in (cx - 15, cx + 13):
        tbox(mesh, "o_metal", xa, xa + 2, z1 - 0.5, z1 + 1, 6, 40, ("front", "left", "right"))
    tbox(mesh, "o_metal", cx - 15, cx + 15, z1 - 0.5, z1 + 1, 38, 40, ("front",))
    tbox(mesh, "o_bluebase", cx - 15, cx + 15, z1, z1 + 5, 0, 3, ("front", "left", "right", "top"))
    # The band of the building's color, standing out a little, its top edge light
    octagon_ring(mesh, style["band"], x0 - 2, x1 + 2, z0 - 2, z1 + 2, cut + 0.8, wall_top, band_top)
    octagon_ring(mesh, "o_trim", x0 - 2.5, x1 + 2.5, z0 - 2.5, z1 + 2.5, cut + 1, band_top - 1.2, band_top)
    # The roof: low slopes to a flat top; the Pokémon Center's middle stands higher, as Emerald draws it
    octagon_roof(mesh, style["roof"], x0 - 5, x1 + 5, z0 - 2.5, z1 + 4, cut + 2, band_top, roof_top, 14)
    if style["crown"]:
        mx = (x0 + x1) / 2
        octagon_ring(mesh, style["top"], mx - 16, mx + 16, z0 + 12, z1 - 14, 4, roof_top, roof_top + 7, light=1.05)
        octagon_roof(mesh, style["top"], mx - 17, mx + 17, z0 + 11, z1 - 13, 5, roof_top + 7, roof_top + 11, 6)
    else:
        octagon_roof(mesh, style["top"], x0 + 9.5, x1 - 9.5, z0 + 9.5, z1 - 9.5, 2, roof_top, roof_top + 0.2, 0.1)
    # The emblem on the band, in the middle of the front, standing out over the roof's edge
    mx = (x0 + x1) / 2
    size, middle = 26, (wall_top + band_top) / 2 + 2
    atlas_quad(mesh, atlas, f"{kind}_emblem", [(mx - size / 2, GROUND_Y + middle + size / 2, z1 + 2.6),
                                               (mx - size / 2, GROUND_Y + middle - size / 2, z1 + 2.6),
                                               (mx + size / 2, GROUND_Y + middle - size / 2, z1 + 2.6),
                                               (mx + size / 2, GROUND_Y + middle + size / 2, z1 + 2.6)], 1.0, 0.95)
    # The name plate on the wall beside the doors, on the wider side
    left_space, right_space = (cx - 15) - (x0 + cut), (x1 - cut) - (cx + 15)
    plate_x = (cx + 15 + x1 - cut) / 2 if right_space >= left_space else (x0 + cut + cx - 15) / 2
    plate_w = max(14, min(28, max(left_space, right_space) - 1))
    # Emerald's "P.C" is a big sign (a third of the front), the Mart's name a plate
    plate_h = plate_w / 2 if kind == "center" else plate_w / 4
    plate_top = 36 if kind == "center" else 32
    atlas_quad(mesh, atlas, f"plate_{'pc' if kind == 'center' else 'mart'}",
               [(plate_x - plate_w / 2, GROUND_Y + plate_top, z1 + 0.4),
                (plate_x - plate_w / 2, GROUND_Y + plate_top - plate_h, z1 + 0.4),
                (plate_x + plate_w / 2, GROUND_Y + plate_top - plate_h, z1 + 0.4),
                (plate_x + plate_w / 2, GROUND_Y + plate_top, z1 + 0.4)], 1.0, 0.95)


# ---------------------------------------------------------------- output

# The moving truck by the player's house (Emerald's OBJ_EVENT_GFX_TRUCK at (2, 10), its cab to the west and its open
# back door to the east, where the player steps out at (3, 9)): Littleroot's tiles it covers
TRUCK_TILES = [(x, z) for x in range(0, 3) for z in (9, 10)]


def truck(chunks, atlas):
    """The moving truck: a long indigo cargo box with a lighter roof and the Poké Ball logo, a white cab with its
    windscreen and side window, a dark chassis and four tyres, a shadow under it."""
    ox, oz = MAPS["LittlerootTown"]
    x0, x1 = (ox + 0.3) * 16, (ox + 2.95) * 16
    z0, z1 = (oz + 9) * 16 + 3, (oz + 11) * 16 - 3
    mesh = chunks.at(oz + 10)
    ground_shadow(mesh, (x0 + x1) / 2 + 2, (z0 + z1) / 2 + 2, x1 - x0 + 8, z1 - z0 + 6)
    for wx in (x0 + 9, x1 - 11):
        for wz in (z0 + 1, z1 - 4):
            tbox(mesh, "o_tire", wx - 5, wx + 5, wz, wz + 3, 0, 9, ao=0.7)
    tbox(mesh, "o_tire", x0 + 3, x1 - 2, z0 + 4, z1 - 4, 4, 8, ao=0.8)
    cab = x0 + 14
    # The cab: a lower box with a sloped windscreen toward the west
    tbox(mesh, "o_cab", x0, cab, z0 + 1, z1 - 1, 6, 18, ("front", "left", "top"))
    tbox(mesh, "o_cab", x0 + 4, cab, z0 + 1, z1 - 1, 18, 28, ("front", "top"))
    y0, y1 = GROUND_Y + 18, GROUND_Y + 28
    tquad(mesh, "o_glass", [(x0 + 4, y1, z0 + 1), (x0, y0, z0 + 1), (x0, y0, z1 - 1), (x0 + 4, y1, z1 - 1)],
          z1 - z0 - 2, 11, 1.0, 0.85)
    tquad(mesh, "o_glass", [(x0 + 6, y1 - 2, z1 - 0.8), (x0 + 6, y0 + 1, z1 - 0.8), (cab - 2, y0 + 1, z1 - 0.8),
                            (cab - 2, y1 - 2, z1 - 0.8)], cab - x0 - 8, 7, 1.0, 0.85)
    # The cargo box, its roof a lighter band, the logo on its side, the back door's seams on the east
    tbox(mesh, "o_truck", cab + 1, x1, z0, z1, 6, 40, ("front", "left", "right"))
    tbox(mesh, "o_trucktop", cab + 1, x1, z0, z1, 40, 42, ("front", "left", "right", "top"), ao=1.0)
    cx, cy, size = (cab + 1 + x1) / 2 + 4, GROUND_Y + 23, 24
    atlas_quad(mesh, atlas, "truck_logo", [(cx - size / 2, cy + size / 2, z1 + 0.3), (cx - size / 2, cy - size / 2, z1 + 0.3),
                                           (cx + size / 2, cy - size / 2, z1 + 0.3), (cx + size / 2, cy + size / 2, z1 + 0.3)])
    for seam in (z0 + 2, (z0 + z1) / 2, z1 - 2):
        tquad(mesh, "o_tire", [(x1 + 0.2, GROUND_Y + 39, seam + 0.6), (x1 + 0.2, GROUND_Y + 7, seam + 0.6),
                               (x1 + 0.2, GROUND_Y + 7, seam - 0.6), (x1 + 0.2, GROUND_Y + 39, seam - 0.6)], 1.2, 32, 0.8)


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
    truck(chunks, atlas)
    ox, oz = MAPS["LittlerootTown"]
    blocked |= {(ox + x, oz + z) for x, z in TRUCK_TILES}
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
