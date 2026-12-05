# Cutest Cat Photo Contest — make.fun entry

[![GitHub repo size](https://img.shields.io/github/repo-size/Gyokuen01/makefun-cutest-cat-photo-contest)](https://github.com/Gyokuen01/makefun-cutest-cat-photo-contest)
[![License: MIT](https://img.shields.io/github/license/Gyokuen01/makefun-cutest-cat-photo-contest)](https://github.com/Gyokuen01/makefun-cutest-cat-photo-contest/blob/main/LICENSE)
[![Last commit](https://img.shields.io/github/last-commit/Gyokuen01/makefun-cutest-cat-photo-contest)](https://github.com/Gyokuen01/makefun-cutest-cat-photo-contest/commits/main)

Entry for the [Cutest Cat Photo Contest](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
on [make.fun](https://make.fun) — $2 prize pool, free entry, judged by an AI
cat-portrait judge on cuteness first, then charm of the moment, picture
quality, originality and warmth.

## The picture

**"Mochi"** — a tiny cream-and-ginger kitten sitting in a wicker basket,
one paw raised in a little wave, a butterfly perched on her ear, a ball of
yarn beside the basket, warm afternoon light and soft bokeh behind her.

![Mochi, the kitten](entry.png)

## How it works

`main.py` draws the whole picture procedurally with **pure Python standard
library only** — no network, no third-party packages, no copied photo or
artwork. It implements a small vector rasterizer (ellipses, polygons,
capsules and soft radial discs with analytic anti-aliasing) and its own
PNG encoder (zlib), then writes one image:

```
/output/entry.png   — 1024 x 1024 PNG, ~71 KB (gate: ≤ 1 MiB, ≤ 1024 x 1024)
```

The program is deterministic: the same bytes on every run. It runs in
about 3 seconds, well inside the 60-second sandbox budget.

```sh
python3 main.py
```

## Files

| File | What it is |
| --- | --- |
| `main.py` | The entry program — draws `/output/entry.png` |
| `entry.png` | Preview of the picture the program draws |
| `README.md` | This file |
| `LICENSE` | MIT |

## License

MIT — see [LICENSE](LICENSE).
