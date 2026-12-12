#!/usr/bin/env python3
"""Endless Emerald: run the ROM headless and save screenshots, to check changes without a person playing.

    pip install --break-system-packages py-desmume
    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python3 tools/endless/emu_shot.py build/pokeblack2_us.nds 1500 2800

Presses A every 40 frames from frame 1200 (through the intro and the start of a new game) and saves s_<frame>.png
at each frame given. About 3,000 frames reach the professor's first lines.
"""
import sys

from desmume.controls import Keys, keymask
from desmume.emulator import DeSmuME

rom = sys.argv[1]
shots = [int(x) for x in sys.argv[2:]]
emu = DeSmuME()
emu.open(rom)
emu.volume_set(0)
for f in range(max(shots) + 1):
    if f >= 1200 and f % 40 == 0:
        emu.input.keypad_add_key(keymask(Keys.KEY_A))
    if f >= 1200 and f % 40 == 6:
        emu.input.keypad_rm_key(keymask(Keys.KEY_A))
    emu.cycle(with_joystick=False)
    if f in shots:
        emu.screenshot().save(f"s_{f}.png")
