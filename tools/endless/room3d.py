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
from interior import (INTERIORS, ROOT, add_constant, move_events, read_glb_json, write_camera_boundary,  # noqa: E402
                      write_terrain)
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
        self.stairs_up = True
        self.walls = []  # the back walls' lines: (x0, x1, z) in tiles
        self.solid = set()  # tiles that furniture makes solid where Emerald's collision lets the player walk (chairs)

    # -------------------------------------------------- furniture
    def foot(self, x0, x1, z0, z1):
        """Furniture's footprint (tiles, may be fractional): it darkens the floor around it, and the tiles whose
        centers it covers are solid (Emerald lets the player walk on some, as its bed; not in 3D)."""
        self.footprints.append((x0, x1, z0, z1))
        for x in range(int(x0), int(x1) + 1):
            for z in range(int(z0), int(z1) + 1):
                if x0 <= x + 0.5 <= x1 and z0 <= z + 0.5 <= z1:
                    self.solid.add((x, z))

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

    def box_stack(self, x0, x1, z0, z1, heights):
        """Yellow cardboard boxes stacked (heights from the bottom): the top one taped shut across its lid and down
        its front, each one under it showing its tape's end. Emerald's lab has stacks of two and three."""
        self.foot(x0, x1, z0, z1)
        y = 0
        for number, h in enumerate(heights):
            last = number == len(heights) - 1
            inset = 0.05 + 0.03 * (number % 2)
            self.b.box(T(x0 + inset), T(x1 - inset), T(z0 + inset), T(z1 - inset), y, y + h,
                       top="tape_top" if last else None, front="tape_side" if last else "box_front",
                       left="box_plain", right="box_plain", ao=0.82)
            y += h

    def cup(self, cx, cz, y):
        """A cup of coffee on its saucer: a white cylinder, dark coffee inside the rim, a handle to the right."""
        x, z = T(cx), T(cz)
        self.flat(cx, cz, y + 0.2, 10, 10, "saucer")
        self.b.prism(x, z, 3.2, y + 0.3, y + 4.8, 8, "porcelain", top="coffee")
        self.b.box(x + 2.8, x + 4.6, z - 0.8, z + 0.8, y + 1.5, y + 4, top="white", front="white", right="white")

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
        from where the sitter faces. Its tile is solid: the player doesn't walk through chairs."""
        self.solid.add((int(cx), int(cz)))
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

    def rug(self, x0, x1, z0, z1, piece="rug", border=0.35):
        """A rug in nine parts, so that its border keeps its width however large it is. Its middle is cut into tiles:
        the DS interpolates depth across a polygon coarsely, and a large quad this close to the floor flickered
        through it (triangles of floor showing on the rug)."""
        xs = [T(x0), T(x0 + border), T(x1 - border), T(x1)]
        zs = [T(z0), T(z0 + border), T(z1 - border), T(z1)]
        us = [0, 0.25, 0.75, 1]
        y = 1.5

        def cuts(a, b, i):
            if i != 1:
                return [a, b]
            count = max(1, round((b - a) / UNIT))
            return [a + (b - a) * k / count for k in range(count + 1)]

        for i in range(3):
            for j in range(3):
                px, pz = cuts(xs[i], xs[i + 1], i), cuts(zs[j], zs[j + 1], j)
                for a in range(len(px) - 1):
                    for b in range(len(pz) - 1):
                        def uv(x, z):
                            fu = (x - xs[i]) / (xs[i + 1] - xs[i])
                            fv = (z - zs[j]) / (zs[j + 1] - zs[j])
                            return self.atlas.uv(piece, us[i] + (us[i + 1] - us[i]) * fu,
                                                 us[j] + (us[j + 1] - us[j]) * fv)
                        quad = [(px[a], pz[b]), (px[a], pz[b + 1]), (px[a + 1], pz[b + 1]), (px[a + 1], pz[b])]
                        self.mesh.quad(self.b.material, [(x, y, z) for x, z in quad], [uv(x, z) for x, z in quad],
                                       [gray(0.97)] * 4)

    def bed(self, x0, x1, z0, z1):
        """Emerald's bed: a gray metal frame on short legs, a tall headboard of tubes at the head (north), a white
        mattress, a raised pillow, the duvet with its orange stripe hanging over the sides, a low footboard."""
        self.foot(x0, x1, z0, z1)
        X0, X1, Z0, Z1 = T(x0), T(x1), T(z0), T(z1)
        for lx, lz in ((X0, Z0), (X1 - 1.5, Z0), (X0, Z1 - 1.5), (X1 - 1.5, Z1 - 1.5)):
            self.b.box(lx, lx + 1.5, lz, lz + 1.5, 0, 4, front="steel", left="steel", right="steel", ao=0.6)
        self.b.box(X0, X1, Z0, Z1, 3, 6, front="steel", left="steel", right="steel", ao=0.85)
        self.b.box(X0 + 0.5, X1 - 0.5, Z0 + 1, Z1 - 0.5, 6, 10, top="sheet", front="sheet", left="sheet",
                   right="sheet", ao=0.9)
        # The pillow, then the duvet over the rest
        self.b.box(X0 + 2.5, X1 - 2.5, Z0 + 2, Z0 + 8, 10, 12.5, top="pillow", front="sheet", left="sheet",
                   right="sheet", ao=0.95)
        self.b.box(X0 - 0.3, X1 + 0.3, Z0 + 9, Z1 - 0.2, 5.5, 11, top="blanket", front="blanket_side",
                   left="blanket_side", right="blanket_side", ao=0.88)
        # Headboard: two posts, two rails and the tubes between them
        for px in (X0, X1 - 1.6):
            self.b.box(px, px + 1.6, Z0, Z0 + 1.6, 0, 20, top="steel", front="steel", left="steel", right="steel",
                       ao=0.8)
        for y in (12, 18):
            self.b.box(X0 + 1.6, X1 - 1.6, Z0 + 0.3, Z0 + 1.3, y, y + 1.6, top="steel", front="steel", ao=1.0)
        for i in range(1, 4):
            tx = X0 + (X1 - X0) * i / 4 - 0.4
            self.b.box(tx, tx + 0.8, Z0 + 0.4, Z0 + 1.2, 10, 18, front="steel", ao=1.0)
        # Footboard
        self.b.box(X0, X1, Z1 - 1, Z1, 3, 9, top="steel", front="steel", left="steel", right="steel", ao=0.85)

    def chair_wood(self, cx, cz, fabric, facing):
        """A dining chair: wooden legs, a padded seat, a backrest on the side away from the table. Its tile is
        solid."""
        self.solid.add((int(cx), int(cz)))
        x, z = T(cx), T(cz)
        for lx, lz in ((x - 4, z - 4), (x + 3, z - 4), (x - 4, z + 3), (x + 3, z + 3)):
            self.b.box(lx, lx + 1.2, lz, lz + 1.2, 0, 6, front="wood_dark", left="wood_dark", right="wood_dark",
                       ao=0.6)
        self.b.box(x - 4.5, x + 4.5, z - 4.5, z + 4.5, 6, 8, top=fabric, front=fabric, left=fabric, right=fabric)
        back = {"right": (x - 4.5, x - 3, z - 4.5, z + 4.5), "left": (x + 3, x + 4.5, z - 4.5, z + 4.5)}[facing]
        self.b.box(back[0], back[1], back[2], back[3], 8, 17, top="wood_dark", front=fabric, left=fabric,
                   right=fabric)

    def mat(self, x0, x1, z0, z1, piece="mat"):
        self.b.face([(T(x0), 1.6, T(z0)), (T(x0), 1.6, T(z1)), (T(x1), 1.6, T(z1)), (T(x1), 1.6, T(z0))],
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
    def floor(self, cells, wall_z=lambda x: 1):
        """The floor, one quad per tile in front of the back wall (wall_z(x) gives its row by column), darker at
        corners next to furniture and the wall."""
        def occlusion(vx, vz):
            value = 1.0
            for x0, x1, z0, z1 in self.footprints:
                if x0 - 0.01 <= vx <= x1 + 0.01 and z0 - 0.01 <= vz <= z1 + 0.01:
                    value -= 0.14
            if any(vz <= wall_z(c) + 0.01 for c in (int(vx) - 1, int(vx)) if c >= 0):
                value -= 0.12
            return max(0.62, value)
        for (x, z) in cells:
            if z < wall_z(x):
                continue
            corners = [(x, z), (x, z + 1), (x + 1, z + 1), (x + 1, z)]
            self.mesh.quad("floor", [(T(a), 0, T(b)) for a, b in corners],
                           [(a / 2, b / 2) for a, b in corners], [gray(occlusion(a, b)) for a, b in corners])

    def stairs(self, x0, x1, z_front, up=True, steps=4, height=26):
        """A staircase in a recess of the back wall, one tile deep, behind its doorway: the treads rise (or sink)
        toward the back, between dark side walls, under a wooden frame."""
        self.stairs_up = up
        za, zb = T(z_front - 1), T(z_front)
        X0, X1 = T(x0), T(x1)
        depth = (zb - za) / steps
        for i in range(steps):
            y = (i + 1) * height / steps if up else -(i + 1) * 6
            z1 = zb - i * depth
            z0 = z1 - depth
            light = 0.95 - 0.12 * i if up else 0.7 - 0.15 * i
            self.b.face([(X0, y, z0), (X0, y, z1), (X1, y, z1), (X1, y, z0)], "step", light, 1.0)
            if up:
                self.b.face([(X0, y, z1), (X0, y - height / steps, z1), (X1, y - height / steps, z1), (X1, y, z1)],
                            "step", light * 0.7, 0.9)
        # The recess's sides and back, in shadow
        for x, facing in ((X0, 1), (X1, -1)):
            corners = [(x, WALL_HEIGHT, za), (x, -24, za), (x, -24, zb), (x, WALL_HEIGHT, zb)]
            if facing < 0:
                corners = [corners[3], corners[2], corners[1], corners[0]]
            self.b.face(corners, "shadow", 0.55, 0.6)
        self.b.face([(X0, WALL_HEIGHT, za), (X0, -24, za), (X1, -24, za), (X1, WALL_HEIGHT, za)], "shadow", 0.4, 0.5)
        # Its ceiling, level with the wall's top and the same dark band, so that the camera doesn't look down into it
        self.mesh.quad("wall", [(X0, WALL_HEIGHT, za), (X0, WALL_HEIGHT, zb), (X1, WALL_HEIGHT, zb),
                                (X1, WALL_HEIGHT, za)],
                       [(0, 0.01), (0, 0.05), (0.5, 0.05), (0.5, 0.01)], [gray(0.45)] * 4)
        # The doorway's frame on the wall
        top = 30
        self.b.box(X0 - 2, X0, zb, zb + 1.5, 0, top + 2, front="frame", left="frame", right="frame", ao=0.9)
        self.b.box(X1, X1 + 2, zb, zb + 1.5, 0, top + 2, front="frame", left="frame", right="frame", ao=0.9)
        self.b.box(X0 - 2, X1 + 2, zb, zb + 1.5, top, top + 3, top="frame", front="frame", ao=1.0)

    def back_wall(self, x0, x1, wall_z=1, height=WALL_HEIGHT, gaps=()):
        """The back wall from column x0 to x1 at row wall_z; gaps are (xa, xb, top) doorways, open below top."""
        self.walls.append((x0, x1, wall_z))
        z = T(wall_z)
        parts = []
        start = x0
        for xa, xb, top in sorted(gaps):
            parts.append((start, xa, 0))
            parts.append((xa, xb, top))
            start = xb
        parts.append((start, x1, 0))
        for a, b, bottom in parts:
            if b <= a:
                continue
            u0, u1 = (a - x0) / 2, (b - x0) / 2
            v0 = 1 - (height - bottom) / height if bottom else 0
            v0 = 0
            v1 = (height - bottom) / height
            self.mesh.quad("wall", [(T(a), height, z), (T(a), bottom, z), (T(b), bottom, z), (T(b), height, z)],
                           [(u0, v0), (u0, v1), (u1, v1), (u1, v0)],
                           [gray(1.0), gray(1.0 - 0.18 * v1), gray(1.0 - 0.18 * v1), gray(1.0)])
        span = (x1 - x0) / 2
        # Its top, a dark band, as Black 2's rooms show the walls' thickness
        self.mesh.quad("wall", [(T(x0), height, z - 6), (T(x0), height, z), (T(x1), height, z),
                                (T(x1), height, z - 6)],
                       [(0, 0.01), (0, 0.05), (span, 0.05), (span, 0.01)], [gray(0.45)] * 4)

    def wall_step(self, x, z0, z1, height=WALL_HEIGHT):
        """Where the back wall steps forward (from row z0 to row z1 at column x), its west-facing face."""
        span = (z1 - z0) / 2
        self.mesh.quad("wall", [(T(x), height, T(z0)), (T(x), 0, T(z0)), (T(x), 0, T(z1)), (T(x), height, T(z1))],
                       [(0, 0), (0, 1), (span, 1), (span, 0)], [gray(0.72), gray(0.6), gray(0.6), gray(0.72)])
        self.mesh.quad("wall", [(T(x) - 6, height, T(z0)), (T(x) - 6, height, T(z1)), (T(x), height, T(z1)),
                                (T(x), height, T(z0))],
                       [(0, 0.01), (0, 0.05), (0.2, 0.05), (0.2, 0.01)], [gray(0.45)] * 4)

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
        ("box_front", paint.box_front(32, 16)),
        ("coffee", paint.coffee(16)),
        ("saucer", paint.saucer(16)),
        ("porcelain", paint.porcelain(32, 8)),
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


def build_lab(room, cells, width, height):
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
    # Yellow cardboard boxes: stacks of two at the left and in the middle, a stack of three beside it
    room.box_stack(0, 1, 3, 4, [11, 11])
    room.box_stack(9, 10, 4, 5, [11, 11])
    room.box_stack(10, 11, 4, 5, [8, 8, 11])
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
    room.cup(1.5, 10.9, 14)
    room.rack(0.5, 10.5, "right")
    room.rack(0.5, 11.5, "right")
    room.foot(0, 1, 10, 12)
    room.chair(2.5, 10.4, "fabric_green", "left")
    room.plant(3.5, 12.4)
    # Lower right: the same table, a drawer cabinet, a chair, a plant
    room.table(11, 12, 9, 12, 14)
    room.monitor(11.5, 9.5, 14)
    room.cup(11.5, 10.9, 14)
    room.box_stack(12, 13, 10, 12, [8, 8, 11])
    room.chair(10.5, 10.4, "fabric_green", "right")
    room.plant(12.5, 9.4)
    # The exit
    room.mat(6, 8, 12, 13)
    room.floor(cells)
    room.back_wall(0, width)
    room.side_wall(0, 1, height, outward=-1)
    room.side_wall(width, 1, height, outward=1)


def house_atlas(extra, flip=()):
    """The houses' atlas; `extra` adds pieces or replaces some by name (May's house has its own colors). A mirrored
    room (see mirror) has the pieces of `flip` painted flipped, so that they read the right way once mirrored."""
    atlas = Atlas(256, 256)
    pieces = [
        ("fridge", paint.fridge(32, 64)),
        ("counter_top", paint.counter_top(64, 32)),
        ("cupboard", paint.cupboard(64, 28, "c89050")),
        ("glass_cab", paint.cupboard(32, 40, "c89050", glass=True)),
        ("window", paint.window(32, 24)),
        ("tv", paint.tv_front(32, 24)),
        ("tv_side", paint.panel(16, 16, "b8b8c0")),
        ("tv_stand", paint.panel(16, 16, "a8d0f0")),
        ("cloth", paint.tablecloth(32, 32)),
        ("cloth_side", paint.panel(32, 8, "f0a8c8")),
        ("rug", paint.rug(48, 48)),
        ("fabric_green", paint.fabric(32, 32, "70c040")),
        ("fabric_orange", paint.fabric(32, 32, "f09838")),
        ("white", paint.panel(16, 16, "f8f8f8")),
        ("sideboard", paint.cupboard(32, 16, "c8c8d0")),
        ("wood_dark", paint.panel(8, 16, "8a5a30")),
        ("edge", paint.panel(32, 8, "d8a830")),
        ("hatch", paint.hatched(64, 32)),
        ("step", paint.stairs_steps(32, 16)),
        ("shadow", paint.dark(16, 16, "403830")),
        ("frame", paint.panel(16, 16, "d8b048")),
        ("mat", paint.mat(64, 32, "f09040")),
        ("beige", paint.panel(16, 16, "e8e4d0")),
        ("mon_front", paint.monitor_front(32, 28)),
        ("keys", paint.panel(16, 8, "d0ccc0", lines=1)),
        ("steel", paint.panel(16, 16, "8890a0")),
        ("cab_top", paint.wood(32, 16, "e8c050")),
    ]
    pieces = dict(pieces)
    pieces.update(dict(extra))
    for name in (name for name in flip if name in pieces):
        pieces[name].a = pieces[name].a[:, ::-1].copy()
    for name, piece in sorted(pieces.items(), key=lambda item: (-item[1].h, -item[1].w)):
        atlas.add(name, piece)
    return atlas


# The bedroom's own pieces, Brendan's colors by default and May's by `may`
def bedroom_pieces(may=False):
    return [("bed", paint.bed_top(32, 64)),
            ("switch2_top", paint.switch2_top(64, 28)),
            ("sheet", paint.bed_sheet(32, 16)),
            ("blanket", paint.blanket(32, 48, MAY["stripe"] if may else "f09838")),
            ("blanket_side", paint.blanket_side(32, 8, MAY["stripe"] if may else "f09838")),
            ("pillow", paint.pillow(32, 16)),
            ("dock_top", paint.panel(16, 16, "383840")),
            ("clock", paint.clock(24, MAY["clock"] if may else "5878b8")),
            ("picture", paint.picture(32, 24))]


# May's house (LittlerootTown_MaysHouse_1F/2F) is Brendan's mirrored, in its own colors: a pink rug with white
# studs, a yellow tablecloth, a lilac duvet, a pink-rimmed clock, a lilac desk stool
MAY = {"stripe": "b090e0", "clock": "e07098", "rug": ("d87aa8", "f4c8dc", "fcf0f6"), "cloth": "f4e888",
       "cloth_side": "e0cc60", "stool": "a890e0"}
MAY_FLIP = ("picture", "clock", "switch2_top", "tv", "mon_front", "keys", "fridge", "glass_cab", "cupboard",
            "counter_top", "window", "mat", "step")


def may_pieces(bedroom):
    pieces = [("rug", paint.rug(48, 48, *MAY["rug"])),
              ("cloth", paint.tablecloth(32, 32, MAY["cloth"])),
              ("cloth_side", paint.panel(32, 8, MAY["cloth_side"])),
              ("fabric_orange", paint.fabric(32, 32, MAY["stool"]))]
    return (bedroom_pieces(True) if bedroom else []) + pieces


def mirror(build):
    """A room built as `build` builds its mirror image across x (the layout's columns reversed), then mirrored back:
    May's house is Brendan's mirrored, tile for tile."""
    def build_mirrored(room, cells, width, height):
        build(room, {(width - 1 - x, z): cell for (x, z), cell in cells.items()}, width, height)
        room.solid = {(width - 1 - x, z) for x, z in room.solid}
        room.walls = [(width - x1, width - x0, z) for x0, x1, z in room.walls]
        axis = T(0) + T(width)
        for name, group in room.mesh.groups.items():
            room.mesh.groups[name] = [tuple((((axis - p[0]), p[1], p[2]), uv, color) for p, uv, color in tri[::-1])
                                      for tri in group]
    return build_mirrored


def build_home_1f(room, cells, width, height):
    """The player's house, ground floor (LittlerootTown_BrendansHouse_1F, 11x9 tiles): the kitchen along the back wall
    (fridge, sink counter, glass-doored dish cabinet), windows, the stairs up in the alcove to the right, a white
    sideboard and the TV, the pink dining table with four green chairs on a blue rug, the orange door mat."""
    wall_z = lambda x: 2 if x < 7 else 3  # noqa: E731
    # Kitchen
    room.foot(0, 5, 2, 3)
    room.b.box(T(0) + 0.5, T(1) - 0.5, T(2), T(3) - 0.5, 0, 34, top="white", front="fridge", left="white",
               right="white")
    room.b.box(T(1), T(3), T(2), T(3) - 0.5, 0, 15, top="counter_top", front="cupboard", left="white",
               right="white")
    room.b.box(T(3) + 1, T(4) + 15, T(2), T(3) - 1, 0, 26, top="cab_top", front="glass_cab", left="edge",
               right="edge")
    room.on_wall(2.5, 24, 15, 12, "window", wall_z=2)
    room.on_wall(5.5, 24, 15, 12, "window", wall_z=2)
    room.on_wall(6.5, 24, 15, 12, "window", wall_z=2)
    # Living room
    room.foot(2, 5, 4, 5)
    room.b.box(T(2) + 1, T(4) - 1, T(4) + 1, T(5) - 1, 0, 12, top="white", front="sideboard", left="white",
               right="white")
    room.b.box(T(4) + 1.5, T(5) - 1.5, T(4) + 2, T(5) - 2, 0, 5, top="tv_stand", front="tv_stand",
               left="tv_stand", right="tv_stand")
    room.b.box(T(4) + 1, T(5) - 1, T(4) + 2, T(5) - 3, 5, 17, top="tv_side", front="tv", left="tv_side",
               right="tv_side")
    room.rug(1.2, 6.8, 5.7, 8.8)
    room.b.box(T(3), T(5), T(6), T(8), 10, 13, top="cloth", front="cloth_side", left="cloth_side",
               right="cloth_side")
    for lx, lz in ((3.2, 6.2), (4.7, 6.2), (3.2, 7.7), (4.7, 7.7)):
        room.b.box(T(lx), T(lx) + 2, T(lz), T(lz) + 2, 0, 10, front="wood_dark", left="wood_dark",
                   right="wood_dark", ao=0.6)
    room.foot(3, 5, 6, 8)
    for cz in (6.5, 7.5):
        room.chair_wood(2.5, cz, "fabric_green", "right")
        room.chair_wood(5.5, cz, "fabric_green", "left")
    room.mat(8, 10, 8, 9)
    # Shell
    room.floor(cells, wall_z)
    room.back_wall(0, 7, 2)
    room.back_wall(7, width, 3, gaps=[(8, 9, 30)])
    room.wall_step(7, 2, 3)
    room.stairs(8, 9, 3, up=True)
    room.side_wall(0, 2, height, outward=-1)
    room.side_wall(width, 3, height, outward=1)


def build_home_2f(room, cells, width, height):
    """The player's bedroom (LittlerootTown_BrendansHouse_2F, 9x8 tiles): the computer desk and its orange stool,
    Hoenn's map on the wall, the purple game console, the TV, the clock, the stairs down, the bed, the blue rug."""
    room.table(0, 2, 1, 2, 14)
    room.monitor(0.6, 1.45, 14)
    room.keyboard(1.3, 1.75, 14)
    room.chair(0.7, 2.35, "fabric_orange", "up")
    room.on_wall(2.5, 22, 15, 11, "picture")
    # A Nintendo Switch 2 lying on the floor by the TV, its screen lit (Emerald's bedroom has the console of its day)
    room.b.box(T(3) + 1.5, T(4) + 1.5, T(1) + 8, T(1) + 15, 0, 1.6, top="switch2_top", front="dock_top",
               left="dock_top", right="dock_top", ao=0.9)
    room.foot(4, 5, 1, 2)
    room.b.box(T(4) + 1.5, T(5) - 1.5, T(1) + 2, T(2) - 2, 0, 5, top="tv_stand", front="tv_stand",
               left="tv_stand", right="tv_stand")
    room.b.box(T(4) + 1, T(5) - 1, T(1) + 2, T(2) - 3, 5, 17, top="tv_side", front="tv", left="tv_side",
               right="tv_side")
    room.on_wall(5.45, 25, 12, 12, "clock")
    room.bed(0.9, 2.1, 3.9, 5.8)
    room.rug(4.2, 7.8, 3.2, 6.9)
    room.floor(cells)
    room.back_wall(0, width, 1, gaps=[(7, 8, 30)])
    room.stairs(7, 8, 1, up=False)
    room.side_wall(0, 1, height, outward=-1)
    room.side_wall(width, 1, height, outward=1)


def truck_atlas():
    atlas = Atlas(256, 256)
    pieces = [
        ("box_side", paint.cardboard(32, 32)),
        ("box_top", paint.cardboard(32, 32, True)),
        ("tape_side", paint.taped_box(32, 32)),
        ("tape_top", paint.taped_box(32, 32, True)),
        ("box_plain", paint.panel(16, 16, "e0b840")),
        ("box_front", paint.box_front(32, 16)),
        ("cab_front", paint.drawers(32, 48, "b8bcc8", 3)),
        ("cab_side", paint.panel(32, 48, "a8acb8")),
        ("cab_top", paint.wood(32, 16, "b07850")),
        ("light", paint.panel(16, 16, "fffbe8")),
        ("glow", paint.panel(16, 16, "fff4c8")),
        ("strap", paint.panel(16, 16, "48508a")),
        ("shadow", paint.dark(16, 16, "28304c")),
    ]
    for name, piece in sorted(pieces, key=lambda item: (-item[1].h, -item[1].w)):
        atlas.add(name, piece)
    return atlas


def build_truck(room, cells, width, height):
    """The inside of the moving truck (Emerald's InsideOfTruck, 5x5 tiles): the family's moving boxes stacked along
    the left side and the back, Mom's chest of drawers against the back wall, and the open back door on the right,
    where the daylight comes in (rows 1 to 3). Its walls are the truck's blue."""
    # Left side: a column of boxes, two high
    room.box_stack(0, 1, 0, 1, [12, 12])
    room.box_stack(0, 1, 1, 2, [12, 12])
    room.box_stack(0, 1, 2, 3, [12, 10])
    room.box_stack(0, 1, 3, 4, [12, 12])
    room.box_stack(0, 1, 4, 5, [12])
    # Back: a box, the chest of drawers, a box with a strap
    room.box_stack(1, 2, 0, 1, [12, 11])
    room.cabinet(2, 4, 0.1, 0.95, 24)
    room.box_stack(4, 5, 0, 1, [12, 12, 10])
    # Front: the boxes that close the way, the lower one with its lid open (Emerald's darker top)
    room.box_stack(1, 2, 3, 4, [12, 10])
    room.box_stack(2, 3, 3, 4, [12])
    room.box_stack(1, 2, 4, 5, [12])
    room.box_stack(2, 3, 4, 5, [12, 12])
    room.box_stack(3, 4, 4, 5, [12])
    # The open back door: daylight on the floor and a bright opening in the right wall
    room.mat(4, 5, 1, 4, "light")
    room.floor(cells, wall_z=lambda x: 0)
    room.back_wall(0, width, wall_z=0)
    room.side_wall(0, 0, height, outward=-1)
    room.side_wall(width, 0, 1, outward=1)
    room.side_wall(width, 4, height, outward=1)
    x = T(width) + 0.2
    room.b.face([(x, WALL_HEIGHT - 6, T(4)), (x, 0, T(4)), (x, 0, T(1)), (x, WALL_HEIGHT - 6, T(1))], "glow", 1.0, 1.0)


ROOMS = {
    "truck": {"atlas": truck_atlas, "build": build_truck, "floor": lambda: paint.wood_floor("a4a8b4", plank=8),
              "wall": lambda: paint.wall("5c66a8", "4c5694", "3c4478", "2c3258")},
    "lab": {"atlas": lab_atlas, "build": build_lab, "width": 13,
            "floor": lambda: paint.floor_tiles(), "wall": lambda: paint.wall()},
    "player_house_1f": {"atlas": lambda: house_atlas([]), "build": build_home_1f,
                        "floor": lambda: paint.wood_floor("d8c060"),
                        "wall": lambda: paint.wall("ece8cc", "e2dcbc", "c8b890", "a08858")},
    "player_house_2f": {"atlas": lambda: house_atlas(bedroom_pieces()),
                        "build": build_home_2f, "floor": lambda: paint.wood_floor("d8c060"),
                        "wall": lambda: paint.wall("ece8cc", "e2dcbc", "c8b890", "a08858")},
    "may_house_1f": {"atlas": lambda: house_atlas(may_pieces(False), MAY_FLIP), "build": mirror(build_home_1f),
                     "floor": lambda: paint.wood_floor("d8c060"),
                     "wall": lambda: paint.wall("ece8cc", "e2dcbc", "c8b890", "a08858")},
    "may_house_2f": {"atlas": lambda: house_atlas(may_pieces(True), MAY_FLIP), "build": mirror(build_home_2f),
                     "floor": lambda: paint.wood_floor("d8c060"),
                     "wall": lambda: paint.wall("ece8cc", "e2dcbc", "c8b890", "a08858")},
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
    spec["build"](room, cells, width, height)
    set_constant = "MAP_TEXTURE_SET_" + set_name.upper()
    add_constant(ROOT / "generated/map_texture_sets.txt", set_constant)
    model_dir = ROOT / "res/field/maps/models" / interior["model"]
    doc = read_glb_json(model_dir / "model.glb")
    node_name = next(node["name"] for node in doc["nodes"] if "mesh" in node)
    write_glb(model_dir / "model.glb", node_name, room.mesh, images, f"../../textures/{set_name}/")
    blocked = {key for key, cell in cells.items() if cell["collision"] or cell.get("stairs")} | room.solid
    write_terrain(model_dir / "terrain_0.csv", cells, blocked)
    # A staircase's warp tile is a wall with a slope, which the walk-in warp needs, as the game's houses have it. The
    # height on a sloped tile depends on where the tile is (the plane is the chunk's), so the slope and offset are
    # chosen per tile: level with the floor at the tile's front edge, 8 units up (or down) at its back edge. A fixed
    # pair put the player 270 units up on arriving at the bedroom's stairs, until the first step
    stairs = {key for key, cell in cells.items() if cell.get("stairs")}
    terrain = model_dir / "terrain_0.csv"
    rows = terrain.read_text().splitlines()
    for number, row in enumerate(rows[1:], 1):
        x, z, shape, slope, offset, tile, diagonal = row.split(",")
        if (int(x), int(z)) in stairs:
            slope, offset = stairs_plane(int(x), int(z), 8 if room.stairs_up else -8)
            rows[number] = ",".join([x, z, shape, str(slope), str(offset), tile, diagonal])
    terrain.write_text("\n".join(rows) + "\n")
    data = json.loads((model_dir / "data.json").read_text())
    data.update({"texture_set": set_constant, "written": True})
    (model_dir / "data.json").write_text(json.dumps(data, indent=4) + "\n")
    setup_zone(interior, width, height)
    print(f"{name}: {room.mesh.count()} triangles")


def height_tables():
    """The game's slope (normals) and height offset tables, read from map_chunk_height.c."""
    import re
    source = (ROOT / "src/field/map/map_chunk_height.c").read_text()

    def table(name):
        body = re.search(name + r"\[[^\]]*\]\s*=\s*\{(.*?)\};", source, re.S).group(1)
        return [int(v, 0) for v in re.findall(r"-?0x[0-9a-fA-F]+|-?\d+", body)]
    return table("MAP_HEIGHT_SLOPE_TABLE"), table("MAP_HEIGHT_OFFSET_TABLE")


def stairs_plane(x, z, rise, chunk_tiles=32):
    """The (slope, offset) indices of a plane over tile (x, z) of a chunk: height 0 at the tile's front edge (z + 1),
    `rise` at its back edge (z), level across x. The game's height is -(offset + nx * px + nz * pz) / ny, with
    (px, pz) relative to the chunk's center (FieldChunkAccessor_GetTerrainCore)."""
    slopes, offsets = height_tables()
    front = (z + 1) * 16 - chunk_tiles * 8
    best = None
    for index in range(len(slopes) // 3):
        nx, ny, nz = slopes[3 * index], slopes[3 * index + 1], -slopes[3 * index + 2]
        if nx != 0 or ny <= 0 or nz == 0 or abs(nz / ny * 16 - rise) > 1.5:
            continue
        target = -nz * front
        for offset_index, offset in enumerate(offsets):
            error = abs(offset - target) + abs(nz / ny * 16 - rise) * 4096
            if best is None or error < best[0]:
                best = (error, index, offset_index)
    return best[1], best[2]


def setup_zone(interior, width, height):
    """The first time a room is built: its own area (the old one's, with the new texture set), the music and place of
    another zone if it takes them, the camera's bounds and Emerald's places for its events. Once done (the zone has
    the new area), these stay as they are, with any tuning made since."""
    zone_path = ROOT / "res/field/zones" / f"{interior['zone']}.json"
    zone = json.loads(zone_path.read_text())
    area_constant = "AREA_" + interior["set"].upper()
    if zone["area"] == area_constant:
        return
    old = ROOT / "res/field/areas" / (zone["area"].removeprefix("AREA_").lower() + ".json")
    area = json.loads(old.read_text())
    area["texture_set"] = "MAP_TEXTURE_SET_" + interior["set"].upper()
    area["srt_animation"] = 0
    area["pattern_animation"] = None
    area["lights"] = "FIELD_LIGHTS_AREA_1"  # as the lab's: plain daylight
    (ROOT / "res/field/areas" / f"{interior['set']}.json").write_text(json.dumps(area, indent=4) + "\n")
    add_constant(ROOT / "generated/areas.txt", area_constant)
    zone["area"] = area_constant
    if "like_zone" in interior:
        like = json.loads((ROOT / "res/field/zones" / f"{interior['like_zone']}.json").read_text())
        for key in ("bgm", "parent", "place", "place_display", "weather", "battle_bg"):
            zone[key] = like[key]
    zone_path.write_text(json.dumps(zone, indent=4, ensure_ascii=False) + "\n")
    write_camera_boundary(zone["cam_bound"], width, height)
    move_events(interior)


def main():
    pokeemerald = Path(sys.argv[1])
    for name in sys.argv[2:]:
        build_room(pokeemerald, name)


if __name__ == "__main__":
    main()
