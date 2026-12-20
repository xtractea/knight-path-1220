[![make.fun](https://make.fun/badge/u-bryanphan-knight-path-blitz-fastest-chessboard-9847da81.svg)](https://make.fun/bounty/u-bryanphan-knight-path-blitz-fastest-chessboard-9847da81)
[![rank](https://make.fun/badge/u-bryanphan-knight-path-blitz-fastest-chessboard-9847da81/xtractea/knight-path-1220/rank.svg)](https://make.fun/bounty/u-bryanphan-knight-path-blitz-fastest-chessboard-9847da81/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-knight-path-blitz-fastest-chessboard-9847da81/xtractea/knight-path-1220/reward.svg)](https://make.fun/bounty/u-bryanphan-knight-path-blitz-fastest-chessboard-9847da81)

# Knight Path Blitz

Fastest minimum-knight-jumps solver for batches of obstacle chessboards
(up to 64 boards, each 4x4 to 128x128). `main.py` reads the single
`/input/<id>.in` file (or `MAKEFUN_INPUT_DIR`) and writes one integer per
board to `/output/<id>.out` (or `MAKEFUN_OUTPUT_DIR`): the fewest knight
jumps from `S` to `E` avoiding `#`, or `-1` when unreachable. Python 3.13
standard library only, no network.

## How it works

Both engines share a padded board layout with two guard columns (and rows)
of `#`, so knight offsets never wrap between rows and no bounds checks are
needed anywhere.

- **Bitboard BFS** expands a whole frontier per level as bits of one big
  integer (eight shifts and an AND per level). It wins when the frontier
  is dense and the route is short: an empty 128x128 board corner to corner
  takes about 0.7 ms.
- **Per-cell bidirectional BFS** always expands the smaller frontier, with
  exact meeting-edge distances so the two sides may advance at unequal
  rates. It wins on tree-like boards (knight mazes, forced routes) where
  the frontier stays tiny but the route runs to thousands of jumps, which
  would cost the bitboard one full-width shift set per jump.

The dispatch key is the average knight-degree of the open squares, counted
from the open mask with four shift-and-popcount passes: near 2 means
tree-like, well above that means the frontier floods. Small boards always
take the bitboard path. Two shortcuts run first: `E` one jump from `S`
answers 1 immediately, and a walled-in endpoint answers -1; the bitboard
search also starts from the quieter endpoint so a small pocket dies in a
few levels instead of flooding the board.

## Local check

With no mounted input directory, the program reads stdin and writes stdout,
so the brief's sample can be tried directly:

```text
2
5 5
S....
.###.
.....
.###.
....E
4 4
S...
..#.
.#..
...E
```

prints `4` then `-1`.
