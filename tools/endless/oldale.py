#!/usr/bin/env python3
"""Endless Emerald: generates Oldale Town (Rosyères) in 3D in a new chunk north of Route 101.

    python3 tools/endless/oldale.py POKEEMERALD_DIR

Reads OldaleTown's layout (map.bin, 20x20 metatiles) from pokeemerald and writes the new map model
overworld_2_map01_20 (template: Route 101's chunk overworld_2_map01_21, right below it): model.glb, terrain_0.csv and
data.json. The town sits at the chunk's tiles (6, 12), in the same columns as Route 101 (route101.py), as Emerald
connects the two maps with an offset of 0; the way north out of the route climbs through the forest of the route's
chunk to the town's south side. The chunk is ZONE_FLOCCESY_TOWN in the overworld matrix, whose area (AREA_ROUTE_19)
is switched to Aspertia's (AREA_ASPERTIA_CITY): its texture set and prop bundle have the Pokémon Center (prop 0)
and the houses (305, 306) that stand for Oldale's Pokémon Center, Mart and houses. Route 101's textures have no
houses.

Then it moves Floccesy Town's events (res/field/events/floccesy_town.json, from the original commit, so the script
can be run again): the four doors lead to Floccesy's interiors (the Pokémon Center, and three houses for the Mart and
the houses), the town sign and three townsfolk go to Emerald's places, and the rest (Alder's scenes, the way to Pledge
Grove, items) into the forest, where the player can't reach them. Floccesy's own chunks, east of Route 19's east chunk,
stay the game's and can't be reached. The fly point moves in front of the Pokémon Center.
"""
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from littleroot import Mesh, ORIGINAL_COMMIT, ROOT, write_glb  # noqa: E402
from route101 import PATH, draw_forest, draw_ground, materials, original_glb, runs, unit  # noqa: E402
import route101  # noqa: E402

TEXTURES = "../../textures/aspertia_city/"
CHUNK = "overworld_2_map01_20"
TEMPLATE = "MAP_MODEL_OVERWORLD_2_MAP01_21"
MODEL_DIR = ROOT / "res/field/maps/models" / CHUNK
EVENTS = ROOT / "res/field/events/floccesy_town.json"
ZONE = ROOT / "res/field/zones/floccesy_town.json"
CHUNK_X, CHUNK_Z = 32, 640  # the chunk's first overworld tile
TOWN_X, TOWN_Z = 6, 12  # the town's place in the chunk's 32x32 tiles
GROUND_Y = 16.0
HEIGHT_GROUND = 51
TILE_TYPES = {"grass": 0x80001f, "flower": 0x80001f, "path": 0x800003, "tree": 0x810001, "wall": 0x810001}

TREES = {0x1d4, 0x1d5, 0x1d6, 0x1d7, 0x1dc, 0x1dd, 0x1e4, 0x1e5, 0x1e6, 0x1e7}
FLOWERS = {0x004}
POKEMON_CENTER, SIGN = 0, 151
HOUSES = {"ZONE_FLOCCESY_TOWN_3": 305, "ZONE_FLOCCESY_TOWN_2": 306, "ZONE_FLOCCESY_TOWN_4": 305}

# Oldale's doors (town tiles) and the Floccesy interiors behind them. The Mart's door moves one tile east, to the
# middle of Emerald's 4-tile building, since Black 2's house is 5 tiles wide
DOORS = {"ZONE_FLOCCESY_TOWN_POKEMON_CENTER": (6, 16), "ZONE_FLOCCESY_TOWN_3": (5, 7),
         "ZONE_FLOCCESY_TOWN_2": (14, 6), "ZONE_FLOCCESY_TOWN_4": (15, 16)}
TOWN_SIGN = (11, 9)
# Floccesy's townsfolk at Emerald's NPC places: the girl (16, 11), the Mart employee (13, 7), the footprints man (8, 9)
NPCS = {2: (16, 11), 3: (13, 8), 5: (8, 9)}


def emerald_town(pokeemerald):
    import struct
    data = (pokeemerald / "data/layouts/OldaleTown/map.bin").read_bytes()
    values = struct.unpack(f"<{len(data) // 2}H", data)
    kinds = {}
    for z in range(20):
        for x in range(20):
            metatile = values[z * 20 + x] & 0x3ff
            kinds[TOWN_X + x, TOWN_Z + z] = ("tree" if metatile in TREES else "flower" if metatile in FLOWERS else
                                             "path" if metatile in PATH else "grass")
    return kinds


def build_grid(town):
    """The kinds of the chunk's tiles and of 8 tiles beyond its west, north and east sides (forest everywhere but the
    town; the south side is Route 101's chunk), the props as (res_id, x, z, centered) and the blocked tiles."""
    kinds = {(x, z): "tree" for z in range(-8, 32) for x in range(-8, 40)}
    kinds.update(town)
    props = []

    def block(xs, zs):
        for x in xs:
            for z in zs:
                kinds[x, z] = "wall"

    for zone, (x, z) in DOORS.items():
        door_x, door_z = TOWN_X + x, TOWN_Z + z
        if zone == "ZONE_FLOCCESY_TOWN_POKEMON_CENTER":
            # Centered on the tile 2 north of its door, as in Floccesy, whose collision (map03_21's terrain) it
            # copies: 7 tiles wide from 3 rows above its center to the row below it, and the 5 tiles of the door's row
            props.append((POKEMON_CENTER, door_x, door_z - 2, True))
            block(range(door_x - 3, door_x + 4), range(door_z - 5, door_z))
            block(range(door_x - 2, door_x + 3), [door_z])
        else:
            # Its corner is the tile north of the door, as littleroot.py places Aspertia's houses
            props.append((HOUSES[zone], door_x, door_z - 1, False))
            block(range(door_x - 2, door_x + 3), range(door_z - 4, door_z + 1))
    sign_x, sign_z = TOWN_X + TOWN_SIGN[0], TOWN_Z + TOWN_SIGN[1]
    props.append((SIGN, sign_x, sign_z, True))
    kinds[sign_x, sign_z] = "wall"
    return kinds, props


def forest_cells(kinds):
    covered, cells = set(), []
    for z in range(-8, 32):
        for x in range(-8, 40):
            tiles = [(x + i, z + j) for j in (0, 1) for i in (0, 1)]
            if all(kinds.get(tile) == "tree" and tile not in covered for tile in tiles):
                cells.append((x, z))
                covered.update(tiles)
    return cells


def draw_outside(mesh):
    # Beyond the chunk's north and east sides: grass under the forest (draw_ground does the west side)
    mesh.quad("grass01ax", [(-384, GROUND_Y, -384), (-384, GROUND_Y, -256), (384, GROUND_Y, -256),
                            (384, GROUND_Y, -384)], [(-6, -6), (-6, -4), (6, -4), (6, -6)])
    mesh.quad("grass01ax", [(256, GROUND_Y, -256), (256, GROUND_Y, 256), (384, GROUND_Y, 256),
                            (384, GROUND_Y, -256)], [(4, -4), (4, 4), (6, 4), (6, -4)])


def draw_flowers(mesh, kinds):
    for z in range(32):
        for start, end in runs(x for x in range(32) if kinds[x, z] == "flower"):
            xa, xb, za, zb = unit(start), unit(end + 1), unit(z), unit(z + 1)
            count = end - start + 1
            mesh.quad("kisetu_hana", [(xa, 18.0, za), (xa, 18.0, zb), (xb, 18.0, zb), (xb, 18.0, za)],
                      [(0.5, 0), (0.5, 0.5), (0.5 + 0.5 * count, 0.5), (0.5 + 0.5 * count, 0)])


def write_terrain(kinds):
    with (MODEL_DIR / "terrain_0.csv").open("w", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["x", "z", "shape", "slope", "offset", "tile_type", "diagonal"])
        for z in range(32):
            for x in range(32):
                writer.writerow([x, z, 0, 0, HEIGHT_GROUND, TILE_TYPES[kinds[x, z]], 0])


def move_events(kinds):
    events = json.loads(subprocess.run(["git", "show", f"{ORIGINAL_COMMIT}:res/field/events/floccesy_town.json"],
                                       cwd=ROOT, check=True, capture_output=True, text=True).stdout)

    def world(town_tile):
        return CHUNK_X + TOWN_X + town_tile[0], CHUNK_Z + TOWN_Z + town_tile[1]

    # Forest tiles of the chunk's north-west corner, which no one can reach
    hidden = iter([(CHUNK_X + x, CHUNK_Z + z) for z in range(0, 9) for x in range(0, 5)])
    for warp in events["warps"]:
        x, z = world(DOORS[warp["zone"]]) if warp["zone"] in DOORS else next(hidden)
        warp["grid"].update({"x": x * 16 + 8, "z": z * 16 + 8, "y": 16, "width": 1, "height": 1})
    for event in events["bg_events"]:
        x, z = world(TOWN_SIGN) if event["script"] == "FloccesyTown_Sign_Prophecy" else next(hidden)
        event["grid"].update({"x": x, "y": z, "z": 16})
    for npc in events["npcs"]:
        x, z = world(NPCS[npc["id"]]) if npc["id"] in NPCS else next(hidden)
        npc["grid"].update({"x": x, "z": z, "y": 16 << 12})
        if npc["id"] in NPCS:
            assert kinds[x - CHUNK_X, z - CHUNK_Z] in ("grass", "path", "flower"), (npc["id"], x, z)
    for trigger in events["triggers"]:
        x, z = next(hidden)
        trigger["grid"].update({"x": x, "z": z, "y": 16, "width": 1, "height": 1})
    EVENTS.write_text(json.dumps(events, indent=4, ensure_ascii=False) + "\n")

    zone = json.loads(ZONE.read_text())
    zone["area"] = "AREA_ASPERTIA_CITY"
    x, z = world((DOORS["ZONE_FLOCCESY_TOWN_POKEMON_CENTER"][0], DOORS["ZONE_FLOCCESY_TOWN_POKEMON_CENTER"][1] + 1))
    zone["fly"] = {"x": x, "y": 0, "z": z}
    ZONE.write_text(json.dumps(zone, indent=4, ensure_ascii=False) + "\n")


def main():
    kinds, props = build_grid(emerald_town(Path(sys.argv[1])))
    mesh = Mesh()
    draw_ground(mesh, kinds)
    draw_outside(mesh)
    draw_flowers(mesh, kinds)
    draw_forest(mesh, forest_cells(kinds))
    placed = [(res_id, [float(unit(x) + (8 if centered else 0)), GROUND_Y, float(unit(z) + (8 if centered else 0))])
              for res_id, x, z, centered in props]
    name = next(node["name"] for node in original_glb(route101.CHUNK)["nodes"] if "mesh" in node)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    write_glb(MODEL_DIR / "model.glb", name, mesh, placed, materials(), TEXTURES)
    write_terrain(kinds)
    # The template's terrain splits, which no tile uses (every tile is flat)
    shutil.copy(route101.MODEL_DIR / "terrain_0_splits.csv", MODEL_DIR / "terrain_0_splits.csv")
    (MODEL_DIR / "data.json").write_text(json.dumps({
        "$schema": "../map_model.schema.json", "texture_set": "MAP_TEXTURE_SET_ASPERTIA_CITY",
        "written": True, "template": TEMPLATE}, indent=4) + "\n")
    move_events(kinds)
    counts = {}
    for (x, z), kind in kinds.items():
        if 0 <= x < 32 and 0 <= z < 32:
            counts[kind] = counts.get(kind, 0) + 1
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
