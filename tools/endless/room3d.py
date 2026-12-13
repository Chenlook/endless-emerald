#!/usr/bin/env python3
"""Endless Emerald: Emerald's interiors recreated in 3D (modeled furniture, painted textures, baked light).

    python3 tools/endless/room3d.py POKEEMERALD_DIR NAME...

NAME is a room of ROOMS. Its layout, collision, warps, events and camera come from Emerald's map (interior.py's
INTERIORS, gba_map.py); its look is built here: a floor and a back wall, and each piece of furniture of Emerald's
room as a low-poly model at Emerald's place, textured with paint.py's textures. No Black 2 asset and no GBA tile is
used. The textures go to a new texture set (res/field/maps/textures/<set>/), the model to the zone's map model.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paint  # noqa: E402
from gba_map import render  # noqa: E402
from interior import INTERIORS, ROOT, add_constant, read_glb_json, write_terrain  # noqa: E402
from kit3d import Atlas, Builder, Mesh, UNIT, gray, hexc, write_glb  # noqa: E402

HALF = 256
WALL_HEIGHT = 44


def T(v):
    """A tile coordinate (may be fractional) to the model's units."""
    return v * UNIT - HALF


class Room:
    def __init__(self, atlas):
        self.mesh = Mesh()
        self.atlas = atlas
        self.b = Builder(self.mesh, "props", atlas)
        self.footprints = []  # (x0, x1, z0, z1) in tiles, for the floor's ambient occlusion

    # -------------------------------------------------- furniture
    def foot(self, x0, x1, z0, z1):
        self.footprints.append((x0, x1, z0, z1))

    def desk(self, x0, x1, z0, z1, h=14, top="desk_top", front="desk_front", side="desk_side"):
        self.foot(x0, x1, z0, z1)
        self.b.box(T(x0), T(x1), T(z0), T(z1), 0, h, top=top, front=front, left=side, right=side)

    def table(self, x0, x1, z0, z1, h=14, top="hatch", legs="wood_dark"):
        """A table on four legs: a slab and its edge, legs inset at the corners."""
        self.foot(x0, x1, z0, z1)
        X0, X1, Z0, Z1 = T(x0) + 0.5, T(x1) - 0.5, T(z0) + 0.5, T(z1) - 0.5
        self.b.box(X0, X1, Z0, Z1, h - 2.5, h, top=top, front="edge", left="edge", right="edge", ao=0.9)
        for lx, lz in ((X0 + 1, Z0 + 1), (X1 - 3, Z0 + 1), (X0 + 1, Z1 - 3), (X1 - 3, Z1 - 3)):
            self.b.box(lx, lx + 2, lz, lz + 2, 0, h - 2.5, front=legs, left=legs, right=legs, ao=0.6)

    def rack(self, cx, cz, facing="down"):
        """A document rack holding a blue binder; it shows its binder toward `facing`."""
        x, z = T(cx), T(cz)
        if facing in ("down", "up"):
            self.b.box(x - 5, x + 5, z - 2, z + 2, 0, 13, front="rack", top="white", left="white", right="white")
        else:
            self.b.box(x - 2, x + 2, z - 5, z + 5, 0, 13, top="white", front="white",
                       left="rack" if facing == "left" else "white", right="rack" if facing == "right" else "white")

    def taped(self, x0, x1, z0, z1, y=0, h=10):
        """A yellow cardboard box, taped down the middle."""
        self.b.box(T(x0), T(x1), T(z0), T(z1), y, y + h, top="tape_top", front="tape_side", left="box_plain",
                   right="box_plain", ao=0.82)

    def shelf(self, x0, x1, z0, z1, h=40, front="shelf_front"):
        self.foot(x0, x1, z0, z1)
        self.b.box(T(x0), T(x1), T(z0), T(z1), 0, h, top="shelf_top", front=front, left="shelf_side",
                   right="shelf_side")

    def cabinet(self, x0, x1, z0, z1, h=22):
        self.foot(x0, x1, z0, z1)
        self.b.box(T(x0), T(x1), T(z0), T(z1), 0, h, top="cab_top", front="cab_front", left="cab_side",
                   right="cab_side")

    def carton(self, x0, x1, z0, z1, y=0, h=10):
        self.b.box(T(x0), T(x1), T(z0), T(z1), y, y + h, top="box_top", front="box_side", left="box_side",
                   right="box_side", ao=0.85)

    def monitor(self, cx, cz, y, w=12, h=11, d=9):
        x0, x1, z0, z1 = T(cx) - w / 2, T(cx) + w / 2, T(cz) - d / 2, T(cz) + d / 2
        self.b.box(x0 + 3, x1 - 3, z0 + 1, z1 - 3, y, y + 2, top="beige", front="beige")
        self.b.box(x0, x1, z0, z1, y + 2, y + 2 + h, top="beige", front="mon_front", left="beige", right="beige",
                   ao=0.9)

    def keyboard(self, cx, cz, y):
        self.b.box(T(cx) - 5, T(cx) + 5, T(cz) - 1.5, T(cz) + 1.5, y, y + 1, top="keys", front="beige")

    def tower(self, x0, x1, z0, z1, h=30):
        self.foot(x0, x1, z0, z1)
        self.b.box(T(x0), T(x1), T(z0), T(z1), 0, h, top="beige", front="tower_front", left="beige", right="beige")

    def chair(self, cx, cz, fabric, facing="up"):
        """An office chair: a five-legged base and post in steel, a padded seat and a backrest on the far side
        from where the sitter faces."""
        x, z = T(cx), T(cz)
        self.b.box(x - 5, x + 5, z - 1, z + 1, 0, 1.5, top="steel", front="steel")
        self.b.box(x - 1, x + 1, z - 5, z + 5, 0, 1.5, top="steel", left="steel", right="steel")
        self.b.box(x - 1, x + 1, z - 1, z + 1, 1.5, 6, front="steel", left="steel", right="steel")
        self.b.box(x - 5, x + 5, z - 5, z + 5, 6, 9, top=fabric, front=fabric, left=fabric, right=fabric, ao=0.7)
        back = {"up": (x - 5, x + 5, z + 3, z + 5), "down": (x - 5, x + 5, z - 5, z - 3),
                "left": (x + 3, x + 5, z - 5, z + 5), "right": (x - 5, x - 3, z - 5, z + 5)}[facing]
        self.b.box(back[0], back[1], back[2], back[3], 9, 19, top=fabric, front=fabric, left=fabric,
                   right=fabric, ao=0.85)

    def plant(self, cx, cz, size=26):
        x, z = T(cx), T(cz)
        self.b.prism(x, z, 5.5, 0, 8, 8, "pot", top="soil")
        self.b.cross(x, z, size, 5, size * 0.85, "leaves")
        self.b.billboard(x, z + 0.5, size * 0.8, 6, size * 0.7, "leaves", 1.0)

    def machine(self, cx, cz):
        """Birch's machine: an octagonal metal base and a red glass dome."""
        x, z = T(cx), T(cz)
        self.b.prism(x, z, 15, 0, 13, 8, "metal", top="disk")
        self.b.dome(x, z, 10, 13, 9, 8, 3, "gloss")

    def mat(self, x0, x1, z0, z1, piece="mat"):
        self.b.face([(T(x0), 0.4, T(z0)), (T(x0), 0.4, T(z1)), (T(x1), 0.4, T(z1)), (T(x1), 0.4, T(z0))],
                    piece, 0.98, 1.0)

    def flat(self, cx, cz, y, w, d, piece):
        x, z = T(cx), T(cz)
        self.b.face([(x - w / 2, y, z - d / 2), (x - w / 2, y, z + d / 2), (x + w / 2, y, z + d / 2),
                     (x + w / 2, y, z - d / 2)], piece, 1.0, 1.0)

    def on_wall(self, cx, y, w, h, piece, wall_z=1):
        z = T(wall_z) + 0.3
        x = T(cx)
        self.b.face([(x - w / 2, y + h, z), (x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y + h, z)], piece,
                    0.95, 0.95)

    # -------------------------------------------------- shell
    def floor(self, cells, rows_from=1, wall_z=1):
        """The floor, one quad per tile, darker at corners next to furniture and the back wall."""
        def occlusion(vx, vz):
            value = 1.0
            for x0, x1, z0, z1 in self.footprints:
                if x0 - 0.01 <= vx <= x1 + 0.01 and z0 - 0.01 <= vz <= z1 + 0.01:
                    value -= 0.14
            if vz <= wall_z + 0.01:
                value -= 0.12
            return max(0.62, value)
        for (x, z) in cells:
            if z < rows_from:
                continue
            corners = [(x, z), (x, z + 1), (x + 1, z + 1), (x + 1, z)]
            self.mesh.quad("floor", [(T(a), 0, T(b)) for a, b in corners],
                           [(a / 2, b / 2) for a, b in corners], [gray(occlusion(a, b)) for a, b in corners])

    def back_wall(self, x0, x1, wall_z=1, height=WALL_HEIGHT):
        z = T(wall_z)
        span = (x1 - x0) / 2
        self.mesh.quad("wall", [(T(x0), height, z), (T(x0), 0, z), (T(x1), 0, z), (T(x1), height, z)],
                       [(0, 0), (0, 1), (span, 1), (span, 0)], [gray(1.0), gray(0.82), gray(0.82), gray(1.0)])
        # Its top, a dark band, as Black 2's rooms show the walls' thickness
        self.mesh.quad("wall", [(T(x0), height, z - 6), (T(x0), height, z), (T(x1), height, z),
                                (T(x1), height, z - 6)],
                       [(0, 0.01), (0, 0.05), (span, 0.05), (span, 0.01)], [gray(0.45)] * 4)

    def side_wall(self, x, z0, z1, height=WALL_HEIGHT, outward=-1):
        """A side wall, its face toward the room (lit less than the back wall) and its dark top."""
        span = (z1 - z0) / 2
        xs = T(x)
        top = [(xs, height, T(z0)), (xs, 0, T(z0)), (xs, 0, T(z1)), (xs, height, T(z1))]
        if outward > 0:
            top = [top[3], top[2], top[1], top[0]]
        light = 0.72 if outward < 0 else 0.66
        self.mesh.quad("wall", top, [(0, 0), (0, 1), (span, 1), (span, 0)] if outward < 0 else
                       [(span, 0), (span, 1), (0, 1), (0, 0)],
                       [gray(light), gray(light * 0.8), gray(light * 0.8), gray(light)])
        xa, xb = (xs - 6, xs) if outward < 0 else (xs, xs + 6)
        self.mesh.quad("wall", [(xa, height, T(z0) - 6), (xa, height, T(z1)), (xb, height, T(z1)),
                                (xb, height, T(z0) - 6)],
                       [(0, 0.01), (0, 0.05), (0.2, 0.05), (0.2, 0.01)], [gray(0.45)] * 4)


def lab_atlas():
    atlas = Atlas(256, 256)
    pieces = [
        ("shelf_front", paint.shelf(64, 96)),
        ("shelf_side", paint.panel(32, 96, "ece8d8", lines=2)),
        ("leaves", paint.leaves(64)),
        ("metal", paint.metal(128, 24)),
        ("desk_top", paint.wood(64, 32)),
        ("gloss", paint.gloss(64, 32)),
        ("mat", paint.mat(64, 32)),
        ("cab_front", paint.drawers(32, 48, "e0b040", 3)),
        ("cab_side", paint.panel(32, 48, "d8a838")),
        ("tower_front", paint.tower_front(24, 48)),
        ("desk_front", paint.drawers(64, 24, "d8a848", 1)),
        ("desk_side", paint.panel(32, 24, "c89838")),
        ("box_side", paint.cardboard(32, 32)),
        ("box_top", paint.cardboard(32, 32, True)),
        ("tape_side", paint.taped_box(32, 32)),
        ("tape_top", paint.taped_box(32, 32, True)),
        ("box_plain", paint.panel(16, 16, "e0b840")),
        ("hatch", paint.hatched(64, 32)),
        ("edge", paint.panel(32, 8, "d8a830")),
        ("wood_dark", paint.panel(8, 16, "8a5a30")),
        ("rack", paint.binder_rack(24, 32)),
        ("white", paint.panel(16, 16, "f4f4f8")),
        ("glass_shelf", paint.glass_shelf(64, 48)),
        ("mug", paint.mug(16)),
        ("mon_front", paint.monitor_front(32, 28)),
        ("disk", paint.disk(32)),
        ("fabric_green", paint.fabric(32, 32, "58b048")),
        ("fabric_blue", paint.fabric(32, 32, "4878d0")),
        ("poster", paint.poster(32, 24)),
        ("shelf_top", paint.panel(64, 16, "f4f0e4")),
        ("cab_top", paint.wood(32, 16, "e8c050")),
        ("pot", paint.pot(32, 16)),
        ("beige", paint.panel(16, 16, "e8e4d0")),
        ("soil", paint.soil(16)),
        ("paper", paint.paper(16, 16)),
        ("steel", paint.panel(16, 16, "8890a0")),
        ("keys", paint.panel(16, 8, "d0ccc0", lines=1)),
        ("book_red", paint.book(16, 8, "d84848")),
        ("book_blue", paint.book(16, 8, "4870c8")),
    ]
    for name, piece in sorted(pieces, key=lambda item: (-item[1].h, -item[1].w)):
        atlas.add(name, piece)
    return atlas


def build_lab(room):
    """Birch's lab, piece by piece at Emerald's places (LittlerootTown_ProfessorBirchsLab, 13x13 tiles), each object
    as Emerald draws it: yellow hatched tables on legs, yellow taped boxes, document racks, glass bookcases."""
    # Along the back wall: the computer table (a tower and a monitor), two research tables with papers and books
    room.table(3, 5, 1, 2)
    room.tower(3.15, 3.65, 1.15, 1.85, 14 + 13)
    room.footprints.pop()
    room.monitor(4.2, 1.45, 14)
    room.keyboard(4.2, 1.85, 14)
    room.table(6, 8, 1, 2)
    room.table(8, 10, 1, 2)
    room.flat(6.8, 1.5, 14.1, 9, 7, "paper")
    room.flat(7.4, 1.4, 14.3, 10, 5, "book_red")
    room.flat(9.2, 1.5, 14.1, 10, 5, "book_blue")
    room.flat(8.6, 1.4, 14.2, 8, 7, "paper")
    room.on_wall(7.5, 24, 14, 11, "poster")
    room.on_wall(8.6, 26, 12, 10, "poster")
    room.shelf(0, 2, 1, 2, 42)                  # tall bookshelf, top left
    room.plant(2.5, 1.6)
    room.chair(4.4, 3.3, "fabric_green", "up")  # in front of the computer table
    # Top right: three document racks
    room.rack(11.5, 2.3)
    room.rack(12.5, 2.3)
    room.rack(12.5, 3.4)
    room.foot(11, 13, 2, 4)
    # Yellow taped boxes, two high, at the left and in the middle; a yellow drawer cabinet beside them
    room.taped(0.05, 0.95, 3.05, 3.95, 0, 11)
    room.taped(0.1, 0.9, 3.1, 3.9, 11, 10)
    room.foot(0, 1, 3, 4)
    room.taped(9.05, 9.95, 4.05, 4.95, 0, 11)
    room.taped(9.1, 9.9, 4.1, 4.9, 11, 10)
    room.foot(9, 10, 4, 5)
    room.cabinet(10, 11, 4, 5, 26)
    # The two low glass bookcases, a yellow box on each
    room.foot(0, 4, 6, 8)
    for x0 in (0, 2):
        room.b.box(T(x0) + 0.5, T(x0 + 2) - 0.5, T(6), T(8), 0, 24, top="white", front="glass_shelf",
                   left="shelf_side", right="shelf_side")
        room.taped(x0 + 0.6, x0 + 1.4, 6.3, 7.1, 24, 9)
    # Birch's machine and the two computers beside it, right
    room.machine(11, 7)
    room.foot(10, 12, 6, 8)
    room.tower(12.05, 12.5, 6.2, 7.9, 28)
    room.tower(12.5, 12.95, 6.2, 7.9, 28)
    # Lower left: a long table with a computer and a mug, two document racks, a green chair
    room.table(1, 2, 9, 12, 14)
    room.monitor(1.5, 9.5, 14)
    room.flat(1.5, 10.9, 14.2, 7, 7, "mug")
    room.rack(0.5, 10.5, "right")
    room.rack(0.5, 11.5, "right")
    room.foot(0, 1, 10, 12)
    room.chair(2.5, 10.4, "fabric_green", "left")
    room.plant(3.5, 12.4)
    # Lower right: the same table, a drawer cabinet, a chair, a plant
    room.table(11, 12, 9, 12, 14)
    room.monitor(11.5, 9.5, 14)
    room.flat(11.5, 10.9, 14.2, 7, 7, "mug")
    room.cabinet(12, 13, 10, 12, 24)
    room.chair(10.5, 10.4, "fabric_green", "right")
    room.plant(12.5, 9.4)
    # The exit
    room.mat(6, 8, 12, 13)


ROOMS = {
    "lab": {"atlas": lab_atlas, "build": build_lab, "width": 13,
            "floor": lambda: paint.floor_tiles(), "wall": lambda: paint.wall()},
}


def build_room(pokeemerald, name):
    spec, interior = ROOMS[name], INTERIORS[name]
    _, cells, width, height = render(pokeemerald, interior["layout"])
    for (x, z), _, _, _, transition in interior["warps"]:
        if transition != "WARP_TRANSITION_MAT":
            cells[x, z]["stairs"] = True
    set_name = interior["set"]
    set_dir = ROOT / "res/field/maps/textures" / set_name
    set_dir.mkdir(parents=True, exist_ok=True)
    for old in set_dir.glob("*.png"):
        old.unlink()
    atlas = spec["atlas"]()
    # Texture names are at most 13 characters, so that their palettes' (<name>_pl) fit Nitro's 16
    images = {"props": f"{name[:8]}_atl.png", "floor": f"{name[:8]}_flr.png", "wall": f"{name[:8]}_wal.png"}
    atlas.canvas.image().save(set_dir / images["props"])
    spec["floor"]().image().save(set_dir / images["floor"])
    spec["wall"]().image().save(set_dir / images["wall"])
    room = Room(atlas)
    spec["build"](room)
    room.floor(cells)
    room.back_wall(0, width)
    room.side_wall(0, 1, height, outward=-1)
    room.side_wall(width, 1, height, outward=1)
    set_constant = "MAP_TEXTURE_SET_" + set_name.upper()
    add_constant(ROOT / "generated/map_texture_sets.txt", set_constant)
    model_dir = ROOT / "res/field/maps/models" / interior["model"]
    doc = read_glb_json(model_dir / "model.glb")
    node_name = next(node["name"] for node in doc["nodes"] if "mesh" in node)
    write_glb(model_dir / "model.glb", node_name, room.mesh, images, f"../../textures/{set_name}/")
    blocked = {key for key, cell in cells.items() if cell["collision"] or cell.get("stairs")}
    write_terrain(model_dir / "terrain_0.csv", cells, blocked)
    data = json.loads((model_dir / "data.json").read_text())
    data.update({"texture_set": set_constant, "written": True})
    (model_dir / "data.json").write_text(json.dumps(data, indent=4) + "\n")
    # Events, warps and the camera's bounds stay as interior.py set them (and as they were tuned since)
    print(f"{name}: {room.mesh.count()} triangles")


def main():
    pokeemerald = Path(sys.argv[1])
    for name in sys.argv[2:]:
        build_room(pokeemerald, name)


if __name__ == "__main__":
    main()
