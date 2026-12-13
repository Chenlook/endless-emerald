#!/usr/bin/env python3
"""Endless Emerald: the catalog of recreated assets, each with its GBA reference, to find and reuse them.

    python3 tools/endless/asset_catalog.py POKEEMERALD_DIR              writes docs/endless/assets/
    python3 tools/endless/asset_catalog.py POKEEMERALD_DIR find LAYOUT  lists the catalog's assets in a layout

Every asset recreated for the remake (room3d.py's furniture, paint.py's textures) has an entry here: its name, its
category, what it is in Emerald (looked at closely: a stack of boxes is not a shelf, a document rack is not a chair),
the Room method that builds it, and where Emerald draws it (a layout and a rectangle of metatiles). From these the
script writes, in docs/endless/assets/: the GBA picture of each asset (gba/<category>/<name>.png, 3x), catalog.json
(each asset's metatile signature: its tilesets and metatile numbers) and catalog.md (the table, with the pictures).

Emerald reuses its metatiles from map to map, so the signature finds the same object elsewhere: `find` scans a layout
for every signature, and a match is an object that the catalog already has (the same tiles: the same object).
"""
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gba_map import layout, render  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/endless/assets"
LAB = "LittlerootTown_ProfessorBirchsLab_Layout"
HOME_1F = "LittlerootTown_BrendansHouse_1F_Layout"
HOME_2F = "LittlerootTown_BrendansHouse_2F_Layout"

# name: (category, what it is in Emerald, how the remake builds it, (layout, x, y, width, height) in metatiles)
ASSETS = {
    # Lab (gTileset_Lab)
    "lab_bookshelf_tall": ("furniture/shelves", "Tall white bookshelf full of books, against the back wall",
                           "Room.shelf(h=42), paint.shelf", (LAB, 0, 0, 2, 2)),
    "lab_bookcase_glass_low": ("furniture/shelves", "Low white bookcase: two glass-fronted shelves of books, gray "
                               "drawers at the foot, a yellow box on its white top",
                               "Room.b.box + paint.glass_shelf, Room.taped", (LAB, 0, 5, 2, 3)),
    "potted_plant": ("decor/plants", "Potted plant: broad green leaves in a red-brown pot",
                     "Room.plant, paint.leaves + paint.pot", (LAB, 2, 1, 1, 2)),
    "lab_table_computer": ("furniture/tables", "Yellow hatched table on brown legs, a beige tower and CRT "
                           "monitor and keyboard on it", "Room.table + Room.tower + Room.monitor",
                           (LAB, 3, 1, 2, 2)),
    "lab_table_research": ("furniture/tables", "Yellow hatched table on brown legs with papers and a red or blue "
                           "book", "Room.table + Room.flat(paper, book_*)", (LAB, 6, 1, 2, 2)),
    "wall_chart": ("decor/wall", "Research charts pinned on the wall", "Room.on_wall(poster)", (LAB, 7, 0, 2, 1)),
    "document_rack": ("furniture/office", "Document rack: white wire frame on a red base holding a blue binder "
                      "(not a chair)", "Room.rack, paint.binder_rack", (LAB, 11, 2, 1, 1)),
    "office_chair_green": ("furniture/seats", "Green office chair seen from above, its back on one side",
                           "Room.chair(fabric_green)", (LAB, 4, 3, 1, 1)),
    "box_stack_2": ("decor/boxes", "Two yellow cardboard boxes stacked, the top one taped (not a cabinet)",
                    "Room.box_stack([11, 11])", (LAB, 0, 2, 1, 2)),
    "box_stack_3": ("decor/boxes", "Three yellow cardboard boxes stacked: two flat ones under a taped one (not a "
                    "drawer cabinet)", "Room.box_stack([8, 8, 11])", (LAB, 10, 3, 1, 2)),
    "birch_machine": ("machines", "Birch's machine: octagonal gray metal base with vents, red glass dome",
                      "Room.machine, paint.metal + paint.gloss", (LAB, 10, 6, 2, 2)),
    "lab_server": ("machines", "Two white computer towers side by side", "Room.tower x2", (LAB, 12, 6, 1, 2)),
    "lab_table_long": ("furniture/tables", "Long yellow hatched table: a white CRT monitor at one end, a cup of "
                       "coffee on a saucer", "Room.table + Room.monitor + Room.cup", (LAB, 1, 9, 1, 3)),
    "exit_mat_red": ("decor/floor", "Red exit mat", "Room.mat, paint.mat", (LAB, 6, 12, 2, 1)),
    "lab_floor": ("surfaces/floors", "Light beige floor tiles in a grid", "paint.floor_tiles", (LAB, 5, 5, 1, 1)),
    "lab_wall": ("surfaces/walls", "Lab back wall: cream, a gray-green band", "paint.wall", (LAB, 5, 0, 1, 2)),
    # Player's house, ground floor (gTileset_BrendansMaysHouse)
    "fridge": ("furniture/kitchen", "White two-door fridge", "Room.b.box + paint.fridge", (HOME_1F, 0, 1, 1, 2)),
    "kitchen_sink_counter": ("furniture/kitchen", "Kitchen counter: sink and tap, a plate, wooden cupboards below",
                             "Room.b.box + paint.counter_top + paint.cupboard", (HOME_1F, 1, 1, 2, 2)),
    "dish_cabinet": ("furniture/kitchen", "Wooden dish cabinet, yellow top, two glass doors with plates, drawers",
                     "Room.b.box + paint.cupboard(glass)", (HOME_1F, 3, 1, 2, 2)),
    "window": ("decor/wall", "Window with blue sky panes", "Room.on_wall(window)", (HOME_1F, 2, 0, 1, 1)),
    "stairs_up": ("structure", "Staircase going up in a wall recess, yellow wooden frame",
                  "Room.stairs(up=True)", (HOME_1F, 8, 1, 1, 2)),
    "sideboard_white": ("furniture/living", "Low white sideboard, gray doors", "Room.b.box + paint.cupboard",
                        (HOME_1F, 2, 4, 2, 1)),
    "tv": ("furniture/living", "Gray TV on a light blue stand", "Room.b.box + paint.tv_front",
           (HOME_1F, 4, 3, 1, 2)),
    "dining_table": ("furniture/tables", "Table with a pink checkered tablecloth", "Room.b.box(cloth)",
                     (HOME_1F, 3, 6, 2, 2)),
    "dining_chair_green": ("furniture/seats", "Green padded wooden chair, seen from the side",
                           "Room.chair_wood", (HOME_1F, 2, 6, 1, 1)),
    "rug_blue": ("decor/floor", "Blue rug with a light border and corner studs", "Room.rug, paint.rug",
                 (HOME_1F, 1, 5, 6, 4)),
    "door_mat_orange": ("decor/floor", "Orange door mat", "Room.mat(orange)", (HOME_1F, 8, 8, 2, 1)),
    "house_floor_wood": ("surfaces/floors", "Yellow wooden planks with nails", "paint.wood_floor",
                         (HOME_1F, 8, 5, 1, 1)),
    "house_wall": ("surfaces/walls", "Cream house wall", "paint.wall", (HOME_1F, 5, 0, 1, 2)),
    # Player's bedroom
    "home_pc_desk": ("furniture/tables", "Yellow hatched desk: white PC and printer", "Room.table + Room.monitor",
                     (HOME_2F, 0, 0, 2, 2)),
    "stool_orange": ("furniture/seats", "Orange desk seat", "Room.chair(fabric_orange)", (HOME_2F, 0, 2, 1, 1)),
    "picture_hoenn_map": ("decor/wall", "Framed picture (a map) on the wall", "Room.on_wall(picture)",
                          (HOME_2F, 2, 0, 1, 2)),
    "game_console": ("decor/objects", "Purple game console and its controller (Emerald's GameCube); the remake "
                     "has a Nintendo Switch 2 in its dock, at Shain's request", "Room.b.box(switch2)",
                     (HOME_2F, 3, 1, 1, 1)),
    "wall_clock": ("decor/wall", "Round blue wall clock", "Room.on_wall(clock)", (HOME_2F, 5, 0, 1, 2)),
    "stairs_down": ("structure", "Staircase going down in a wall recess", "Room.stairs(up=False)",
                    (HOME_2F, 7, 0, 1, 2)),
    "bed": ("furniture/bedroom", "Bed: white sheets, a pillow, an orange stripe across the duvet, a metal "
            "headboard of tubes", "Room.bed",
            (HOME_2F, 0, 3, 3, 3)),
}


def metatiles(pokeemerald, name):
    entry = layout(pokeemerald, name)
    data = (pokeemerald / entry["blockdata_filepath"]).read_bytes()
    values = struct.unpack(f"<{entry['width'] * entry['height']}H", data)
    grid = [[values[y * entry["width"] + x] & 0x3ff for x in range(entry["width"])] for y in range(entry["height"])]
    return entry, grid


def signature(pokeemerald, ref):
    name, x, y, w, h = ref
    entry, grid = metatiles(pokeemerald, name)
    return {"primary": entry["primary_tileset"], "secondary": entry["secondary_tileset"],
            "metatiles": [row[x:x + w] for row in grid[y:y + h]]}


def write(pokeemerald):
    pictures = {}
    catalog = {}
    rows = ["# Endless Emerald: recreated assets and their GBA references", "",
            "Written by `tools/endless/asset_catalog.py` (edit its ASSETS, not this file). Each asset: what it is in "
            "Emerald, how the remake builds it, and Emerald's picture of it with its metatiles (tileset, numbers), "
            "which `asset_catalog.py ... find LAYOUT` looks for in other maps.", "",
            "| Asset | Category | Emerald | Remake | GBA | Metatiles |", "| --- | --- | --- | --- | --- | --- |"]
    for name, (category, description, builder, ref) in sorted(ASSETS.items(), key=lambda item: (item[1][0], item[0])):
        layout_name, x, y, w, h = ref
        if layout_name not in pictures:
            pictures[layout_name] = render(pokeemerald, layout_name)[0]
        crop = pictures[layout_name].crop((x * 16, y * 16, (x + w) * 16, (y + h) * 16))
        path = OUT / "gba" / category / f"{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        crop.resize((crop.width * 3, crop.height * 3)).save(path)
        sig = signature(pokeemerald, ref)
        catalog[name] = {"category": category, "emerald": description, "remake": builder,
                         "reference": {"layout": layout_name, "x": x, "y": y, "width": w, "height": h}, **sig}
        numbers = " ".join("/".join(f"{m:03x}" for m in row) for row in sig["metatiles"])
        rows.append(f"| `{name}` | {category} | {description} | `{builder}` | "
                    f"![{name}](gba/{category}/{name}.png) | {sig['secondary'].removeprefix('gTileset_')}: {numbers} |")
    (OUT / "catalog.json").write_text(json.dumps(catalog, indent=2) + "\n")
    (OUT / "catalog.md").write_text("\n".join(rows) + "\n")
    print(f"{len(catalog)} assets in {OUT.relative_to(ROOT)}")


def find(pokeemerald, layout_name):
    catalog = json.loads((OUT / "catalog.json").read_text())
    entry, grid = metatiles(pokeemerald, layout_name)
    tilesets = {entry["primary_tileset"], entry["secondary_tileset"]}
    for name, asset in sorted(catalog.items()):
        pattern = asset["metatiles"]
        # Metatiles of a secondary tileset only mean the same picture in a map of that tileset
        if any(m >= 512 for row in pattern for m in row) and asset["secondary"] not in tilesets:
            continue
        h, w = len(pattern), len(pattern[0])
        found = [(x, y) for y in range(entry["height"] - h + 1) for x in range(entry["width"] - w + 1)
                 if all(grid[y + j][x:x + w] == pattern[j] for j in range(h))]
        if found:
            places = " ".join(f"({x}, {y})" for x, y in found[:8]) + (f" ... {len(found)} in all" if len(found) > 8
                                                                       else "")
            print(f"{name}: {places}")


def main():
    pokeemerald = Path(sys.argv[1])
    if len(sys.argv) > 3 and sys.argv[2] == "find":
        find(pokeemerald, sys.argv[3])
    else:
        write(pokeemerald)


if __name__ == "__main__":
    main()
