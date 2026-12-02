# First Butterfly

[![make.fun · u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115?utm_source=github&utm_medium=readme&utm_campaign=u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![rank](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/stevewhy404/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/rank.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)
[![reward](https://make.fun/badge/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/stevewhy404/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115/reward.svg)](https://make.fun/bounty/u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115?utm_source=github&utm_medium=readme&utm_campaign=u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115)

A tiny ginger kitten, painted fresh by a program, for make.fun
(`u-rainaaprilia-cutest-kitten-picture-showdown-f4a97115`).

The moment: a little ginger kitten sitting in warm afternoon light on a
round rug, gazing up wide-eyed at an orange butterfly, one paw raised to
reach for it. Big amber eyes, pink nose and toe beans, soft fur, golden
light — a plain warm scene with one small fresh twist.

## How it works

`main.py` is a pure Python 3 standard-library program — no network, no
third-party packages, so it runs as-is in the grading sandbox. It draws
the picture procedurally (soft-edged shapes, gradients, fur speckle and
strokes, all from a fixed seed, so every run paints the same image) and
writes a 1024x1024 PNG to `/output/entry.png`.

```sh
python3 main.py        # writes /output/entry.png (or ./entry.png locally)
```

The output is deterministic: two runs produce byte-identical PNGs
(verified locally, sha256 `2c97f9e0…`). The image is 1024x1024 and
163,840 bytes, inside the gate (whole PNG, at most 1 MiB, at most
1024x1024). Runtime is about 3 seconds, well inside the 60-second
budget, with no network access at all.

## The picture

![First Butterfly — a tiny ginger kitten reaching for a butterfly](entry.png)
