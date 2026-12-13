#!/usr/bin/env python3
"""Endless Emerald: the kit that recreated Emerald's assets are built with (no Black 2 asset, no GBA tile pasted).

Geometry: a Mesh of textured quads whose vertices carry a baked color (light from the camera's side: tops brightest,
fronts lighter than sides, ambient occlusion toward the floor), written as a GLB that map_model_data.py packs. Vertices
have no normals, so the DS draws them with their color alone, as Black 2's baked rooms are drawn.

Textures: painted here in code at the DS's density (2 texels for a game unit, 32 for a tile, where the GBA has 16),
with shading, highlights and outlines, then reduced to the 15-bit colors and the 255-color palette of a texture.
Small pieces share an Atlas; repeating surfaces (floors, walls) are textures of their own.
"""
import json
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image

UNIT = 16  # a tile, in game units
RNG = np.random.default_rng(3)


# ---------------------------------------------------------------- colors

def hexc(value):
    value = value.lstrip("#")
    return np.array([int(value[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


def shade(color, factor):
    """Darker (factor < 1) toward a cool hue, lighter (factor > 1) toward a warm white, as DS pixel art shades."""
    color = np.asarray(color, dtype=float)
    if factor < 1:
        cool = np.array([40.0, 40.0, 70.0])
        return color * factor + cool * (1 - factor) * 0.35
    warm = np.array([255.0, 250.0, 235.0])
    return color + (warm - color) * min(1.0, factor - 1)


class Canvas:
    """An RGBA picture painted with numpy (rows are y, from the top)."""

    def __init__(self, width, height, color=(0, 0, 0), alpha=255):
        self.a = np.zeros((height, width, 4), dtype=float)
        self.a[..., :3] = color
        self.a[..., 3] = alpha
        self.w, self.h = width, height

    def rect(self, x, y, w, h, color, alpha=255):
        x0, y0, x1, y1 = max(0, x), max(0, y), min(self.w, x + w), min(self.h, y + h)
        if x1 > x0 and y1 > y0:
            self.a[y0:y1, x0:x1, :3] = color
            self.a[y0:y1, x0:x1, 3] = alpha

    def px(self, x, y, color, alpha=255):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x, :3] = color
            self.a[y, x, 3] = alpha

    def hline(self, x, y, w, color):
        self.rect(x, y, w, 1, color)

    def vline(self, x, y, h, color):
        self.rect(x, y, 1, h, color)

    def frame(self, x, y, w, h, color):
        self.hline(x, y, w, color)
        self.hline(x, y + h - 1, w, color)
        self.vline(x, y, h, color)
        self.vline(x + w - 1, y, h, color)

    def bevel(self, x, y, w, h, base, light=1.25, dark=0.72, outline=None):
        """A raised panel: lit top and left edges, shadowed bottom and right."""
        self.rect(x, y, w, h, base)
        self.hline(x, y, w, shade(base, light))
        self.vline(x, y, h, shade(base, light))
        self.hline(x, y + h - 1, w, shade(base, dark))
        self.vline(x + w - 1, y, h, shade(base, dark))
        if outline is not None:
            self.frame(x - 1, y - 1, w + 2, h + 2, outline)

    def vgradient(self, x, y, w, h, top, bottom):
        for row in range(h):
            t = row / max(1, h - 1)
            self.rect(x, y + row, w, 1, np.asarray(top) * (1 - t) + np.asarray(bottom) * t)

    def noise(self, x, y, w, h, amount, scale=1):
        """Grain: each block of scale texels brightened or darkened a little."""
        bw, bh = -(-w // scale), -(-h // scale)
        grain = RNG.normal(0, amount, (bh, bw))
        grain = np.kron(grain, np.ones((scale, scale)))[:h, :w]
        region = self.a[y:y + h, x:x + w, :3]
        region += grain[:region.shape[0], :region.shape[1], None]

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        ys, xs = np.mgrid[0:self.h, 0:self.w]
        inside = ((xs + 0.5 - cx) / rx) ** 2 + ((ys + 0.5 - cy) / ry) ** 2 <= 1
        self.a[inside, :3] = color
        self.a[inside, 3] = alpha
        return inside

    def paste(self, other, x, y):
        h, w = other.a.shape[:2]
        self.a[y:y + h, x:x + w] = other.a

    def image(self):
        """The picture in the DS's 15-bit colors, with at most 255 of them (and transparency as color 0)."""
        rgba = np.clip(self.a, 0, 255)
        rgb = (np.round(rgba[..., :3] / 255 * 31) * 255 / 31).astype(np.uint8)
        alpha = np.where(rgba[..., 3] >= 128, 255, 0).astype(np.uint8)
        image = Image.fromarray(np.dstack([rgb, alpha]), "RGBA")
        colors = {tuple(c) for c in rgb[alpha == 255].reshape(-1, 3)}
        if len(colors) > 255:
            quantized = Image.fromarray(rgb, "RGB").quantize(255, method=Image.Quantize.MEDIANCUT,
                                                              dither=Image.Dither.NONE).convert("RGB")
            q = (np.round(np.asarray(quantized) / 255 * 31) * 255 / 31).astype(np.uint8)
            image = Image.fromarray(np.dstack([q, alpha]), "RGBA")
        return image


def halve(canvas):
    """The canvas at half its size, each texel the average of four (weighted by their opacity), opaque where at least
    half of them were. Endless Emerald paints its textures at 2 texels a unit; Black 2 maps 1 texel a unit (16 a
    tile), since the DS samples textures without mipmaps: at 2, a texture shows about 1.5 texels a screen pixel and
    its fine lines (grout, blades, joints) appear and vanish as the camera moves, which is the ground "flickering".
    Halving keeps the painting's look and drops what the screen cannot show."""
    a = canvas.a
    h, w = a.shape[0] // 2, a.shape[1] // 2
    blocks = a[:h * 2, :w * 2].reshape(h, 2, w, 2, 4)
    weight = blocks[..., 3:4] / 255
    total = weight.sum(axis=(1, 3))
    color = (blocks[..., :3] * weight).sum(axis=(1, 3)) / np.maximum(total, 1e-6)
    out = Canvas(w, h, (0, 0, 0), 0)
    out.a[..., :3] = color
    out.a[..., 3] = np.where(total[..., 0] >= 2, 255, 0)
    return out


class Atlas:
    """Pieces packed into one texture by rows; uv(name, u, v) maps a piece's own 0-1 coordinates to the atlas's."""

    def __init__(self, width, height):
        self.canvas = Canvas(width, height, (0, 0, 0), 0)
        self.regions = {}
        self.x = self.y = self.row = 0

    def add(self, name, piece):
        if self.x + piece.w > self.canvas.w:
            self.x, self.y, self.row = 0, self.y + self.row, 0
        if self.y + piece.h > self.canvas.h:
            raise ValueError(f"atlas full at {name}")
        self.canvas.paste(piece, self.x, self.y)
        # Half a texel inside, so that no neighbor bleeds in
        self.regions[name] = (self.x, self.y, piece.w, piece.h)
        self.x += piece.w
        self.row = max(self.row, piece.h)

    def uv(self, name, u, v):
        x, y, w, h = self.regions[name]
        inset = 0.02
        u = inset + (1 - 2 * inset) * u
        v = inset + (1 - 2 * inset) * v
        return ((x + u * w) / self.canvas.w, (y + v * h) / self.canvas.h)


# ---------------------------------------------------------------- geometry

LIGHT = {"top": 1.0, "front": 0.86, "left": 0.74, "right": 0.7, "back": 0.6}


class Mesh:
    def __init__(self):
        self.groups = {}
        self.props = []  # (prop resource id, (x, y, z), angle in degrees about y): the area's field props

    def prop(self, prop_id, position, angle=0):
        self.props.append((prop_id, tuple(float(v) for v in position), angle))

    def quad(self, material, corners, uvs, colors):
        group = self.groups.setdefault(material, [])
        a, b, c, d = corners
        ua, ub, uc, ud = uvs
        ca, cb, cc, cd = colors
        group.append(((a, ua, ca), (b, ub, cb), (c, uc, cc)))
        group.append(((a, ua, ca), (c, uc, cc), (d, ud, cd)))

    def count(self):
        return sum(len(group) for group in self.groups.values())


def gray(value):
    value = max(0.0, min(1.0, value))
    return (value, value, value)


class Builder:
    """Places textured boxes and shapes in a room, in game units (x east, y up, z south), with baked light."""

    def __init__(self, mesh, atlas_material, atlas):
        self.mesh = mesh
        self.material = atlas_material
        self.atlas = atlas

    def face(self, corners, piece, light, ao_bottom=0.78, repeat=(1, 1), material=None, uv_rect=None):
        """corners: top-left, bottom-left, bottom-right, top-right as seen from outside."""
        material = material or self.material
        ru, rv = repeat
        if uv_rect is None and material == self.material:
            uvs = [self.atlas.uv(piece, 0, 0), self.atlas.uv(piece, 0, 1), self.atlas.uv(piece, 1, 1),
                   self.atlas.uv(piece, 1, 0)]
        elif uv_rect is not None:
            u0, v0, u1, v1 = uv_rect
            uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
        else:
            uvs = [(0, 0), (0, rv), (ru, rv), (ru, 0)]
        top, bottom = gray(light), gray(light * ao_bottom)
        self.mesh.quad(material, corners, uvs, [top, bottom, bottom, top])

    def box(self, x0, x1, z0, z1, y0, y1, top=None, front=None, left=None, right=None, back=None, ao=0.78):
        """A box from (x0, y0, z0) to (x1, y1, z1); each face given by an atlas piece, or left out."""
        if top:
            self.face([(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)], top, LIGHT["top"], 1.0)
        if front:
            self.face([(x0, y1, z1), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1)], front, LIGHT["front"], ao)
        if left:
            self.face([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], left, LIGHT["left"], ao)
        if right:
            self.face([(x1, y1, z1), (x1, y0, z1), (x1, y0, z0), (x1, y1, z0)], right, LIGHT["right"], ao)
        if back:
            self.face([(x1, y1, z0), (x1, y0, z0), (x0, y0, z0), (x0, y1, z0)], back, LIGHT["back"], ao)

    def prism(self, cx, cz, radius, y0, y1, sides, piece, top=None, squash=1.0, ao=0.8):
        """An upright prism of `sides` faces (only those facing the camera's half), its texture wrapped around."""
        points = [(cx + radius * math.cos(2 * math.pi * (i + 0.5) / sides),
                   cz + radius * squash * math.sin(2 * math.pi * (i + 0.5) / sides)) for i in range(sides + 1)]
        for i in range(sides):
            (ax, az), (bx, bz) = points[i], points[i + 1]
            mid = 2 * math.pi * (i + 1) / sides
            facing = math.sin(mid)  # +1: toward the camera (south)
            if facing < -0.2:
                continue
            light = 0.62 + 0.3 * max(0.0, facing) + 0.08 * math.cos(mid)
            u0, u1 = i / sides, (i + 1) / sides
            uvs = [self.atlas.uv(piece, u1, 0), self.atlas.uv(piece, u1, 1), self.atlas.uv(piece, u0, 1),
                   self.atlas.uv(piece, u0, 0)]
            self.mesh.quad(self.material, [(bx, y1, bz), (bx, y0, bz), (ax, y0, az), (ax, y1, az)], uvs,
                           [gray(light), gray(light * ao), gray(light * ao), gray(light)])
        if top:
            # A fan of quads from the center (each a quad with two equal corners)
            for i in range(sides):
                (ax, az), (bx, bz) = points[i], points[i + 1]
                cu = self.atlas.uv(top, 0.5, 0.5)
                ua = self.atlas.uv(top, 0.5 + 0.5 * math.cos(2 * math.pi * (i + 0.5) / sides),
                                   0.5 + 0.5 * math.sin(2 * math.pi * (i + 0.5) / sides))
                ub = self.atlas.uv(top, 0.5 + 0.5 * math.cos(2 * math.pi * (i + 1.5) / sides),
                                   0.5 + 0.5 * math.sin(2 * math.pi * (i + 1.5) / sides))
                self.mesh.quad(self.material, [(cx, y1, cz), (ax, y1, az), (bx, y1, bz), (cx, y1, cz)],
                               [cu, ua, ub, cu], [gray(1.0)] * 4)

    def dome(self, cx, cz, radius, y0, height, sides, rings, piece, squash=1.0):
        """A half sphere (only its camera-facing half), lit from the top front."""
        for ring in range(rings):
            a0, a1 = ring / rings * math.pi / 2, (ring + 1) / rings * math.pi / 2
            r0, r1 = radius * math.cos(a0), radius * math.cos(a1)
            h0, h1 = y0 + height * math.sin(a0), y0 + height * math.sin(a1)
            for i in range(sides):
                t0, t1 = 2 * math.pi * (i + 0.5) / sides, 2 * math.pi * (i + 1.5) / sides
                mid = (t0 + t1) / 2
                if math.sin(mid) < -0.3 and ring < rings - 1:
                    continue
                p = [(cx + r1 * math.cos(t1), h1, cz + r1 * squash * math.sin(t1)),
                     (cx + r0 * math.cos(t1), h0, cz + r0 * squash * math.sin(t1)),
                     (cx + r0 * math.cos(t0), h0, cz + r0 * squash * math.sin(t0)),
                     (cx + r1 * math.cos(t0), h1, cz + r1 * squash * math.sin(t0))]
                up = math.sin((a0 + a1) / 2)
                light = 0.6 + 0.4 * up + 0.25 * max(0.0, math.sin(mid)) * (1 - up) - 0.1 * max(0.0, math.cos(mid))
                uvs = [self.atlas.uv(piece, i / sides, 1 - (ring + 1) / rings),
                       self.atlas.uv(piece, i / sides, 1 - ring / rings),
                       self.atlas.uv(piece, (i + 1) / sides, 1 - ring / rings),
                       self.atlas.uv(piece, (i + 1) / sides, 1 - (ring + 1) / rings)]
                self.mesh.quad(self.material, p, uvs, [gray(light)] * 4)

    def cross(self, cx, cz, size, y0, height, piece, light=0.95):
        """Two crossed upright planes (a plant's leaves, as Black 2 draws small plants), turned 45 degrees."""
        d = size / 2 / math.sqrt(2)
        for (ax, az), (bx, bz) in (((cx - d, cz - d), (cx + d, cz + d)), ((cx - d, cz + d), (cx + d, cz - d))):
            self.face([(ax, y0 + height, az), (ax, y0, az), (bx, y0, bz), (bx, y0 + height, bz)], piece, light, 0.75)

    def billboard(self, cx, cz, width, y0, height, piece, light=0.95):
        """A plane facing the camera (south), standing."""
        self.face([(cx - width / 2, y0 + height, cz), (cx - width / 2, y0, cz), (cx + width / 2, y0, cz),
                   (cx + width / 2, y0 + height, cz)], piece, light, 0.85)


# ---------------------------------------------------------------- GLB

MATERIAL_ALPHA = {}  # material name -> opacity (0 to 1) for translucent materials, such as ground shadows
# material name -> polygon ID (0 to 63). The GPU never blends a translucent pixel over one that a translucent polygon of
# the same ID drew, and sorts translucent polygons by their height on the screen: two overlapping translucent layers of
# one ID (the forest's shade and a tree's shadow) show whichever comes first, which changes as the camera moves, so
# the ground flickers. Each layer takes its own ID; they then darken each other the same in any order.
MATERIAL_POLYGON_ID = {}


def write_glb(path, name, mesh, materials, textures):
    """materials: name -> image file name (in textures, a folder relative to the GLB's packer); a material named in
    MATERIAL_ALPHA is drawn translucent."""
    names = sorted(mesh.groups)
    doc = {"asset": {"version": "2.0", "generator": "Endless Emerald kit3d.py"},
           "extensionsUsed": ["KHR_materials_unlit"], "scene": 0,
           "scenes": [{"name": name, "nodes": [0]}], "nodes": [{"name": name, "mesh": 0}],
           "meshes": [{"name": name, "primitives": []}],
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
        pbr = {"baseColorTexture": {"index": index}, "metallicFactor": 0}
        if material_name in MATERIAL_ALPHA:
            pbr["baseColorFactor"] = [1, 1, 1, MATERIAL_ALPHA[material_name]]
        doc["materials"].append({"name": material_name, "pbrMetallicRoughness": pbr, "doubleSided": True,
                                 "extensions": {"KHR_materials_unlit": {}}})
        if material_name in MATERIAL_POLYGON_ID:
            doc["materials"][-1]["extras"] = {"polygon_id": MATERIAL_POLYGON_ID[material_name]}
        doc["textures"].append({"source": index, "sampler": 0})
        doc["images"].append({"uri": textures + materials[material_name]})
        positions, uvs, colors = [], [], []
        for triangle in mesh.groups[material_name]:
            for position, uv, color in triangle:
                positions.append(tuple(float(v) for v in position))
                uvs.append(tuple(float(v) for v in uv))
                colors.append(tuple(max(0, min(255, round(c * 255))) for c in color))
        count = len(positions)
        doc["meshes"][0]["primitives"].append({
            "attributes": {"POSITION": accessor(positions, "VEC3", 5126),
                           "TEXCOORD_0": accessor(uvs, "VEC2", 5126),
                           "COLOR_0": accessor(colors, "VEC3", 5121, True)},
            "indices": accessor(list(range(count)), "SCALAR", 5125, target=34963),
            "material": index, "mode": 4})
    # Field props as nodes at the scene's root (map_model_data.py's bw2_prop_NNNN_id_RRRRR)
    for index, (prop_id, position, angle) in enumerate(getattr(mesh, "props", [])):
        half = math.radians(angle) / 2
        doc["nodes"].append({"name": f"bw2_prop_{index:04d}_id_{prop_id:05d}", "translation": list(position),
                             "rotation": [0, math.sin(half), 0, math.cos(half)]})
        doc["scenes"][0]["nodes"].append(len(doc["nodes"]) - 1)
    doc["buffers"][0]["byteLength"] = len(binary)
    encoded = json.dumps(doc, indent=1).encode()
    encoded += b" " * (-len(encoded) % 4)
    Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(encoded) + len(binary))
                           + struct.pack("<I4s", len(encoded), b"JSON") + encoded
                           + struct.pack("<I4s", len(binary), b"BIN\0") + bytes(binary))
