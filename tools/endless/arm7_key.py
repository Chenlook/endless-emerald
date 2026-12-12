#!/usr/bin/env python3
"""Endless Emerald: writes orig/arm7_key.bin, a stand-in ARM7 BIOS that holds only the Blowfish key table at 0x30.

dsd needs it to encrypt the ARM9 secure area and compute its DSi digests again, which changes as soon as an overlay's
code changes (ARM9 main holds the overlays' digests, so its compressed size moves). The key table comes from
DeSmuME's source (GPL), fetched from GitHub. Run configure.py again afterwards.

    python3 tools/endless/arm7_key.py
"""
import re
import urllib.request
from pathlib import Path

URL = "https://raw.githubusercontent.com/TASEmulators/desmume/master/desmume/src/utils/decrypt/decrypt.cpp"


def main():
    source = urllib.request.urlopen(URL).read().decode()
    start = source.index("arm7_key[] =")
    body = source[source.index("{", start) + 1 : source.index("};", start)]
    key = bytes(int(b, 16) for b in re.findall(r"0x([0-9A-Fa-f]{2})", body))
    assert len(key) == 4 * (1024 + 18), len(key)
    bios = bytearray(0x4000)
    bios[0x30 : 0x30 + len(key)] = key
    Path("orig").mkdir(exist_ok=True)
    Path("orig/arm7_key.bin").write_bytes(bios)
    print("wrote orig/arm7_key.bin")


if __name__ == "__main__":
    main()
