#!/usr/bin/env python3
"""Endless Emerald: generates Route 101 in 3D in place of Route 19's west chunk, north of Littleroot Town.

    python3 tools/endless/route101.py POKEEMERALD_DIR

Reads Route101's layout (map.bin, 20x20 metatiles) and its metatile behaviors from pokeemerald and writes, for the
chunk overworld_2_map01_21 (ZONE_ROUTE_19, right above Littleroot's chunk 22): model.glb (written whole by the packer),
terrain_0.csv (collision) and data.json. The route sits at the chunk's tiles (6, 12), so its south exit (columns 10
and 11) lines up with Littleroot's north exit, as Emerald connects the two maps with an offset of 0. The geometry uses
Route 19's GLB's materials with Aspertia's texture set (MAP_TEXTURE_SET_ASPERTIA_CITY), and the zone takes Aspertia's
area: the game loads one area (textures and props) when the player enters a map and keeps it while they walk across
chunks, so Littleroot, Route 101 and Oldale must share one (Aspertia's set has the same texture names). The model has a grass ground, dirt paths, tall
grass made like Black 2's (three stacked planes), ledges, forests as littleroot.py draws them and the route's sign. The way north (the route's
columns 8-11) goes straight up through the forest to Oldale Town's chunk above (oldale.py).

The tile types are the game's: tall grass 0x240004 (the encounter flag, TILE_CLASS_GRASS), a ledge 0x10075
(TILE_CLASS_LEDGE_DOWN, jumped over like Emerald's MB_JUMP_SOUTH), the grass ground 0x80001f, the dirt 0x800003 and
walls 0x810001.

Then it moves Route 19's events of this chunk (res/field/events/route_19.json, from the original commit, so the script
can be run again): the route sign and a youngster to Emerald's places, the rest (Bianca's capture scene, the gate,
items) into the forest, where the player can't reach them. Route 19's east chunk stays the game's, behind the forest.
"""
import csv
import json
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from littleroot import Mesh, ORIGINAL_COMMIT, ROOT, original_glb, write_glb  # noqa: E402

CHUNK = "overworld_2_map01_21"
MODEL_DIR = ROOT / "res/field/maps/models" / CHUNK
TEXTURES = "../../textures/aspertia_city/"
EVENTS = ROOT / "res/field/events/route_19.json"
CHUNK_X, CHUNK_Z = 32, 672  # the chunk's first overworld tile
ROUTE_X, ROUTE_Z = 6, 12  # the route's place in the chunk's 32x32 tiles
GROUND_Y = 16.0
HEIGHT_GROUND = 51
TILE_TYPES = {"grass": 0x80001f, "path": 0x800003, "tall": 0x240004, "ledge": 0x10075, "tree": 0x810001,
              "wall": 0x810001, "sign": 0x810001}
SIGN = 151

# Emerald's behaviors (include/constants/metatile_behaviors.h)
MB_TALL_GRASS = 0x02
MB_JUMP = {0x3b, 0x3e}  # south, south-east
# The general tileset's dirt path metatiles; everything else without collision is grass
PATH = set(range(0x1d0, 0x1d3)) | set(range(0x1d8, 0x1db)) | set(range(0x1e0, 0x1e3)) | {0x1d9}
ROUTE_SIGN = 0x003


def emerald_route(pokeemerald):
    data = (pokeemerald / "data/layouts/Route101/map.bin").read_bytes()
    values = struct.unpack(f"<{len(data) // 2}H", data)
    primary = (pokeemerald / "data/tilesets/primary/general/metatile_attributes.bin").read_bytes()
    secondary = (pokeemerald / "data/tilesets/secondary/petalburg/metatile_attributes.bin").read_bytes()

    def behavior(metatile):
        table, index = (primary, metatile) if metatile < 512 else (secondary, metatile - 512)
        return struct.unpack_from("<H", table, index * 2)[0] & 0xff

    kinds = {}
    for z in range(20):
        for x in range(20):
            value = values[z * 20 + x]
            metatile, collision = value & 0x3ff, (value >> 10) & 3
            mb = behavior(metatile)
            if mb == MB_TALL_GRASS:
                kind = "tall"
            elif mb in MB_JUMP:
                kind = "ledge"
            elif metatile == ROUTE_SIGN:
                kind = "sign"
            elif collision:
                # Trees, and the ledge's west end (0x06e), drawn as the ledge's face
                kind = "wall" if metatile == 0x06e else "tree"
            else:
                kind = "path" if metatile in PATH else "grass"
            kinds[ROUTE_X + x, ROUTE_Z + z] = kind
    return kinds


def build_grid(route):
    """The kinds of the chunk's tiles and of 8 tiles beyond its west side (forest everywhere but the route and the
    way north; the east side is Route 19's chunk and the north side Oldale Town's, oldale.py, which draw their own)."""
    kinds = {(x, z): "tree" for z in range(0, 32) for x in range(-8, 32)}
    kinds.update(route)
    # The way north to Oldale Town, straight up from the route's exit (the route's columns 8-11: dirt, then grass)
    for z in range(0, ROUTE_Z):
        for x in range(ROUTE_X + 8, ROUTE_X + 12):
            kinds[x, z] = "path" if x < ROUTE_X + 11 else "grass"
    return kinds


def forest_cells(kinds):
    """Covers the tree tiles with 2x2 cells, greedily in row order, at any alignment (Emerald's trees on this route
    aren't all on even tiles). Returns the cells' north-west tiles."""
    covered, cells = set(), []
    for z in range(0, 32):
        for x in range(-8, 32):
            block = [(x + i, z + j) for j in (0, 1) for i in (0, 1)]
            if all(kinds.get(tile) == "tree" and tile not in covered for tile in block):
                cells.append((x, z))
                covered.update(block)
    return cells


def runs(items):
    """Merges sorted integers into [start, end] runs of consecutive values."""
    result = []
    for item in sorted(items):
        if result and result[-1][1] == item - 1:
            result[-1][1] = item
        else:
            result.append([item, item])
    return result


def unit(tile):
    return tile * 16 - 256


def draw_forest(mesh, cells):
    # Canopy layers and a plane along x, merged over cells side by side (same row, 2 tiles apart)
    for z in sorted({z for _, z in cells}):
        row = sorted(x for x, cz in cells if cz == z)
        groups = []
        for x in row:
            if groups and groups[-1][1] == x - 2:
                groups[-1][1] = x
            else:
                groups.append([x, x])
        for start, end in groups:
            count = (end - start) // 2 + 1
            xa, xb, za, zb = unit(start), unit(end + 2), unit(z), unit(z + 2)
            for material, y in (("ki02c", 19.0), ("ki03bx", 39.0), ("ki03dx", 62.296875)):
                mesh.quad(material, [(xa, y, za), (xa, y, zb), (xb, y, zb), (xb, y, za)],
                          [(0, 0), (0, 1), (count, 1), (count, 0)])
            zc = za + 16
            mesh.quad("ki03ax", [(xa, 19.0, zc), (xb, 19.0, zc), (xb, 72.0, zc), (xa, 72.0, zc)],
                      [(0, 1), (count, 1), (count, 0), (0, 0)], (0.0, 0.0, 1.0))
    # Planes along z, merged over cells above one another
    for x in sorted({x for x, _ in cells}):
        column = sorted(z for cx, z in cells if cx == x)
        groups = []
        for z in column:
            if groups and groups[-1][1] == z - 2:
                groups[-1][1] = z
            else:
                groups.append([z, z])
        for start, end in groups:
            count = (end - start) // 2 + 1
            xc, za, zb = unit(x) + 16, unit(start), unit(end + 2)
            mesh.quad("ki03ax", [(xc, 19.0, za), (xc, 19.0, zb), (xc, 72.0, zb), (xc, 72.0, za)],
                      [(0, 1), (count, 1), (count, 0), (0, 0)], (1.0, 0.0, 0.0))


def draw_ground(mesh, kinds):
    # Beyond the chunk's west side: grass under the forest
    mesh.quad("grass01ax", [(-384, GROUND_Y, -256), (-384, GROUND_Y, 256), (-256, GROUND_Y, 256),
                            (-256, GROUND_Y, -256)], [(-6, -4), (-6, 4), (-4, 4), (-4, -4)])
    # In the chunk, row by row: dirt where the route has it, grass elsewhere
    for z in range(32):
        for material, kind_set, scale in (("michi01a", {"path"}, 32), ("grass01ax", None, 64)):
            xs = [x for x in range(32) if (kinds[x, z] in kind_set if kind_set else kinds[x, z] != "path")]
            for start, end in runs(xs):
                xa, xb, za, zb = unit(start), unit(end + 1), unit(z), unit(z + 1)
                mesh.quad(material, [(xa, GROUND_Y, za), (xa, GROUND_Y, zb), (xb, GROUND_Y, zb),
                                     (xb, GROUND_Y, za)],
                          [(xa / scale, za / scale), (xa / scale, zb / scale), (xb / scale, zb / scale),
                           (xb / scale, za / scale)])


def draw_tall_grass(mesh, kinds):
    # Three planes over each run, as Route 19 draws them: kusa_ec3 at +2, kusa_ec2 at +6, kusa_ec1 at +8
    for z in range(32):
        for start, end in runs(x for x in range(32) if kinds[x, z] == "tall"):
            xa, xb, za, zb = unit(start), unit(end + 1), unit(z), unit(z + 1)
            for material, y in (("kusa_ec3", 18.0), ("kusa_ec2", 22.0), ("kusa_ec1", 24.0)):
                mesh.quad(material, [(xa, y, za), (xa, y, zb), (xb, y, zb), (xb, y, za)],
                          [(xa / 16, za / 16), (xa / 16, zb / 16), (xb / 16, zb / 16), (xb / 16, za / 16)])


def draw_ledges(mesh, kinds):
    # A low step on the south edge of each run of ledge tiles: its top and its face
    for z in range(32):
        for start, end in runs(x for x in range(32) if kinds[x, z] in ("ledge", "wall")):
            xa, xb, za, zb = unit(start), unit(end + 1), unit(z) + 8, unit(z + 1)
            count = end - start + 1
            mesh.quad("grass01ax", [(xa, 22.0, za), (xa, 22.0, zb), (xb, 22.0, zb), (xb, 22.0, za)],
                      [(xa / 64, za / 64), (xa / 64, zb / 64), (xb / 64, zb / 64), (xb / 64, za / 64)])
            mesh.quad("gake01a", [(xa, 22.0, zb), (xa, GROUND_Y, zb), (xb, GROUND_Y, zb), (xb, 22.0, zb)],
                      [(0, 0.6), (0, 1), (count, 1), (count, 0.6)], (0.0, 0.0, 1.0))


def materials():
    doc = original_glb(CHUNK)
    result = {}
    for material in doc["materials"]:
        image = doc["images"][doc["textures"][material["pbrMetallicRoughness"]["baseColorTexture"]["index"]][
            "source"]]["uri"].rsplit("/", 1)[1]
        result[material["name"]] = (material, image)
    return result


def write_terrain(kinds):
    with (MODEL_DIR / "terrain_0.csv").open("w", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["x", "z", "shape", "slope", "offset", "tile_type", "diagonal"])
        for z in range(32):
            for x in range(32):
                writer.writerow([x, z, 0, 0, HEIGHT_GROUND, TILE_TYPES[kinds[x, z]], 0])


def move_events(kinds):
    """Moves Route 19's events of this chunk, from the original commit's JSON."""
    events = json.loads(subprocess.run(["git", "show", f"{ORIGINAL_COMMIT}:res/field/events/route_19.json"],
                                       cwd=ROOT, check=True, capture_output=True, text=True).stdout)

    def world(route_tile):
        return CHUNK_X + ROUTE_X + route_tile[0], CHUNK_Z + ROUTE_Z + route_tile[1]

    # Forest tiles of the chunk's north-west corner, which no one can reach
    hidden = iter([(CHUNK_X + x, CHUNK_Z + z) for z in range(0, 10) for x in range(0, 5)])

    def mine(x):
        return x < CHUNK_X + 32

    for warp in events["warps"]:
        if mine(warp["grid"]["x"] // 16):
            x, z = next(hidden)
            warp["grid"].update({"x": x * 16 + 8, "z": z * 16 + 8, "y": 16, "width": 1, "height": 1})
    for event in events["bg_events"]:
        if not mine(event["grid"]["x"]):
            continue
        if event["script"] == "Route19_Sign_Route19":
            x, z = world((5, 9))  # Emerald's route sign
        else:
            x, z = next(hidden)
        event["grid"].update({"x": x, "y": z, "z": 16})
    for npc in events["npcs"]:
        if npc["id"] == 0:
            x, z = world((16, 8))  # Emerald's youngster, Route 19's ledge one
        elif npc["id"] == 4:
            # Route 19's lass becomes Birch's bag at Emerald's place, where the player picks a starter. It hides
            # with the flag of the Water Stone's item ball, which stays in the forest
            x, z = world((7, 14))
            npc.update({"model": "OBJ_CODE_ITEM_BALL", "movement": "MOVE_CODE_NONE", "direction": "DIR_DOWN",
                        "script": "Route19_Npc_BirchsBag", "flag": "EVENT_FLAG_ITEM_BALL_ROUTE_19_WATER_STONE"})
        elif npc["id"] == 1:
            # Alder becomes Professor Birch, chased by a Zigzagoon at Emerald's place (Route19_Trigger_BirchRescue)
            # Emerald's (9, 13) is on Route 101's ledge here; the chase runs on the ring (8-10, 14-16) of the grass
            # below it instead
            x, z = world((8, 14))
            npc.update({"model": "OBJ_CODE_CEDRIC_JUNIPER", "movement": "MOVE_CODE_NONE", "direction": "DIR_DOWN",
                        "script": "Route19_Npc_BirchRescue"})
        elif npc["id"] == 5:
            # Bianca becomes the Zigzagoon, a step behind Birch on the ring they run around. Black 2 has no Zigzagoon
            # walking sprite: Lillipup (OBJ_CODE_306) stands in until Hoenn sprites are drawn
            x, z = world((8, 15))
            npc.update({"model": "OBJ_CODE_306", "movement": "MOVE_CODE_NONE", "direction": "DIR_UP",
                        "script": "Route19_Npc_BirchRescue"})
        elif mine(npc["grid"]["x"]):
            x, z = next(hidden)
        else:
            continue
        npc["grid"].update({"x": x, "z": z, "y": 16 << 12})
    for trigger in events["triggers"]:
        if mine(trigger["grid"]["x"]):
            x, z = next(hidden)
            trigger["grid"].update({"x": x, "z": z, "y": 16, "width": 1, "height": 1})
    # Until the player has a Pokémon, the clearing of the south entrance (where Birch's bag stands) is closed on its
    # west and north sides, toward the tall grass (Route19_Trigger_NeedPokemon* in route_19.s)
    # Emerald's rescue: entering the route from Littleroot starts Birch's call for help, and until the player has
    # a Pokémon the way back south turns them around (Route19_Trigger_BirchRescue and _DontLeaveSouth). Their state is
    # EVENT_WORK_ROUTE_19_BIANCA_ALDER_STATE (Route 19's story, whose own triggers are in the hidden forest): 0 before
    # the rescue, 10 while Birch waits for help, 11 once he is saved
    for script, (x, z), value in (("Route19_Trigger_BirchRescue", (10, 19), 0),
                                  ("Route19_Trigger_DontLeaveSouth", (10, 18), 10)):
        x, z = world((x, z))
        events["triggers"].append({"script": script, "var": "EVENT_WORK_ROUTE_19_BIANCA_ALDER_STATE", "value": value,
                                   "type": 0, "grid": {"x": x, "z": z, "width": 2, "height": 1, "y": 16}, "unk14": 0})
    for script, (x, z), (width, height) in (("Route19_Trigger_NeedPokemonWest", (5, 14), (1, 4)),
                                            ("Route19_Trigger_NeedPokemonNorth", (4, 13), (4, 1))):
        x, z = world((x, z))
        events["triggers"].append({"script": script, "var": "EVENT_WORK_LOCAL_10", "value": 0, "type": 0,
                                   "grid": {"x": x, "z": z, "width": width, "height": height, "y": 16}, "unk14": 0})
    for x, z in [(e["grid"]["x"], e["grid"]["z"]) for e in events["npcs"]]:
        if mine(x):
            assert kinds[x - CHUNK_X, z - CHUNK_Z] in ("tree", "grass", "path"), (x, z)
    EVENTS.write_text(json.dumps(events, indent=4, ensure_ascii=False) + "\n")


def main():
    kinds = build_grid(emerald_route(Path(sys.argv[1])))
    mesh = Mesh()
    draw_ground(mesh, kinds)
    draw_tall_grass(mesh, kinds)
    draw_ledges(mesh, kinds)
    draw_forest(mesh, forest_cells(kinds))
    props = [(SIGN, [float(unit(x) + 8), GROUND_Y, float(unit(z) + 8)])
             for (x, z), kind in kinds.items() if kind == "sign"]
    doc = original_glb(CHUNK)
    name = next(node["name"] for node in doc["nodes"] if "mesh" in node)
    write_glb(MODEL_DIR / "model.glb", name, mesh, props, materials(), TEXTURES)
    write_terrain(kinds)
    (MODEL_DIR / "data.json").write_text(json.dumps({
        "$schema": "../map_model.schema.json", "texture_set": "MAP_TEXTURE_SET_ASPERTIA_CITY",
        "written": True}, indent=4) + "\n")
    move_events(kinds)
    zone_path = ROOT / "res/field/zones/route_19.json"
    zone = json.loads(zone_path.read_text())
    zone["area"] = "AREA_ASPERTIA_CITY"
    zone_path.write_text(json.dumps(zone, indent=4, ensure_ascii=False) + "\n")
    counts = {}
    for (x, z), kind in kinds.items():
        if 0 <= x < 32 and 0 <= z < 32:
            counts[kind] = counts.get(kind, 0) + 1
    print(json.dumps(counts))


if __name__ == "__main__":
    main()
