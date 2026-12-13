#!/usr/bin/env python3
"""Endless Emerald: Hoenn's lighting, bright and colorful like Emerald's, the same at every hour and season.

    python3 tools/endless/hoenn_lights.py

Black 2's outdoor lighting (FIELD_LIGHTS_AREA_0 and the seasons' sets) follows the clock, with dark blue evenings and
nights; Emerald has no day and night outdoors. This writes res/lighting/field/hoenn.json, whose periods are all
Black 2's midday (AREA_0's brightest period), lifted toward white and warmed, adds FIELD_LIGHTS_HOENN to
generated/field_lights.txt, and gives it to Aspertia's areas (every season), which Littleroot, Route 101 and Oldale
use (route101.py, oldale.py).
"""
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIGHTS = ROOT / "res/lighting/field"
LIST = ROOT / "generated/field_lights.txt"
AREAS = [ROOT / f"res/field/areas/aspertia_city{suffix}.json" for suffix in ("", "_summer", "_autumn", "_winter")]


def rgb(red, green, blue):
    return {"red": red, "green": green, "blue": blue}


def main():
    source = json.loads((LIGHTS / "area_0.json").read_text())
    midday = copy.deepcopy(source["periods"][7])
    # The sun: warm white, nearly full; the other lights as midday's
    midday["lights"][0]["color"] = rgb(29, 28, 26)
    midday["diffuse"] = rgb(18, 18, 18)
    midday["ambient"] = rgb(14, 14, 14)
    midday["specular"] = rgb(16, 16, 16)
    midday["emission"] = rgb(4, 4, 4)
    midday["fog"] = rgb(26, 29, 31)
    midday["clear"] = rgb(26, 29, 31)
    periods = []
    for period in source["periods"]:
        entry = copy.deepcopy(midday)
        entry["end"] = period["end"]
        periods.append(entry)
    (LIGHTS / "hoenn.json").write_text(json.dumps({"$schema": source["$schema"], "periods": periods}, indent=4) + "\n")
    names = LIST.read_text().splitlines()
    if "FIELD_LIGHTS_HOENN" not in names:
        LIST.write_text("\n".join(names + ["FIELD_LIGHTS_HOENN"]) + "\n")
    for path in AREAS:
        area = json.loads(path.read_text())
        area["lights"] = "FIELD_LIGHTS_HOENN"
        path.write_text(json.dumps(area, indent=4, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
