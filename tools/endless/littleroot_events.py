#!/usr/bin/env python3
"""Endless Emerald: moves Aspertia City's events (res/field/events/aspertia_city.json) to Littleroot Town's layout
that littleroot.py generates, and its fly point (res/field/zones/aspertia_city.json).

    python3 tools/endless/littleroot_events.py

The town grid tile (X, Z) of littleroot.py is the overworld tile (32 + X, 704 + Z). The houses lead to Aspertia's
interiors: the player's house to ZONE_ASPERTIA_CITY_2 (the player's house of Black 2), the rival's house to
ZONE_ASPERTIA_CITY_5 and the lab to ZONE_NUVEMA_TOWN_LAB (Juniper's lab), keeping each warp's index, which the interiors' exits name.
The events Littleroot has no place for (the other warps, Aspertia's story NPCs and triggers, hidden items) are moved
into the forest, where the player can't reach them; the story will be rewritten for Hoenn later.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVENTS = ROOT / "res/field/events/aspertia_city.json"
ZONE = ROOT / "res/field/zones/aspertia_city.json"
BASE_X, BASE_Z = 32, 704

# littleroot.py's grid tiles
PLAYER_DOOR, RIVAL_DOOR, LAB_DOOR = (11, 16), (20, 16), (13, 24)
TOWN_SIGN, LAB_SIGN, PLAYER_MAILBOX, RIVAL_MAILBOX = (21, 21), (12, 25), (13, 16), (18, 16)
# Emerald's NPCs: the twin (16, 10), the fat man (12, 13), the boy (14, 17), plus the town's offset (6, 8)
TWIN, FAT_MAN, BOY = (22, 18), (18, 21), (20, 25)


def hidden():
    """Yields forest tiles of the south chunk, which no one can reach."""
    for z in range(40, 62, 2):
        for x in range(2, 30, 2):
            yield x, z


def main():
    spots = hidden()
    events = json.loads(EVENTS.read_text())

    def tile(grid, place, x="x", z="z"):
        grid[x], grid[z] = BASE_X + place[0], BASE_Z + place[1]

    warps = {"ZONE_ASPERTIA_CITY_2": PLAYER_DOOR, "ZONE_ASPERTIA_CITY_5": RIVAL_DOOR,
             "ZONE_ASPERTIA_CITY_3": LAB_DOOR, "ZONE_NUVEMA_TOWN_LAB": LAB_DOOR}
    for warp in events["warps"]:
        # Birch's lab is Juniper's lab of Nuvema Town, a real lab, instead of Aspertia's house
        if warp["zone"] == "ZONE_ASPERTIA_CITY_3":
            warp.update({"zone": "ZONE_NUVEMA_TOWN_LAB", "warp": 0})
        place = warps.get(warp["zone"]) or next(spots)
        warp["grid"]["x"] = (BASE_X + place[0]) * 16 + 8
        warp["grid"]["z"] = (BASE_Z + place[1]) * 16 + 8
        warp["grid"]["y"] = 16
        warp["grid"]["width"] = warp["grid"]["height"] = 1
    signs = {"AspertiaCity_Sign_AspertiaCity": [TOWN_SIGN], "AspertiaCity_Sign_House": [PLAYER_MAILBOX],
             "AspertiaCity_Sign_AspertiaCityOutlook": [RIVAL_MAILBOX],
             "AspertiaCity_Sign_TrainersSchoolGym": [LAB_SIGN]}
    for event in events["bg_events"]:
        places = signs.get(event["script"])
        tile(event["grid"], places.pop() if places else next(spots), "x", "y")
        event["grid"]["z"] = 16
    npcs = {9: FAT_MAN, 10: TWIN, 12: BOY}
    for npc in events["npcs"]:
        tile(npc["grid"], npcs.get(npc["id"]) or next(spots))
        npc["grid"]["y"] = 16 << 12
    for trigger in events["triggers"]:
        tile(trigger["grid"], next(spots))
        trigger["grid"]["y"] = 16
        trigger["grid"]["width"] = trigger["grid"]["height"] = 1
    EVENTS.write_text(json.dumps(events, indent=4, ensure_ascii=False) + "\n")

    zone = json.loads(ZONE.read_text())
    zone["fly"] = {"x": BASE_X + 16, "y": 0, "z": BASE_Z + 18}
    ZONE.write_text(json.dumps(zone, indent=4, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
