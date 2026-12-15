#!/usr/bin/env python3
"""Endless Emerald: builds an Emerald interior in 3D from its pokeemerald map, drawn with Emerald's own graphics.

    python3 tools/endless/interior.py POKEEMERALD_DIR NAME...

NAME is one of INTERIORS. The room is drawn as the GBA draws it (gba_map.py), into one texture of a new map texture set
(res/field/maps/textures/<set>/, packed by map_texture_data.py's generated_set), and set up as a paper diorama seen
by the field camera: the tiles that the player can walk on lie on the floor, and each column's run of blocked tiles
(walls, shelves, desks, machines) stands as one panel at the run's south edge, leaned back to face the camera
(CAMERA_SETUP_DEFAULT's pitch, 53 degrees), so that it shows as the GBA shows it while actors walk in front of it and
behind it. The collision is Emerald's (collision bits of map.bin). The room takes the zone's map model (a Black 2
room of 32x32 tiles), at the model's tiles (0, 0); its area is a new one (res/field/areas/<set>.json) with the new
texture set. Then the zone's events move to Emerald's places (move_events).
"""
import csv
import json
import math
import struct
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gba_map import render  # noqa: E402
from littleroot import Mesh, ROOT, write_glb  # noqa: E402

PITCH = 9688 / 65536 * 2 * math.pi  # CAMERA_SETUP_DEFAULT
UNIT = 16
WALK, WALL = 0x800000, 0x810001
HEIGHT_FLOOR = 3  # the terrain's height offset of y = 0, as Black 2's rooms have it

HIDDEN = (0, 0)  # a wall tile, where the events a room doesn't use go

# Each room: its Emerald layout, the Black 2 zone (and its one map model) that it replaces, the new texture set and
# area, the zone's actors (id -> tile, or HIDDEN), its warps in order (tile, width, zone, warp, transition), its signs
# (script -> tile, the others HIDDEN) and where scripts that warp into it put the player
INTERIORS = {
    # The moving truck where the game starts (Emerald's InsideOfTruck), in Aspertia's unused upstairs room
    "truck": {
        "layout": "InsideOfTruck_Layout",
        "model": "aspertia_city_4_m_swanrh01_00_00",
        "set": "hoenn_truck",
        "zone": "aspertia_city_4",
        "npcs": {},
        "warps": [],
        "signs": {"AspertiaCity4_Bg_RegionMap": (0, 2)},
        "arrivals": [],
        "like_zone": "aspertia_city_2",
    },
    "lab": {
        "layout": "LittlerootTown_ProfessorBirchsLab_Layout",
        "model": "nuvema_town_lab_m_labo01_00_00",
        "set": "hoenn_lab",
        "zone": "nuvema_town_lab",
        # Birch, his aide (Cedric Juniper's actor), Juniper's Pokémon (hidden by their flags)
        "npcs": {1: (6, 4), 0: (9, 8), 2: (12, 0), 3: (11, 0)},
        "warps": [((6, 12), 2, "ZONE_ASPERTIA_CITY", 3, "WARP_TRANSITION_MAT")],
        "signs": {"NuvemaTownLab_Bg_Books": (1, 1), "NuvemaTownLab_Bg_ResearchMaterials": (0, 7)},
        # In front of Birch, after Route 101's rescue
        "arrivals": [("res/field/scripts/route_19.s", "MapChangeWarp ZONE_NUVEMA_TOWN_LAB", (6, 5, 0))],
    },
    "player_house_1f": {
        "layout": "LittlerootTown_BrendansHouse_1F_Layout",
        "model": "aspertia_city_2_m_swanhh01_00_00",
        "set": "hoenn_home_1f",
        "zone": "aspertia_city_2",
        # Mom, by the door where she welcomes the player; the movers' two Vigoroth at Emerald's places (the first two
        # trophies' actors); Bianca's visit and the third trophy hidden
        "npcs": {0: (8, 6), 2: (1, 3), 3: (4, 5)},
        "warps": [((8, 8), 2, "ZONE_ASPERTIA_CITY", 1, "WARP_TRANSITION_MAT"),
                  ((8, 2), 1, "ZONE_NUVEMA_TOWN_3", 0, "WARP_TRANSITION_WALK_IN_2")],
        "signs": {},
        "arrivals": [("res/field/scripts/aspertia_city.s", "MapChangeWarp ZONE_ASPERTIA_CITY_2", (8, 8, 0))],
        "replace": [("res/field/scripts/aspertia_city_2.s", "ActorSetGPosition 0, 5, 0, 10, 0",
                     "ActorSetGPosition 0, 8, 0, 7, 0"),
                    # Mom's place once the player has a Pokémon: by the table, next to the chair where Emerald puts
                    # her (standing on a chair would look wrong in 3D)
                    ("res/field/scripts/aspertia_city_2.s", "ActorSetGPosition 0, 4, 0, 5, 3",
                     "ActorSetGPosition 0, 1, 0, 6, 3")],
    },
    "player_house_2f": {
        "layout": "LittlerootTown_BrendansHouse_2F_Layout",
        "model": "nuvema_town_3_m_hh02_00_00",
        "set": "hoenn_home_2f",
        "zone": "nuvema_town_3",
        "npcs": {},
        "warps": [((7, 1), 1, "ZONE_ASPERTIA_CITY_2", 1, "WARP_TRANSITION_WALK_IN_2")],
        "signs": {"NuvemaTown3_Bg_PC": (0, 1), "NuvemaTown3_Bg_GameConsole": (3, 1), "NuvemaTown3_Bg_Bed": (1, 4)},
        "arrivals": [],
        # Hilbert's bedroom of Nuvema Town takes the 1F's music and place
        "like_zone": "aspertia_city_2",
    },
    # May's house (Emerald's mirror image of the player's), in the zones of Hugh's house of Aspertia City
    "may_house_1f": {
        "layout": "LittlerootTown_MaysHouse_1F_Layout",
        "model": "aspertia_city_3_m_buill08_00_00",
        "set": "hoenn_may_1f",
        "zone": "aspertia_city_5",
        # May's mother by the table, beside the chair where Emerald has her (standing on a chair would look wrong
        # in 3D); the other actor hidden
        "npcs": {1: (9, 7)},
        "warps": [((1, 8), 2, "ZONE_ASPERTIA_CITY", 2, "WARP_TRANSITION_MAT"),
                  ((2, 2), 1, "ZONE_ASPERTIA_CITY_6", 0, "WARP_TRANSITION_WALK_IN_2")],
        "signs": {},
        "arrivals": [],
        "like_zone": "aspertia_city_2",
    },
    "may_house_2f": {
        "layout": "LittlerootTown_MaysHouse_2F_Layout",
        "model": "aspertia_city_6_m_buill07_00_00",
        "set": "hoenn_may_2f",
        "zone": "aspertia_city_6",
        "npcs": {},
        "warps": [((1, 1), 1, "ZONE_ASPERTIA_CITY_5", 1, "WARP_TRANSITION_WALK_IN_2")],
        "signs": {},
        "arrivals": [],
        "like_zone": "aspertia_city_2",
    },
}


def texture(image, path):
    """Saves the room's picture padded to a power of two, and returns its size."""
    side = 8
    while side < max(image.size):
        side *= 2
    padded = Image.new("RGBA", (side, side), (0, 0, 0, 255))
    padded.paste(image, (0, 0))
    path.parent.mkdir(parents=True, exist_ok=True)
    padded.save(path)
    return side


def build(cells, width, height, side, material):
    mesh = Mesh()
    half = 256  # the model's origin is its center; tile (0, 0)'s corner is (-256, -256)

    def uv(px, py):
        return (px / side, py / side)

    def add(corners, uvs, normal):
        a, b, c, _ = corners
        ab = [b[i] - a[i] for i in range(3)]
        ac = [c[i] - a[i] for i in range(3)]
        cross = (ab[1] * ac[2] - ab[2] * ac[1], ab[2] * ac[0] - ab[0] * ac[2], ab[0] * ac[1] - ab[1] * ac[0])
        if sum(cross[i] * normal[i] for i in range(3)) < 0:
            corners, uvs = corners[::-1], uvs[::-1]
        mesh.quad(material, corners, uvs, normal)

    blocked = {key for key, cell in cells.items() if cell["collision"]}
    stairs = {key for key, cell in cells.items() if cell.get("stairs")}
    # Under the standing panels, the room's most common floor tile, so that no gap between panels shows the void
    counts = {}
    for key, cell in cells.items():
        if key not in blocked:
            counts.setdefault(cell["metatile"], []).append(key)
    fx, fz = max(counts.values(), key=len)[0]
    for (x, z), cell in cells.items():
        sx, sz = (fx, fz) if (x, z) in blocked else (x, z)
        x0, x1, z0, z1 = x * UNIT - half, (x + 1) * UNIT - half, z * UNIT - half, (z + 1) * UNIT - half
        add([(x0, 0, z0), (x0, 0, z1), (x1, 0, z1), (x1, 0, z0)],
            [uv(sx * 16, sz * 16), uv(sx * 16, sz * 16 + 16), uv(sx * 16 + 16, sz * 16 + 16), uv(sx * 16 + 16, sz * 16)],
            (0.0, 1.0, 0.0))
    up, back = math.cos(PITCH), math.sin(PITCH)
    normal = (0.0, back, up)
    for x in range(width):
        z = 0
        while z < height:
            if (x, z) not in blocked:
                z += 1
                continue
            start = z
            while z < height and (x, z) in blocked:
                z += 1
            length = (z - start) * UNIT
            x0, x1 = x * UNIT - half, (x + 1) * UNIT - half
            front = z * UNIT - half
            top_y, top_z = length * up, front - length * back
            add([(x0, top_y, top_z), (x0, 0, front), (x1, 0, front), (x1, top_y, top_z)],
                [uv(x * 16, start * 16), uv(x * 16, z * 16), uv(x * 16 + 16, z * 16), uv(x * 16 + 16, start * 16)],
                normal)
    return mesh, blocked | stairs


def write_camera_boundary(constant, width, height):
    """Keeps the camera on the room: centered on an axis where the room is smaller than the screen (about 16 tiles
    across and 11 down), else following the player no farther than the room's edges, as the GBA's rooms show."""
    def span(size, half):
        if size * UNIT <= 2 * half:
            return size * UNIT // 2, size * UNIT // 2
        return half, size * UNIT - half
    min_x, max_x = span(width, 8 * UNIT)
    min_z, max_z = span(height, 11 * UNIT // 2)
    path = ROOT / "res/field/cameras/boundaries" / (constant.removeprefix("CAMERA_BOUNDARY_").lower() + ".json")
    path.write_text(json.dumps({"$schema": "../boundary.schema.json", "boundaries": [
        {"shape": "inside_rect", "apply_to": "target", "min_x": min_x, "max_x": max_x, "min_z": min_z,
         "max_z": max_z}]}, indent=4) + "\n")


def read_glb_json(path):
    data = path.read_bytes()
    length = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:20 + length])


def write_terrain(path, cells, blocked):
    with path.open("w", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["x", "z", "shape", "slope", "offset", "tile_type", "diagonal"])
        for z in range(32):
            for x in range(32):
                walkable = (x, z) in cells and (x, z) not in blocked
                writer.writerow([x, z, 0, 0, HEIGHT_FLOOR, WALK if walkable else WALL, 0])


def add_constant(path, constant):
    lines = path.read_text().splitlines()
    if constant not in lines:
        path.write_text("\n".join(lines + [constant]) + "\n")


def move_events(room):
    path = ROOT / "res/field/events" / f"{room['zone']}.json"
    events = json.loads(path.read_text())
    for npc in events["npcs"]:
        npc["grid"]["x"], npc["grid"]["z"] = room["npcs"].get(npc["id"], HIDDEN)
    template = events["warps"][0]
    warps = []
    for (x, z), width, zone, index, transition in room["warps"]:
        warp = json.loads(json.dumps(template))
        warp.update({"zone": zone, "warp": index, "transition": transition})
        if transition != "WARP_TRANSITION_MAT":
            # Walked into facing up (stairs in the back wall): the warp's direction is the way out, down
            warp["unk4"] = 2
        warp["grid"].update({"x": x * 16 + 8, "z": z * 16 + 8, "y": 0, "width": width, "height": 1})
        warps.append(warp)
    events["warps"] = warps
    for event in events["bg_events"]:
        event["grid"]["x"], event["grid"]["y"] = room["signs"].get(event["script"], HIDDEN)
    for trigger in events["triggers"]:
        trigger["grid"].update({"x": HIDDEN[0], "z": HIDDEN[1]})
    path.write_text(json.dumps(events, indent=4, ensure_ascii=False) + "\n")
    for script, command, (ax, az, direction) in room["arrivals"]:
        source = (ROOT / script).read_text().splitlines()
        for number, line in enumerate(source):
            if line.strip().startswith(command):
                source[number] = line[:line.index(command)] + f"{command}, {ax}, {az}, {direction}"
        (ROOT / script).write_text("\n".join(source) + "\n")
    for script, old, new in room.get("replace", []):
        text = (ROOT / script).read_text()
        (ROOT / script).write_text(text.replace(old, new))


def main():
    pokeemerald = Path(sys.argv[1])
    for name in sys.argv[2:]:
        build_room(pokeemerald, name, INTERIORS[name])


def build_room(pokeemerald, name, room):
    image, cells, width, height = render(pokeemerald, room["layout"])
    # Stairs are walked into, as Black 2's: their warp tile is a wall (walkable in Emerald)
    for (x, z), _, _, _, transition in room["warps"]:
        if transition != "WARP_TRANSITION_MAT":
            cells[x, z]["stairs"] = True
    set_dir = ROOT / "res/field/maps/textures" / room["set"]
    side = texture(image, set_dir / f"{room['set']}.png")
    set_constant = "MAP_TEXTURE_SET_" + room["set"].upper()
    add_constant(ROOT / "generated/map_texture_sets.txt", set_constant)
    model_dir = ROOT / "res/field/maps/models" / room["model"]
    # One new material: the model writer's default record, whose white emission shows the texture's colors as they
    # are (the GBA's), as the lab's m_lab01_01 does; most of the game's room materials have none and go dark
    doc = read_glb_json(model_dir / "model.glb")
    material_name = "hoenn_room"
    node_name = next(node["name"] for node in doc["nodes"] if "mesh" in node)
    mesh, blocked = build(cells, width, height, side, material_name)
    material = {"name": material_name, "pbrMetallicRoughness": {"baseColorTexture": {"index": 0},
                                                                    "metallicFactor": 0},
                "doubleSided": True, "extensions": {"KHR_materials_unlit": {}}}
    write_glb(model_dir / "model.glb", node_name, mesh, [], {material_name: (material, f"{room['set']}.png")},
              f"../../textures/{room['set']}/")
    write_terrain(model_dir / "terrain_0.csv", cells, blocked)
    data = json.loads((model_dir / "data.json").read_text())
    data.pop("transformed", None)
    data.update({"texture_set": set_constant, "written": True})
    (model_dir / "data.json").write_text(json.dumps(data, indent=4) + "\n")
    # The area: the old one's, with the new texture set
    zone_path = ROOT / "res/field/zones" / f"{room['zone']}.json"
    zone = json.loads(zone_path.read_text())
    area_constant = "AREA_" + room["set"].upper()
    if zone["area"] != area_constant:
        old = ROOT / "res/field/areas" / (zone["area"].removeprefix("AREA_").lower() + ".json")
        area = json.loads(old.read_text())
        area["texture_set"] = set_constant
        area["srt_animation"] = 0
        area["pattern_animation"] = None
        (ROOT / "res/field/areas" / f"{room['set']}.json").write_text(json.dumps(area, indent=4) + "\n")
        add_constant(ROOT / "generated/areas.txt", area_constant)
        zone["area"] = area_constant
    if "like_zone" in room:
        like = json.loads((ROOT / "res/field/zones" / f"{room['like_zone']}.json").read_text())
        for key in ("bgm", "parent", "place", "place_display", "weather", "battle_bg"):
            zone[key] = like[key]
    zone_path.write_text(json.dumps(zone, indent=4, ensure_ascii=False) + "\n")
    write_camera_boundary(zone["cam_bound"], width, height)
    move_events(room)
    print(f"{name}: {width}x{height} tiles, {len(blocked)} blocked, texture {side}x{side}")


if __name__ == "__main__":
    main()
