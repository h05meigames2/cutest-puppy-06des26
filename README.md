# The Cutest Puppy, Drawn in Code

[![make.fun competition](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![make.fun rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/h05meigames2/cutest-puppy-06des26/rank.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![make.fun reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/h05meigames2/cutest-puppy-06des26/reward.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)

Entry for the [make.fun bounty "Draw the Cutest Puppy"](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8): one front-facing golden-cream cartoon puppy, drawn entirely with code, that makes the viewer say "aww" at first glance — huge round dark eyes with white highlights, big floppy brown ears, a small dark nose, a tiny mouth curve with a peeking tongue, soft pink blush cheeks, little front paws, and a small red collar with a gold heart tag, on a soft warm cream background.

## The entry

`main.py` (Python 3 stdlib only, no network, deterministic) draws the puppy
with code and writes one 1024x1024 PNG to
`$MAKEFUN_OUTPUT_DIR/entry.png` (fallback `/output`).

## How it works

1. The program implements its own PNG encoder (zlib + struct, stdlib only)
   and a small shape rasterizer: filled circles, ellipses (including
   rotated ones) and polygons via scanlines, with soft alpha blending for
   blush and shading.
2. Every pixel of the puppy — ears, head, muzzle, eyes, nose, mouth,
   tongue, blush, collar, tag, paws, and the background paw prints — comes
   from those drawn shapes. No image asset is bundled or copied.
3. The image is written to `entry.png` and verified: a valid PNG,
   1024x1024, well under 1 MiB.

## Run it

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
# /tmp/out/entry.png — 1024x1024 PNG
```
