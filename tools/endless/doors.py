#!/usr/bin/env python3
"""Endless Emerald: the doors of Hoenn's buildings, as field props that open (no more walking through a painted door).

    python3 tools/endless/doors.py

Black 2 opens a door with a field prop of the area's bundle that stands at the warp (event_entrance_effect.c finds
it near the player and plays its animation 0 to open, 1 to close). Hoenn's outdoors take Aspertia's bundle, so two of
its door props are refitted and repainted here, keeping their skeletons and Black 2's opening animations:

- door01 (resource 101), the houses' front door, swinging on its right edge: 20 units wide like the openings of
  outdoor3d.py's houses, raised to fill them; painted as Emerald's wooden door (frosted window, two panels, knob);
- door_pc (resource 93), two sliding leaves: flattened (Black 2's follow a round front) to the 26-unit openings of the
  lab, the Pokémon Center and the Mart, and painted as clear glass leaves in a grey metal frame.

outdoor3d.py places them (DOOR_PROP and GLASS_PROP). The textures keep their Nitro formats: 16 colors each.
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "res/field/props/exterior/models/aspertia_city"
TEXTURES = ROOT / "res/field/props/exterior/textures/aspertia_city"


def hexc(value):
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def edit_positions(path, change):
    """Rewrites the POSITION accessor of a GLB's first primitive in place: change(array of (n, 3)) -> array."""
    data = bytearray(path.read_bytes())
    length = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + length])
    binary_start = 20 + length + 8
    accessor = doc["accessors"][doc["meshes"][0]["primitives"][0]["attributes"]["POSITION"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    offset = binary_start + view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    count = accessor["count"]
    positions = np.frombuffer(bytes(data[offset:offset + 12 * count]), dtype="<f4").reshape(count, 3).copy()
    positions = change(positions).astype("<f4")
    data[offset:offset + 12 * count] = positions.tobytes()
    # The accessor's bounds, which the JSON keeps at the same length (padded with spaces)
    accessor["min"] = [float(v) for v in positions.min(axis=0)]
    accessor["max"] = [float(v) for v in positions.max(axis=0)]
    encoded = json.dumps(doc, separators=(",", ":")).encode()
    if len(encoded) > length:
        raise SystemExit(f"{path}: the GLB's JSON grew")
    data[20:20 + length] = encoded + b" " * (length - len(encoded))
    path.write_bytes(bytes(data))


def original(path):
    """The GLB as extracted (its data.json's hash), so that running this again starts from Black 2's geometry."""
    import hashlib
    import subprocess
    expected = json.loads((path.parent / "data.json").read_text())["glb_sha256"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        blob = subprocess.run(["git", "log", "--format=%H", "--", str(path.relative_to(ROOT))], cwd=ROOT,
                              capture_output=True, text=True).stdout.split()
        for commit in blob:
            old = subprocess.run(["git", "show", f"{commit}:{path.relative_to(ROOT)}"], cwd=ROOT,
                                 capture_output=True).stdout
            if hashlib.sha256(old).hexdigest() == expected:
                path.write_bytes(old)
                return
        raise SystemExit(f"{path}: no original GLB found")


def house_door():
    path = BUNDLE / "door01/model.glb"
    original(path)

    def change(p):
        # 3.12..30.10 high: now 1.1..31.9 (Nitro's vertex range ends at 32), which the prop's +4 puts from the
        # opening's sill (5) to behind its lintel
        p[:, 1] = np.where(p[:, 1] > 20, 31.9, 1.1)
        return p
    edit_positions(path, change)
    # The door's face: u 0..0.72 (23 texels) of a 32x32 texture, the edges sampling (22, 10..13)
    wood, dark, light = hexc("b07840"), hexc("6e4622"), hexc("c8945a")
    shade = hexc("946232")
    image = np.zeros((32, 32, 3), np.uint8)
    image[:, :] = dark
    w = 23
    image[:, 0:w] = dark
    image[1:32, 1:w - 1] = wood
    image[1, 1:w - 1] = light
    # The frosted window in the upper part, split by a mullion
    image[3:12, 4:w - 4] = dark
    for y in range(4, 11):
        t = round((y - 4) / 6 * 2) / 2
        image[y, 5:w - 5] = [round(a + (b - a) * t) for a, b in zip(hexc("e8f4f8"), hexc("98c4d8"))]
    image[4:11, w // 2] = shade
    # Two raised panels
    for y0, h in ((14, 7), (23, 7)):
        image[y0:y0 + h, 4:w - 4] = shade
        image[y0, 4:w - 4] = light
        image[y0:y0 + h, 4] = light
        image[y0 + h - 1, 4:w - 4] = dark
    # The knob on the free (left) edge
    image[19:21, 2:4] = hexc("f8d870")
    image[19, 2] = hexc("fff4c0")
    image[:, w:] = wood
    Image.fromarray(image, "RGB").convert("RGBA").save(TEXTURES / "r34_door1.png")


def glass_doors():
    path = BUNDLE / "door_pc/model.glb"
    original(path)

    def change(p):
        # Each leaf from the middle (x 0) to its side (|x| 13.22), now flat at z 1.5; height 31 (7..38 with the
        # prop's +6: 1..31.9 here, Nitro's vertex range ending at 32) instead of 2.92..29.77
        p[:, 0] = np.sign(p[:, 0]) * np.minimum(np.abs(p[:, 0]), 13.22) * (13.0 / 13.22)
        p[:, 2] = 1.5
        p[:, 1] = np.where(p[:, 1] > 15, 31.9, 1.0)
        return p
    edit_positions(path, change)
    # One leaf, 16x32: u 0.1..1 across it (the middle at u 1), the frame's edge at u 1..1.02
    frame, dark = hexc("8890a0"), hexc("5c6270")
    image = np.zeros((32, 16, 3), np.uint8)
    image[:, :] = frame
    for y in range(2, 30):
        t = round((y - 2) / 27 * 4) / 4
        image[y, 3:15] = [round(a + (b - a) * t) for a, b in zip(hexc("c8ecfc"), hexc("4c94d0"))]
    # Sky reflections across the glass, two soft diagonals
    for k in range(12):
        for d in (0, 1):
            y = 6 + int(k * 1.3) + d
            if 2 <= y < 30:
                image[y, 3 + k] = hexc("e8f8ff")
            y2 = 17 + int(k * 1.3) + d
            if 2 <= y2 < 30 and k % 2 == 0:
                image[y2, 3 + k] = hexc("b8e0f8")
    image[0:2, :] = dark
    image[30:32, :] = dark
    image[:, 15] = dark
    # A handle bar on the leaf's middle edge
    image[12:20, 13] = hexc("d8dce4")
    Image.fromarray(image, "RGB").convert("RGBA").save(TEXTURES / "door_pc.png")


def main():
    house_door()
    glass_doors()
    for name in ("r34_door1", "door_pc"):
        colors = len(set(map(tuple, np.asarray(Image.open(TEXTURES / f"{name}.png").convert("RGB")).reshape(-1, 3))))
        if colors > 16:
            raise SystemExit(f"{name}: {colors} colors, more than 16")


if __name__ == "__main__":
    sys.exit(main())
