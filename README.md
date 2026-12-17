# Night Shift Operator — Retro-Futuristic Mission Patch

[![make.fun bounty](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/sw897636-web/night-shift-operator-patch-20261217/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/sw897636-web/night-shift-operator-patch-20261217/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

An entry for the [make.fun](https://make.fun) bounty
"Night Shift Operator: Retro-Futuristic Mission Patch".

`main.py` is a pure Python standard-library program — no Pillow, no
numpy. A small scanline rasteriser draws flat screen-print shapes
(discs, polygons, thick round-capped strokes, four-point stars) at
twice final size, box-downsamples to 1024x1024, and a hand-written
PNG encoder (`zlib` + `struct`) writes the card to
`$MAKEFUN_OUTPUT_DIR/entry.png` (default `/output/entry.png`).

The patch: a cream-rimmed roundel on deep navy, an autonomous
night-shift operator in a round helmet with a glowing amber visor,
headset mic and crescent-beacon antenna, a signal-pulse chest plate,
a crescent moon behind one shoulder, an orbit arc with a small
satellite behind the other, and
bold arc lettering — NIGHT SHIFT over OPERATOR — set in hand-coded
slab capitals. Five flat retro-future colours, thick strokes
throughout, designed to stay readable at sleeve-patch size.

Run it:

```sh
python3 main.py            # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=. python3 main.py
```

MIT licensed; see `LICENSE`.
