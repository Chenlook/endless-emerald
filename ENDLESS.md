# Endless Emerald

Hoenn rebuilt on the Pokémon Black 2 engine, on top of the [pokebw2](https://github.com/fuddlesworth/pokebw2)
decompilation (GPL-3.0). See README.md for the decompilation itself.

## Build

1. Put your own Black 2 (USA, Europe, NDSi Enhanced) dump at `orig/baserom_b2_us.nds`
   (SHA1 `e51e6dfb8678a3d19dcd2a10691b96a569ca0abb`). ROMs are never committed.
2. `python3 configure.py`, then `ninja build/pokeblack2_us.nds`.

Building only the ROM target skips the decompilation's matching checks, which a modified game no longer passes.
Plain `ninja` still runs them and stops at the first changed archive.

## French text

The game's text is French, taken from a French Black 2 dump (`IREF`), whose text banks match the English ones
file for file. To redo it:

```sh
python3 tools/text/text_data.py unpack FR_a_0_0_2 /tmp/fr/system   # a/0/0/2 of the French ROM
python3 tools/text/text_data.py unpack FR_a_0_0_3 /tmp/fr/script   # a/0/0/3
python3 tools/endless/fr_text.py /tmp/fr/system res/text/system
python3 tools/endless/fr_text.py /tmp/fr/script res/text/script
```

Each English message keeps its ID. Text built from the JSON data (`\from{...}` lines: species, moves, items...)
comes from `res/text/overrides/<source>.txt` instead, which `tools/text/text_sources.py` reads when it exists.
Still English: the Easy Chat words' alphabetical indexes (`pms_words_initial_*`), `global_black_tower.txt`, and text
drawn into graphics (title logo, name input keyboard).

## Upstream

The decompilation's own history is not in this repository. Its commit is in the first commit's message; to take its
newer work, fetch `https://github.com/fuddlesworth/pokebw2` and apply the diff between that commit and the new one.
