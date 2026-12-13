#!/usr/bin/env python3
"""Endless Emerald: drives the ROM headless with a small input script, for tests without a person playing.

    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python3 tools/endless/emu_run.py ROM "COMMANDS"

Commands, separated by ';':
    load FILE          load a savestate          save FILE     write a savestate
    wait N             run N frames              shot NAME     save NAME.png (both screens)
    press KEY [N] [G]  press KEY N times (default 1), G frames apart (default 30)
    hold KEY N         hold KEY for N frames
    keydown KEY        keep KEY held until keyup KEY (to press another key meanwhile)
    peek ADDR          print the u16 at ADDR (hex)
    bgs                print the scroll of the 8 BGs (sBGSystem, from build/b2_us/arm9.o.xMAP)
    pos                print the player's tile
    touch X Y          tap the touch screen at (X, Y)
    goto X Z           walk toward tile (X, Z), x first then z, until there or blocked
    film PREFIX N STEP [KEY]  N captures STEP frames apart, KEY held meanwhile (frame by frame checks)
KEY is one of a b x y l r start select up down left right.
"""
import sys

from desmume.controls import Keys, keymask
from desmume.emulator import DeSmuME

PLAYER_X, PLAYER_Z = 0x02143C66, 0x02143C6E  # the player's tile, u16

KEYS = {"a": Keys.KEY_A, "b": Keys.KEY_B, "x": Keys.KEY_X, "y": Keys.KEY_Y, "l": Keys.KEY_L, "r": Keys.KEY_R,
        "start": Keys.KEY_START, "select": Keys.KEY_SELECT, "up": Keys.KEY_UP, "down": Keys.KEY_DOWN,
        "left": Keys.KEY_LEFT, "right": Keys.KEY_RIGHT}


def main():
    emu = DeSmuME()
    emu.open(sys.argv[1])
    emu.volume_set(0)

    def run(frames):
        for _ in range(frames):
            emu.cycle(with_joystick=False)

    def position():
        # Reads (0, 0) for a few frames while a map name banner opens: wait for the real tile
        for _ in range(120):
            tile = emu.memory.unsigned.read_short(PLAYER_X), emu.memory.unsigned.read_short(PLAYER_Z)
            if tile != (0, 0):
                return tile
            run(1)
        return tile

    for command in filter(None, (part.strip() for part in sys.argv[2].split(";"))):
        word, *args = command.split()
        if word == "load":
            emu.savestate.load_file(args[0])
        elif word == "save":
            emu.savestate.save_file(args[0])
        elif word == "wait":
            run(int(args[0]))
        elif word == "shot":
            emu.screenshot().save(f"{args[0]}.png")
        elif word == "press":
            count = int(args[1]) if len(args) > 1 else 1
            gap = int(args[2]) if len(args) > 2 else 30
            for _ in range(count):
                emu.input.keypad_add_key(keymask(KEYS[args[0]]))
                run(6)
                emu.input.keypad_rm_key(keymask(KEYS[args[0]]))
                run(gap - 6)
        elif word == "hold":
            emu.input.keypad_add_key(keymask(KEYS[args[0]]))
            run(int(args[1]))
            emu.input.keypad_rm_key(keymask(KEYS[args[0]]))
        elif word == "touch":
            emu.input.touch_set_pos(int(args[0]), int(args[1]))
            run(8)
            emu.input.touch_release()
            run(4)
        elif word == "keydown":
            emu.input.keypad_add_key(keymask(KEYS[args[0]]))
        elif word == "keyup":
            emu.input.keypad_rm_key(keymask(KEYS[args[0]]))
        elif word == "goto":
            # Walks step by step toward the tile (x, z), the x axis first, then z; stops when blocked
            target = int(args[0]), int(args[1])
            stuck = 0
            for _ in range(200):
                x, z = position()
                if (x, z) == target:
                    break
                if x != target[0]:
                    key = "right" if target[0] > x else "left"
                else:
                    key = "down" if target[1] > z else "up"
                emu.input.keypad_add_key(keymask(KEYS[key]))
                run(16)
                emu.input.keypad_rm_key(keymask(KEYS[key]))
                run(4)
                if position() == (x, z):
                    run(12)
                    if position() == (x, z):
                        # The first press may only turn the player: give up after two presses in vain
                        stuck += 1
                        if stuck >= 2:
                            break
                        continue
                stuck = 0
            print("at", *position())
        elif word == "film":
            # film PREFIX N STEP [KEY]: N captures STEP frames apart (KEY held meanwhile), PREFIX_000.png...
            key = args[3] if len(args) > 3 else None
            if key:
                emu.input.keypad_add_key(keymask(KEYS[key]))
            for i in range(int(args[1])):
                run(int(args[2]))
                emu.screenshot().save(f"{args[0]}_{i:03d}.png")
            if key:
                emu.input.keypad_rm_key(keymask(KEYS[key]))
        elif word == "pos":
            print("at", *position())
        elif word == "dumppal":
            # dumppal ADDR: 16 colors (RGB555) at ADDR, as r g b
            base = int(args[0], 16)
            values = [emu.memory.unsigned.read_short(base + 2 * i) for i in range(16)]
            print(" ".join(f"{(v & 31) * 8},{(v >> 5 & 31) * 8},{(v >> 10 & 31) * 8}" for v in values))
        elif word == "bgs":
            # The BG system's scroll of each BG (sBGSystem in graphics_bg_system.c, 44-byte BGs from offset 8)
            base = emu.memory.unsigned.read_long(0x0214190C)
            def signed(v):
                return v - (1 << 32) if v >= 1 << 31 else v
            print("bgs", [(signed(emu.memory.unsigned.read_long(base + 8 + 44 * i + 12)),
                           signed(emu.memory.unsigned.read_long(base + 8 + 44 * i + 16))) for i in range(8)])
        elif word == "dumpbg":
            # Writes BG N's screen buffer (sBGSystem's copy) to FILE
            base = emu.memory.unsigned.read_long(0x0214190C)
            bg = base + 8 + 44 * int(args[0])
            screen, size = emu.memory.unsigned.read_long(bg), emu.memory.unsigned.read_long(bg + 4)
            with open(args[1], "wb") as f:
                f.write(bytes(emu.memory.unsigned.read_byte(screen + i) for i in range(size)))
            print("dumpbg", args[0], hex(screen), size)
        elif word == "peek":
            print(args[0], hex(emu.memory.unsigned.read_short(int(args[0], 16))))
        else:
            raise SystemExit(f"unknown command: {command}")


if __name__ == "__main__":
    main()
