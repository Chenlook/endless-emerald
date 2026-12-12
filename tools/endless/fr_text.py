#!/usr/bin/env python3
"""Endless Emerald: put the French text of a French Black 2 ROM into res/text/, keeping the English files' IDs.

    fr_text.py FRENCH_TEXT_DIR res/text/system
    fr_text.py FRENCH_TEXT_DIR res/text/script

FRENCH_TEXT_DIR is the French archive unpacked with text_data.py unpack. The banks of the French and English
archives are the same files with the same number of messages, so each English message line keeps its ID and takes
the French message at the same index. A \\from line (text built from the JSON data, in English) stays, and the French
messages it stands for go to res/text/overrides/<source>.txt, which text_sources.py reads instead of the JSON.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.text.text_data import FROM, split_message  # noqa: E402
from tools.text.text_sources import OVERRIDES as OVERRIDE_DIR, expand  # noqa: E402

OVERRIDES: dict[str, list[str]] = {}


def messages(path: Path) -> tuple[list[str], str | None]:
    """A French file's messages, and its \\pad line if it has one."""
    out, pad = [], None
    for line in path.read_text(encoding="utf-8").split("\n")[:-1]:
        if line.startswith("\\pad{"):
            pad = line
            continue
        out.append(split_message(line)[1])
    return out, pad


def merge(english: Path, french: Path) -> str:
    fr, fr_pad = messages(french)
    out, index = [], 0
    prefix = None
    for line in english.read_text(encoding="utf-8").split("\n")[:-1]:
        match = FROM.fullmatch(line)
        if match:
            source = match[1]
            count = len(expand(source))
            lines = fr[index:index + count]
            if len(lines) != count:
                raise ValueError(f"{english.name}: \\from{{{source}}} runs past the French messages")
            if OVERRIDES.get(source, lines) != lines:
                raise ValueError(f"{english.name}: \\from{{{source}}} differs from another bank's French")
            OVERRIDES[source] = lines
            out.append(line)
            index += count
            continue
        if line.startswith("\\pad{"):
            continue
        message_id, _ = split_message(line)
        out.append(f"{message_id} = {fr[index]}")
        index += 1
    if index != len(fr):
        raise ValueError(f"{english.name}: {index} English messages, {len(fr)} French")
    if fr_pad:
        out.append(fr_pad)
    return "\n".join(out) + "\n" if out else ""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("french", type=Path)
    parser.add_argument("english", type=Path)
    args = parser.parse_args()
    failed = 0
    for path in sorted(args.english.glob("*.txt")):
        try:
            text = merge(path, args.french / path.name)
        except (ValueError, IndexError, FileNotFoundError) as error:
            print(f"skipped {path.name}: {error}")
            failed += 1
            continue
        path.write_text(text, encoding="utf-8")
    OVERRIDE_DIR.mkdir(exist_ok=True)
    for source, lines in OVERRIDES.items():
        (OVERRIDE_DIR / f"{source}.txt").write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")
    print(f"done, {failed} skipped, {len(OVERRIDES)} overrides")


if __name__ == "__main__":
    main()
