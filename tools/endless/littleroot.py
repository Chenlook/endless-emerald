#!/usr/bin/env python3
"""Endless Emerald: generates Littleroot Town (Bourg-en-Vol) in 3D in place of Aspertia City's two map chunks.

    python3 tools/endless/littleroot.py POKEEMERALD_DIR

Reads LittlerootTown's layout from pokeemerald (map.bin, 20x20 metatiles) and writes, for the chunks
overworld_2_map01_22 (north, the town) and overworld_2_map01_23 (south, forest): model.glb (written whole by the packer,
"written": true), terrain_0.csv (collision) and data.json. The geometry uses Aspertia City's texture set: a grass
ground, forests made like Black 2's (crossed tree planes under canopy layers), flowers, and Aspertia's props for the
houses, the lab and the signs. The materials are copied from the game's GLBs of these chunks (from the first commit,
so the script can be run again), so that their Nitro records and settings stay the game's.
"""
import csv
import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "res/field/maps/models"
ORIGINAL_COMMIT = "6c0346f42"
CHUNKS = ("overworld_2_map01_22", "overworld_2_map01_23")
TEXTURES = "../../textures/aspertia_city/"

# Placement of the town in the two chunks' 32x64 tile grid (chunk 22 is rows 0-31)
TOWN_X, TOWN_Z = 6, 8
GRID_W, GRID_H = 32, 64
GROUND_Y = 16.0
TILE_WALK = 0x800000
TILE_WALL = 0x810001
HEIGHT_GROUND = 51  # MAP_HEIGHT_OFFSET_TABLE index of y = 16 on a flat tile

# Emerald metatiles (primary general tileset + Petalburg secondary)
TREES = {0x1d4, 0x1d5, 0x1d6, 0x1d7, 0x1dc, 0x1dd, 0x1e4, 0x1e5, 0x1e6, 0x1e7}
FLOWERS = {0x004}

# Props of FIELD_PROPS_EXTERIOR_ASPERTIA_CITY: res_id, then the door's tile and the footprint relative to the prop's
# corner tile (the tile whose north-west corner is the prop's origin), as Aspertia City places them
HOUSE_1, HOUSE_2, BUILDING, SIGN, MAILBOX = 305, 306, 304, 151, 153
FOOTPRINTS = {
    HOUSE_1: ((0, 1), range(-2, 3), range(-3, 2)),
    HOUSE_2: ((0, 1), range(-2, 3), range(-3, 2)),
    BUILDING: ((-1, 1), range(-2, 3), range(-4, 2)),
}


def emerald_layout(pokeemerald):
    data = (pokeemerald / "data/layouts/LittlerootTown/map.bin").read_bytes()
    values = struct.unpack(f"<{len(data) // 2}H", data)
    return [[values[z * 20 + x] for x in range(20)] for z in range(20)]


def build_grid(layout):
    """Returns, for each tile of the 32x64 grid (and around it, for the forest beyond the chunks), its kind: 'tree',
    'flower' or 'grass', and the props as (res_id, corner x, corner z) in grid tiles, and the blocked tiles."""
    kinds = {}
    for z in range(-8, GRID_H + 8):
        for x in range(-8, GRID_W + 8):
            kinds[x, z] = "tree"
    for z, row in enumerate(layout):
        for x, value in enumerate(row):
            metatile = value & 0x3ff
            kinds[TOWN_X + x, TOWN_Z + z] = ("tree" if metatile in TREES else
                                             "flower" if metatile in FLOWERS else "grass")
    # The way north, to the chunk above (Route 19 for now): up from the town's exit, then west to the route's path
    for z in range(0, TOWN_Z):
        for x in (TOWN_X + 10, TOWN_X + 11):
            kinds[x, z] = "grass"
    for z in (0, 1):
        for x in range(8, TOWN_X + 12):
            kinds[x, z] = "grass"
    blocked = {key for key, kind in kinds.items() if kind == "tree"}
    props = []
    doors = {}

    def building(res_id, door_x, door_z, name):
        (dx, dz), xs, zs = FOOTPRINTS[res_id]
        corner = (TOWN_X + door_x - dx, TOWN_Z + door_z - dz)
        props.append((res_id, corner[0], corner[1], False))
        for x in xs:
            for z in zs:
                blocked.add((corner[0] + x, corner[1] + z))
                if kinds.get((corner[0] + x, corner[1] + z)) == "flower":
                    kinds[corner[0] + x, corner[1] + z] = "grass"
        doors[name] = (TOWN_X + door_x, TOWN_Z + door_z)

    # Emerald's doors: Brendan's house (5, 8), May's house (14, 8), Birch's lab (7, 16)
    building(HOUSE_1, 5, 8, "player_house")
    building(HOUSE_2, 14, 8, "rival_house")
    building(BUILDING, 7, 16, "lab")
    # Signs: the town's (15, 13) and the lab's (6, 17); the houses' mailboxes moved beside the wider houses
    signs = {"town_sign": (15, 13, SIGN), "lab_sign": (6, 17, SIGN),
             "player_mailbox": (8, 8, MAILBOX), "rival_mailbox": (11, 8, MAILBOX)}
    for name, (x, z, res_id) in signs.items():
        props.append((res_id, TOWN_X + x, TOWN_Z + z, True))
        blocked.add((TOWN_X + x, TOWN_Z + z))
        doors[name] = (TOWN_X + x, TOWN_Z + z)
    return kinds, blocked, props, doors


class Mesh:
    def __init__(self):
        self.groups = {}

    def quad(self, material, corners, uvs, normal=(0.0, 1.0, 0.0)):
        group = self.groups.setdefault(material, [])
        a, b, c, d = corners
        ua, ub, uc, ud = uvs
        group.append(((a, ua), (b, ub), (c, uc), normal))
        group.append(((a, ua), (c, uc), (d, ud), normal))


def forest(mesh, kinds, x0, x1, z0, z1):
    """Adds the forest geometry over the tree cells (2x2 tiles) whose center lies in the chunk's x and z range, in
    units relative to the chunk's center, as Black 2 draws its forests."""
    cells = set()
    for (x, z), kind in kinds.items():
        if kind == "tree" and x % 2 == 0 and z % 2 == 0 and all(
                kinds.get((x + i, z + j)) == "tree" for i in (0, 1) for j in (0, 1)):
            cells.add((x // 2, z // 2))
    mine = {(cx, cz) for cx, cz in cells if x0 <= cx * 32 + 16 < x1 and z0 <= cz * 32 + 16 < z1}
    # Canopy layers and the shadow, merged along x
    for cz in sorted({cz for _, cz in mine}):
        row = sorted(cx for cx, z in mine if z == cz)
        runs = []
        for cx in row:
            if runs and runs[-1][1] == cx - 1:
                runs[-1][1] = cx
            else:
                runs.append([cx, cx])
        for start, end in runs:
            xa, xb = start * 32, end * 32 + 32
            za, zb = cz * 32, cz * 32 + 32
            for material, y in (("ki02c", 19.0), ("ki03bx", 39.0), ("ki03dx", 62.296875)):
                mesh.quad(material, [(xa, y, za), (xa, y, zb), (xb, y, zb), (xb, y, za)],
                          [(0, 0), (0, 1), (end - start + 1, 1), (end - start + 1, 0)])
            # A plane along x through the cells' centers
            zc = za + 16
            mesh.quad("ki03ax", [(xa, 19.0, zc), (xb, 19.0, zc), (xb, 72.0, zc), (xa, 72.0, zc)],
                      [(0, 1), (end - start + 1, 1), (end - start + 1, 0), (0, 0)], (0.0, 0.0, 1.0))
    # Planes along z through the cells' centers, merged along z
    for cx in sorted({cx for cx, _ in mine}):
        column = sorted(cz for x, cz in mine if x == cx)
        runs = []
        for cz in column:
            if runs and runs[-1][1] == cz - 1:
                runs[-1][1] = cz
            else:
                runs.append([cz, cz])
        for start, end in runs:
            xc = cx * 32 + 16
            za, zb = start * 32, end * 32 + 32
            mesh.quad("ki03ax", [(xc, 19.0, za), (xc, 19.0, zb), (xc, 72.0, zb), (xc, 72.0, za)],
                      [(0, 1), (end - start + 1, 1), (end - start + 1, 0), (0, 0)], (1.0, 0.0, 0.0))


def original_glb(chunk):
    data = subprocess.run(["git", "show", f"{ORIGINAL_COMMIT}:res/field/maps/models/{chunk}/model.glb"],
                          cwd=ROOT, check=True, capture_output=True).stdout
    length = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:20 + length])


def original_materials():
    """The game's GLB materials of both chunks by name, with their texture's image name, chunk 22's first."""
    materials = {}
    for chunk in CHUNKS:
        doc = original_glb(chunk)
        for material in doc["materials"]:
            image = doc["images"][doc["textures"][material["pbrMetallicRoughness"]["baseColorTexture"]["index"]][
                "source"]]["uri"].rsplit("/", 1)[1]
            materials.setdefault(chunk, {})[material["name"]] = (material, image)
    return materials


def write_glb(path, name, mesh, props, materials):
    names = sorted(mesh.groups)
    doc = {"asset": {"version": "2.0", "generator": "Endless Emerald littleroot.py"},
           "extensionsUsed": ["KHR_materials_unlit"], "scene": 0,
           "scenes": [{"name": name, "nodes": []}], "nodes": [], "meshes": [{"name": name, "primitives": []}],
           "materials": [], "textures": [], "images": [], "samplers": [
               {"wrapS": 10497, "wrapT": 10497, "magFilter": 9728, "minFilter": 9728}],
           "accessors": [], "bufferViews": [], "buffers": [{"byteLength": 0}]}
    binary = bytearray()

    def view(data, target):
        offset = len(binary)
        binary.extend(data)
        binary.extend(b"\0" * (-len(binary) % 4))
        doc["bufferViews"].append({"buffer": 0, "byteOffset": offset, "byteLength": len(data), "target": target})
        return len(doc["bufferViews"]) - 1

    def accessor(values, kind, component, normalized=False, target=34962):
        fmt = {5126: "f", 5121: "B", 5125: "I"}[component]
        flat = [item for value in values for item in (value if isinstance(value, tuple) else (value,))]
        entry = {"bufferView": view(struct.pack(f"<{len(flat)}{fmt}", *flat), target), "componentType": component,
                 "count": len(values), "type": kind}
        if normalized:
            entry["normalized"] = True
        if kind == "VEC3" and component == 5126:
            entry["min"] = [min(v[i] for v in values) for i in range(3)]
            entry["max"] = [max(v[i] for v in values) for i in range(3)]
        doc["accessors"].append(entry)
        return len(doc["accessors"]) - 1

    for index, material_name in enumerate(names):
        material, image = materials[material_name]
        material = json.loads(json.dumps(material))
        material["pbrMetallicRoughness"]["baseColorTexture"] = {"index": index}
        doc["materials"].append(material)
        doc["textures"].append({"source": index, "sampler": 0})
        doc["images"].append({"uri": TEXTURES + image})
        positions, uvs, normals = [], [], []
        for a, b, c, normal in mesh.groups[material_name]:
            for position, uv in (a, b, c):
                positions.append(tuple(float(v) for v in position))
                uvs.append(tuple(float(v) for v in uv))
                normals.append(normal)
        count = len(positions)
        doc["meshes"][0]["primitives"].append({
            "attributes": {"POSITION": accessor(positions, "VEC3", 5126),
                           "TEXCOORD_0": accessor(uvs, "VEC2", 5126),
                           "COLOR_0": accessor([(255, 255, 255)] * count, "VEC3", 5121, True),
                           "NORMAL": accessor(normals, "VEC3", 5126)},
            "indices": accessor(list(range(count)), "SCALAR", 5125, target=34963),
            "material": index, "mode": 4})
    doc["nodes"].append({"name": name, "mesh": 0})
    doc["scenes"][0]["nodes"].append(0)
    for number, (res_id, translation) in enumerate(props):
        doc["nodes"].append({"name": f"bw2_prop_{number:04d}_id_{res_id:05d}", "translation": translation,
                             "rotation": [0, 0.0, 0, 1.0]})
        doc["scenes"][0]["nodes"].append(len(doc["nodes"]) - 1)
    doc["buffers"][0]["byteLength"] = len(binary)
    encoded = json.dumps(doc, indent=2).encode()
    encoded += b" " * (-len(encoded) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(encoded) + len(binary))
                     + struct.pack("<I4s", len(encoded), b"JSON") + encoded
                     + struct.pack("<I4s", len(binary), b"BIN\0") + bytes(binary))


def main():
    pokeemerald = Path(sys.argv[1])
    layout = emerald_layout(pokeemerald)
    kinds, blocked, props, doors = build_grid(layout)
    materials = original_materials()
    for index, chunk in enumerate(CHUNKS):
        model_dir = MODELS / chunk
        z_base = index * 32
        name = original_glb(chunk)["nodes"][1]["name"]
        mesh = Mesh()
        # Grid tile (x, z) of this chunk spans units [x * 16 - 256, +16) and [(z - z_base) * 16 - 256, +16)
        ox, oz = -256, -256 - z_base * 16
        # The ground: one quad over the chunk and the forest beyond its sides (and beyond the south edge for the
        # last chunk), one texture repeat per 64 units
        za = -256
        zb = 256 if index == 0 else 384
        mesh.quad("grass01ax", [(-384, GROUND_Y, za), (-384, GROUND_Y, zb), (384, GROUND_Y, zb), (384, GROUND_Y, za)],
                  [(-6, za / 64), (-6, zb / 64), (6, zb / 64), (6, za / 64)])
        for (x, z), kind in kinds.items():
            if kind == "flower" and z_base <= z < z_base + 32:
                xa, za_ = x * 16 + ox, z * 16 + oz
                mesh.quad("kisetu_hana", [(xa, 18.0, za_), (xa, 18.0, za_ + 16), (xa + 16, 18.0, za_ + 16),
                                          (xa + 16, 18.0, za_)], [(0.5, 0), (0.5, 0.5), (1, 0.5), (1, 0)])
        # The forest, in grid units shifted to this chunk: its cells whose centers fall in the chunk (and beyond
        # its sides; the south chunk takes the forest beyond the south edge)
        unit_kinds = {(x, z - z_base): kind for (x, z), kind in kinds.items()}
        local = Mesh()
        forest(local, unit_kinds, -128, 32 * 16 + 128, 0, 32 * 16 + (128 if index == 1 else 0))
        for material, triangles in local.groups.items():
            for a, b, c, normal in triangles:
                moved = tuple(((p[0] - 256, p[1], p[2] - 256), uv) for p, uv in (a, b, c))
                mesh.groups.setdefault(material, []).append((*moved, normal))
        chunk_props = []
        for res_id, x, z, centered in props:
            if z_base <= z < z_base + 32:
                offset = 8 if centered else 0
                chunk_props.append((res_id, [float(x * 16 + ox + offset), GROUND_Y, float(z * 16 + oz + offset)]))
        chunk_materials = {**materials[CHUNKS[1 - index]], **materials[chunk]}
        write_glb(model_dir / "model.glb", name, mesh, chunk_props, chunk_materials)
        with (model_dir / "terrain_0.csv").open("w", newline="") as output:
            writer = csv.writer(output, lineterminator="\n")
            writer.writerow(["x", "z", "shape", "slope", "offset", "tile_type", "diagonal"])
            for z in range(32):
                for x in range(32):
                    wall = (x, z + z_base) in blocked
                    writer.writerow([x, z, 0, 0, HEIGHT_GROUND, TILE_WALL if wall else TILE_WALK, 0])
        (model_dir / "data.json").write_text(json.dumps({
            "$schema": "../map_model.schema.json", "texture_set": "MAP_TEXTURE_SET_ASPERTIA_CITY",
            "written": True}, indent=4) + "\n")
    print(json.dumps(doors))


if __name__ == "__main__":
    main()
