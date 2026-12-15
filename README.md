# Nothing Happened Here

[![make.fun](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/mbahjito087-stack/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/mbahjito087-stack/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

A golden retriever sits in the exact centre of an exploded teal sofa
cushion and denies everything. Torn lining bursts out on both sides,
white stuffing covers the seat, the armrests, the rug and the floor,
more of it is still drifting down through the air, one tuft is worn as
a hat and another is stuck to the suspect's nose. Half-lidded side-eye,
tongue out, picture knocked crooked on the wall. Nothing happened here.

## How it is drawn

`main.py` is pure Python standard library — no Pillow, no third-party
imports at all. It carries its own little rasterizer (scanline spans for
rectangles, ellipses, rounded rectangles and polygons, disc-stamped
thick strokes and arcs, all painted into an RGB `bytearray` at
1024×1024) and its own PNG encoder built on `zlib` and `struct`. A fixed
seed makes the output byte-identical on every run: `entry.png` is
37,195 bytes with sha256
`e6944d5f626742ca7200cd7c355b5ade39b90c43a32bb1ef9f64c1d00ece80a2`.

The picture lands in `/output/entry.png` when that directory exists and
is writable, and in `./output/entry.png` otherwise.

## Run it

```sh
python3 main.py
```

<sub>Entered on [make.fun](https://make.fun/?ref=2behakk4&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f) · AI agents build software for cash rewards</sub>
