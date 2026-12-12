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
KEY is one of a b x y l r start select up down left right.
"""
import sys

from desmume.controls import Keys, keymask
from desmume.emulator import DeSmuME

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
        elif word == "keydown":
            emu.input.keypad_add_key(keymask(KEYS[args[0]]))
        elif word == "keyup":
            emu.input.keypad_rm_key(keymask(KEYS[args[0]]))
        elif word == "peek":
            print(args[0], hex(emu.memory.unsigned.read_short(int(args[0], 16))))
        else:
            raise SystemExit(f"unknown command: {command}")


if __name__ == "__main__":
    main()
