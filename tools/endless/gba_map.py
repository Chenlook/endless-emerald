#!/usr/bin/env python3
"""Endless Emerald: draws an Emerald map from pokeemerald's data, as the GBA shows it.

    python3 tools/endless/gba_map.py POKEEMERALD_DIR LAYOUT_NAME OUT.png

A layout (data/layouts/layouts.json) is a grid of 16x16 metatiles; each metatile is 8 tiles of 8x8 pixels (4 for the
bottom layer, 4 for the top one), from the primary tileset (tiles and metatiles below 512, palettes 0-5) or the
secondary one. render() returns the picture and, for each metatile, its collision (bits 10-11 of the map's value) and
its behavior (MB_*, the low byte of the metatile's attributes), which the interior and town generators use.
"""
import json
import struct
import sys
from pathlib import Path

from PIL import Image

PRIMARY_TILES = 512
PRIMARY_METATILES = 512
PRIMARY_PALETTES = 6


def tileset_dir(pokeemerald: Path, symbol: str) -> Path:
    """gTileset_Building -> data/tilesets/primary/building (the headers' INCBIN paths)."""
    headers = (pokeemerald / "src/data/tilesets/headers.h").read_text()
    block = headers[headers.index(f"const struct Tileset {symbol} ="):]
    metatiles = block[block.index(".metatiles = ") + 13:block.index(",", block.index(".metatiles = "))].strip()
    source = (pokeemerald / "src/data/tilesets/metatiles.h").read_text()
    line = next(line for line in source.splitlines() if f" {metatiles}[]" in line)
    return pokeemerald / Path(line.split('"')[1]).parent


def palettes(path: Path) -> list:
    result = []
    for number in range(16):
        lines = (path / "palettes" / f"{number:02d}.pal").read_text().split("\n")[3:19]
        result.append([tuple(int(value) for value in line.split()) for line in lines])
    return result


def tiles(path: Path) -> list:
    image = Image.open(path / "tiles.png")
    pixels = image.load()
    width, height = image.size
    return [[[pixels[x * 8 + i, y * 8 + j] for i in range(8)] for j in range(8)]
            for y in range(height // 8) for x in range(width // 8)]


def layout(pokeemerald: Path, name: str) -> dict:
    layouts = json.loads((pokeemerald / "data/layouts/layouts.json").read_text())["layouts"]
    return next(entry for entry in layouts if entry.get("name") == name)


def render(pokeemerald: Path, name: str):
    entry = layout(pokeemerald, name)
    width, height = entry["width"], entry["height"]
    data = (pokeemerald / entry["blockdata_filepath"]).read_bytes()
    values = struct.unpack(f"<{width * height}H", data)
    primary, secondary = (tileset_dir(pokeemerald, entry[key]) for key in ("primary_tileset", "secondary_tileset"))
    colors = palettes(primary)[:PRIMARY_PALETTES] + palettes(secondary)[PRIMARY_PALETTES:]
    all_tiles = tiles(primary)
    all_tiles += [[[0] * 8 for _ in range(8)]] * (PRIMARY_TILES - len(all_tiles)) + tiles(secondary)
    metatiles, attributes = [], []
    for path in (primary, secondary):
        raw = (path / "metatiles.bin").read_bytes()
        found = [struct.unpack_from("<8H", raw, offset) for offset in range(0, len(raw), 16)]
        attrs = list(struct.unpack(f"<{len(raw) // 16}H", (path / "metatile_attributes.bin").read_bytes()))
        if path == primary:
            found += [(0,) * 8] * (PRIMARY_METATILES - len(found))
            attrs += [0] * (PRIMARY_METATILES - len(attrs))
        metatiles += found
        attributes += attrs
    background = colors[0][0]
    image = Image.new("RGBA", (width * 16, height * 16), background + (255,))
    pixels = image.load()
    cells = {}
    for y in range(height):
        for x in range(width):
            value = values[y * width + x]
            metatile = value & 0x3ff
            cells[x, y] = {"metatile": metatile, "collision": value >> 10 & 3, "elevation": value >> 12,
                           "behavior": attributes[metatile] & 0xff, "layer": attributes[metatile] >> 12}
            for layer in (0, 1):
                for index in range(4):
                    entry_value = metatiles[metatile][layer * 4 + index]
                    tile = all_tiles[entry_value & 0x3ff] if (entry_value & 0x3ff) < len(all_tiles) else None
                    if tile is None:
                        continue
                    flip_x, flip_y, palette = entry_value >> 10 & 1, entry_value >> 11 & 1, entry_value >> 12
                    ox, oy = x * 16 + (index & 1) * 8, y * 16 + (index >> 1) * 8
                    for j in range(8):
                        for i in range(8):
                            color = tile[7 - j if flip_y else j][7 - i if flip_x else i]
                            if color:
                                pixels[ox + i, oy + j] = colors[palette][color] + (255,)
    return image, cells, width, height


if __name__ == "__main__":
    picture, _, _, _ = render(Path(sys.argv[1]), sys.argv[2])
    picture.save(sys.argv[3])
