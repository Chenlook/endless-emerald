#!/usr/bin/env python3
"""Endless Emerald: takes Hoenn's overworld sprites from Boundless Black 2 instead of drawing them again.

    python3 tools/endless/boundless_sprites.py BOUNDLESS_ROM

Boundless Black 2 (a Black 2 hack, French patch in the project's files) adds 643 object codes after Black 2's 3D
models (codes 8203 to 8845 of its a/0/4/7): walking Pokémon of generations 6 to 9 and people of every region. This
copies the ones listed in SPRITES as new object codes of ours, after OBJ_CODE_MODEL_C15_OBJ_BRONZE (0x200a): their
record (as res/field/actors/<name>/data.json) and their sprite (sprite.png, sprite.pal). GetIndexOfObjID
(src/system/save_data/save_data_field_actor.c) reads the codes from 0x200b to 0x2100 after the models. A zone shows
one only if its NPC cache (res/field/actors/npc_caches/<zone>.json) lists it.

Black 2 already has every walking Pokémon of generations 1 to 5 (OBJ_CODE_POKEMON_*, Zigzagoon included), and
Boundless leaves them as they are, so those are the game's.

Then sprite_edits.py and birch_sprite.py turn them into Emerald's characters: run the three in that order.
"""
import json
import struct
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools/data"))
from tools.data.datajson import write  # noqa: E402
from tools.data.field_actor_data import RECORD, record_json, sprite_frames  # noqa: E402
from tools.data.narc import read_narc  # noqa: E402
from tools.data.nitro_2d import write_indexed_png, write_palette  # noqa: E402

# Our object code: Boundless's code (the sprite's record in its table)
SPRITES = {
    "OBJ_CODE_BRENDAN": 8359,  # Brendan (Brice), Omega Ruby and Alpha Sapphire's outfit
    "OBJ_CODE_MAY": 8360,  # May (Flora)
    "OBJ_CODE_BIRCH": 8404,  # Professor Birch (Seko), redrawn after Emerald's artwork by birch_sprite.py
    "OBJ_CODE_LAB_AIDE": 8404,  # Birch's aide: Omega Ruby's Birch (glasses, lab coat), recolored by sprite_edits.py
    "OBJ_CODE_MOM": 8409,
    # The rival's mother (Emerald's WOMAN_4 in the rival's house): a woman with curly brown hair, recolored by
    # sprite_edits.py
    "OBJ_CODE_RIVAL_MOM": 8644,
    # Emerald's townsfolk, each on the Boundless person closest to Emerald's sprite, recolored by sprite_edits.py:
    # Littleroot's twin girl, fat man and boy, Route 101's youngster, Oldale's girl and maniac
    "OBJ_CODE_HOENN_TWIN": 8708,
    "OBJ_CODE_HOENN_FAT_MAN": 8651,
    "OBJ_CODE_HOENN_BOY": 8686,
    "OBJ_CODE_HOENN_YOUNGSTER": 8646,
    "OBJ_CODE_HOENN_GIRL": 8720,
    "OBJ_CODE_HOENN_MANIAC": 8694,
    # Oldale's Mart employee: a young man with brown hair (Boundless 8706), in the Mart's blue by sprite_edits.py
    "OBJ_CODE_HOENN_MART_EMPLOYEE": 8706,  # Mom (Black 2's is replaced): a woman with long brown hair, recolored by sprite_edits.py
}
# The player's walking sprites (OBJ_CODE_HERO, OBJ_CODE_HEROINE: 12 walking frames, then 12 running ones), from the
# same sprites: Boundless's have only the walking frames, which stand for the running ones too. The other sprites of
# the player (bike, surf, ...) stay Black 2's
PLAYER = {"hero": 8359, "heroine": 8360}
LIST = ROOT / "generated/obj_codes.txt"
AFTER = "OBJ_CODE_MODEL_C15_OBJ_BRONZE"


def main():
    rom = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    table = read_narc(rom.getFileByName("a/0/4/7"))[0]
    graphics = read_narc(rom.getFileByName("a/0/4/8"))
    count = struct.unpack_from("<I", table, 0)[0]
    records = {record[0]: record for record in (RECORD.unpack_from(table, 4 + RECORD.size * i) for i in range(count))}
    for code, source in SPRITES.items():
        record = records[source]
        assert record[1] == 1, f"{source} isn't a sprite"
        path = ROOT / "res/field/actors" / code.removeprefix("OBJ_CODE_").lower()
        path.mkdir(parents=True, exist_ok=True)
        width, height, pixels, colors = sprite_frames(graphics[record[15]])
        (path / "sprite.png").write_bytes(write_indexed_png(width, height, pixels, colors))
        (path / "sprite.pal").write_text(write_palette(colors))
        write(path / "data.json", record_json(record, None))
    for name, source in PLAYER.items():
        width, height, pixels, colors = sprite_frames(graphics[records[source][15]])
        assert width == 12 * height, (name, width, height)
        rows = [pixels[y * width:(y + 1) * width] for y in range(height)]
        doubled = b"".join(row + row for row in rows)
        path = ROOT / "res/field/actors" / name
        (path / "sprite.png").write_bytes(write_indexed_png(2 * width, height, doubled, colors))
        (path / "sprite.pal").write_text(write_palette(colors))
    lines = LIST.read_text().splitlines()
    new = [code for code in SPRITES if code not in lines]
    index = lines.index(AFTER) + 1
    while index < len(lines) and lines[index].startswith("OBJ_CODE_") and lines[index] in SPRITES:
        index += 1
    LIST.write_text("\n".join(lines[:index] + new + lines[index:]) + "\n")
    print(f"{len(SPRITES)} sprites, {len(new)} new codes")


if __name__ == "__main__":
    main()
