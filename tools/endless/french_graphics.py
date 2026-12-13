#!/usr/bin/env python3
"""Endless Emerald: the menus' graphics that carry words (FIGHT!, BAG, RUN, HP, Lv...) from the French Black 2.

    python3 tools/endless/french_graphics.py US_ROM FR_ROM

The decompilation's graphics come from the US ROM, so the battle's touch screen, the summary, the bag and the other
menus show English words while the game's text is French. For each graphics archive of res/graphics/, every member
that differs between the two ROMs is written from the French one, in the archive's format (graphics_archive.py's
member_file). Members that our own tools have changed since the decompilation's base (KEEP lists them, and the git
diff finds them) are left as they are and listed, to be redone from the French member by their tool.
"""
import subprocess
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools/data"))
from tools.data.graphics_archive import archive_directories, archive_ids, archive_path, member_file, unpack  # noqa: E402
from tools.data.narc import read_narc  # noqa: E402

BASE = "6c0346f42"


def main():
    us = ndspy.rom.NintendoDSRom.fromFile(sys.argv[1])
    fr = ndspy.rom.NintendoDSRom.fromFile(sys.argv[2])
    ids = archive_ids()
    changed = set(subprocess.run(["git", "diff", "--name-only", BASE, "--", "res/graphics"], cwd=ROOT,
                                 capture_output=True, text=True, check=True).stdout.split())
    written, kept = 0, []
    for directory in archive_directories():
        if directory.parent.name != "graphics":
            continue
        arcid = "ARCID_" + directory.name.upper()
        if arcid not in ids:
            continue
        path = archive_path(ids[arcid])
        english = [unpack(bytes(blob)) for blob in read_narc(us.getFileByName(path))]
        french = [unpack(bytes(blob)) for blob in read_narc(fr.getFileByName(path))]
        members = [data for data, _ in french]
        digits = max(2, len(str(len(english) - 1)))
        for index, ((old, _), (new, _)) in enumerate(zip(english, french)):
            if old == new:
                continue
            name = f"{index:0{digits}d}"
            targets = [p for p in directory.glob(name + ".*")]
            if len(targets) != 1:
                kept.append(f"{directory.name}/{name} (not one file: {[t.name for t in targets]})")
                continue
            target = targets[0]
            if str(target.relative_to(ROOT)) in changed:
                kept.append(str(target.relative_to(ROOT)))
                continue
            file_name, content = member_file(name, new, members, index)
            if file_name != target.name:
                kept.append(f"{target.relative_to(ROOT)} (French member is {file_name})")
                continue
            target.write_bytes(content)
            written += 1
    print(f"french graphics: {written} members written")
    for line in kept:
        print("  kept:", line)


if __name__ == "__main__":
    main()
