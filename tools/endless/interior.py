#!/usr/bin/env python3
"""Endless Emerald: builds an Emerald interior in 3D from its pokeemerald map, drawn with Emerald's own graphics.

    python3 tools/endless/interior.py POKEEMERALD_DIR NAME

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

INTERIORS = {
    "lab": {
        "layout": "LittlerootTown_ProfessorBirchsLab_Layout",
        "model": "nuvema_town_lab_m_labo01_00_00",
        "material": "m_lab01_01",
        "set": "hoenn_lab",
        "zone": "nuvema_town_lab",
        # Juniper's lab's events at Emerald's places: actor id -> tile (Birch, his aide; Juniper's Pokémon, hidden,
        # into the wall), the exit mat, and the signs (Juniper's scripts until Emerald's texts are written)
        "npcs": {1: (6, 4), 0: (9, 8), 2: (12, 0), 3: (11, 0)},
        "exit": (6, 12, 2),
        "signs": {"NuvemaTownLab_Bg_Books": (1, 1), "NuvemaTownLab_Bg_ResearchMaterials": (0, 7),
                  "NuvemaTownLab_Bg_Photo": (10, 0), "NuvemaTownLab_Bg_AdventureRule1": (9, 0),
                  "NuvemaTownLab_Bg_AdventureRule2": (8, 0)},
        # Where Route 101's rescue scene leaves the player, in front of Birch (route_19.s)
        "arrival": ("res/field/scripts/route_19.s", "MapChangeWarp ZONE_NUVEMA_TOWN_LAB", (6, 5, 0)),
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
    return mesh, blocked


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
        if npc["id"] in room["npcs"]:
            npc["grid"]["x"], npc["grid"]["z"] = room["npcs"][npc["id"]]
    x, z, width = room["exit"]
    for warp in events["warps"]:
        warp["grid"].update({"x": x * 16 + 8, "z": z * 16 + 8, "width": width, "height": 1})
    for event in events["bg_events"]:
        if event["script"] in room["signs"]:
            event["grid"]["x"], event["grid"]["y"] = room["signs"][event["script"]]
    path.write_text(json.dumps(events, indent=4, ensure_ascii=False) + "\n")
    script, command, (ax, az, direction) = room["arrival"]
    source = (ROOT / script).read_text().splitlines()
    for number, line in enumerate(source):
        if line.strip().startswith(command):
            source[number] = line[:line.index(command)] + f"{command}, {ax}, {az}, {direction}"
    (ROOT / script).write_text("\n".join(source) + "\n")


def main():
    pokeemerald, name = Path(sys.argv[1]), sys.argv[2]
    room = INTERIORS[name]
    image, cells, width, height = render(pokeemerald, room["layout"])
    set_dir = ROOT / "res/field/maps/textures" / room["set"]
    side = texture(image, set_dir / f"{room['set']}.png")
    set_constant = "MAP_TEXTURE_SET_" + room["set"].upper()
    add_constant(ROOT / "generated/map_texture_sets.txt", set_constant)
    model_dir = ROOT / "res/field/maps/models" / room["model"]
    mesh, blocked = build(cells, width, height, side, room["material"])
    material = {"name": room["material"], "pbrMetallicRoughness": {"baseColorTexture": {"index": 0},
                                                                    "metallicFactor": 0},
                "doubleSided": True, "extensions": {"KHR_materials_unlit": {}}}
    model_name = model_dir.name.removeprefix("nuvema_town_lab_")
    write_glb(model_dir / "model.glb", model_name, mesh, [], {room["material"]: (material, f"{room['set']}.png")},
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
        zone_path.write_text(json.dumps(zone, indent=4, ensure_ascii=False) + "\n")
    move_events(room)
    print(f"{name}: {width}x{height} tiles, {len(blocked)} blocked, texture {side}x{side}")


if __name__ == "__main__":
    main()
