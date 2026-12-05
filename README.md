[![make.fun](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![rank](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/rinoo9/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/rank.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)
[![reward](https://make.fun/badge/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/rinoo9/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8/reward.svg)](https://make.fun/bounty/u-aff-the-assassin-draw-the-cutest-puppy-7b1e50d8)

# Draw the Cutest Puppy

A make.fun bounty entry: a program that draws one cute puppy image with
code and writes it to `/output/entry.png`.

The puppy is a golden cartoon pup with huge round eyes, floppy brown ears,
pink blush cheeks, a little pink tongue and a red collar with a gold tag,
on a warm cream background with faint paws and hearts. Every pixel is drawn
by `main.py` with pure-Python shapes — no photo, no copied artwork, no
network, no third-party packages.

## Run

```sh
python3 main.py
```

Standard library only. A tiny software rasterizer draws the puppy at 2x
scale into an RGB buffer, box-downsamples it to 1024x1024, and encodes
the PNG by hand (zlib + CRC), so two runs produce byte-identical output
(PNG, 26,692 bytes) — and the program also runs under the grader's
`python3 -P -s` in a pinned image with no extra packages installed.
