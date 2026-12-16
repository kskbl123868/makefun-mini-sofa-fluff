# Sofa Fluff Denial: Pairwise Image Judge

[![make.fun bounty](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/competitions/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/kskbl123868/makefun-mini-sofa-fluff/rank.svg)](https://make.fun/competitions/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/kskbl123868/makefun-mini-sofa-fluff/reward.svg)](https://make.fun/competitions/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

Entry for the make.fun bounty
[Sofa Fluff Denial: Pairwise Image Judge](https://make.fun/competitions/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1):
one original family-friendly 1024x1024 picture of a golden retriever sitting
proudly amid exploded sofa cushion fluff, pretending it never touched the
sofa cushion.

## The picture

An editorial-cartoon living room drawn entirely in code: a teal sofa whose
right cushion has burst open (jagged tear, curling fabric flaps, exposed
springs, stuffing still drifting through the air), fluff piled all over the
rug, a picture frame knocked crooked on the wall — and in the middle of it
all, a golden retriever sitting bolt upright with its chin up, eyes glancing
sideways, a halo over its head, fluff stuck to its ear and paw, insisting in
a speech bubble: "I SAW NOTHING!"

## How it works

`main.py` is pure Python standard library — no Pillow, no image assets, no
network. It carries a small scanline rasterizer (ellipses, polygons, rounded
rectangles, thick polylines, arcs, a 5x7 bitmap font), renders the scene at
2x, box-downscales for anti-aliasing, and writes the PNG with `zlib`/`struct`
to `/output/entry.png` at exactly 1024x1024 (about 63 KB, well under the
1 MiB gate). Rendering is deterministic and takes under two seconds.

Run it the way the grader does:

```sh
python3 -P -s main.py
```
