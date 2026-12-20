"""Knight Path Blitz solver.

Reads one batch file from the input directory (MAKEFUN_INPUT_DIR or /input),
writes one integer per board to the output directory (MAKEFUN_OUTPUT_DIR or
/output) under the same stem: the minimum number of knight jumps from S to E
avoiding '#', or -1 when E cannot be reached.

Two engines share one padded board layout (two guard columns of '#' on each
side, so knight offsets never wrap between rows and need no bounds checks):

* a bitboard breadth-first search that expands a whole frontier per level
  with big-integer shifts -- best when the frontier is dense and the route
  is short;
* a per-cell bidirectional breadth-first search that always expands the
  smaller frontier -- best on tree-like boards (mazes, forced routes) where
  the frontier stays tiny but the route runs to thousands of jumps.

The dispatch key is the average knight-degree of the open squares: near 2
means tree-like, well above that means the frontier floods and bitboard
levels win.  Small boards always take the bitboard path.
"""

import os
import sys

# '.' and 'S'/'E' are open (bit 1 / state 0); '#' is blocked (bit 0 / state 3).
_TO_BITS = bytes.maketrans(b".#SE", b"1011")
_TO_STATE = bytes.maketrans(b".#SE", b"\x00\x03\x00\x00")
_HASH = 35  # ord('#')


def _offsets(width):
    """The eight knight offsets in the padded layout, as four +/- pairs."""
    return width - 2, width + 2, 2 * width - 1, 2 * width + 1


def _degree(board, pos, a, b, c, d):
    """Open knight-neighbours of pos; guard columns make this branch-free."""
    return (
        (board[pos + a] != _HASH)
        + (board[pos - a] != _HASH)
        + (board[pos + b] != _HASH)
        + (board[pos - b] != _HASH)
        + (board[pos + c] != _HASH)
        + (board[pos - c] != _HASH)
        + (board[pos + d] != _HASH)
        + (board[pos - d] != _HASH)
    )


def _bitboard(board, width, start, target):
    """Level-by-level BFS with the frontier held as bits of one integer.

    Bit i of the mask stands for board cell len(board) - 1 - i (the order
    int(..., 2) parses), which mirrors the board; the knight offset set is
    symmetric under that mirror, so the same shifts apply.  `avail` holds
    the open squares not yet visited, so each level is eight shifts, their
    OR, and one AND.
    """
    size = len(board)
    avail = int(board.translate(_TO_BITS), 2)
    frontier = 1 << (size - 1 - start)
    goal = 1 << (size - 1 - target)
    avail ^= frontier
    a, b, c, d = _offsets(width)
    dist = 0
    while frontier:
        if frontier & goal:
            return dist
        f = frontier
        frontier = (
            (f << a) | (f >> a) | (f << b) | (f >> b)
            | (f << c) | (f >> c) | (f << d) | (f >> d)
        ) & avail
        avail ^= frontier
        dist += 1
    return -1


def _percell(board, width, start, target):
    """Bidirectional BFS over individual squares, smaller frontier first.

    State bytes: 0 open, 1 reached from start, 2 reached from target,
    3 blocked.  Two distance lists give the exact length of a meeting edge
    even though the two sides advance at unequal rates; the search stops
    once the frontier depths can no longer beat the best meeting found.
    Two guard rows are added top and bottom so offsets stay in range.
    """
    state = bytearray(board.translate(_TO_STATE))
    size = len(state)
    dist_from = [-1] * size
    dist_to = [-1] * size
    dist_from[start] = 0
    dist_to[target] = 0
    state[start] = 1
    state[target] = 2
    front_from = [start]
    front_to = [target]
    depth_from = 0
    depth_to = 0
    best = size + 1
    a, b, c, d = _offsets(width)
    # The eight neighbours are written out in both directions: on maze
    # boards this loop runs millions of times and tuple iteration plus
    # per-neighbour attribute lookups measurably cost more than the
    # duplicated blocks.
    while front_from and front_to:
        if depth_from + depth_to + 1 >= best:
            break
        if len(front_from) <= len(front_to):
            depth_from += 1
            nxt = []
            append = nxt.append
            for pos in front_from:
                q = pos + a
                mark = state[q]
                if mark == 0:
                    state[q] = 1; dist_from[q] = depth_from; append(q)
                elif mark == 2:
                    cand = depth_from + dist_to[q]
                    if cand < best: best = cand
                q = pos - a
                mark = state[q]
                if mark == 0:
                    state[q] = 1; dist_from[q] = depth_from; append(q)
                elif mark == 2:
                    cand = depth_from + dist_to[q]
                    if cand < best: best = cand
                q = pos + b
                mark = state[q]
                if mark == 0:
                    state[q] = 1; dist_from[q] = depth_from; append(q)
                elif mark == 2:
                    cand = depth_from + dist_to[q]
                    if cand < best: best = cand
                q = pos - b
                mark = state[q]
                if mark == 0:
                    state[q] = 1; dist_from[q] = depth_from; append(q)
                elif mark == 2:
                    cand = depth_from + dist_to[q]
                    if cand < best: best = cand
                q = pos + c
                mark = state[q]
                if mark == 0:
                    state[q] = 1; dist_from[q] = depth_from; append(q)
                elif mark == 2:
                    cand = depth_from + dist_to[q]
                    if cand < best: best = cand
                q = pos - c
                mark = state[q]
                if mark == 0:
                    state[q] = 1; dist_from[q] = depth_from; append(q)
                elif mark == 2:
                    cand = depth_from + dist_to[q]
                    if cand < best: best = cand
                q = pos + d
                mark = state[q]
                if mark == 0:
                    state[q] = 1; dist_from[q] = depth_from; append(q)
                elif mark == 2:
                    cand = depth_from + dist_to[q]
                    if cand < best: best = cand
                q = pos - d
                mark = state[q]
                if mark == 0:
                    state[q] = 1; dist_from[q] = depth_from; append(q)
                elif mark == 2:
                    cand = depth_from + dist_to[q]
                    if cand < best: best = cand
            front_from = nxt
        else:
            depth_to += 1
            nxt = []
            append = nxt.append
            for pos in front_to:
                q = pos + a
                mark = state[q]
                if mark == 0:
                    state[q] = 2; dist_to[q] = depth_to; append(q)
                elif mark == 1:
                    cand = depth_to + dist_from[q]
                    if cand < best: best = cand
                q = pos - a
                mark = state[q]
                if mark == 0:
                    state[q] = 2; dist_to[q] = depth_to; append(q)
                elif mark == 1:
                    cand = depth_to + dist_from[q]
                    if cand < best: best = cand
                q = pos + b
                mark = state[q]
                if mark == 0:
                    state[q] = 2; dist_to[q] = depth_to; append(q)
                elif mark == 1:
                    cand = depth_to + dist_from[q]
                    if cand < best: best = cand
                q = pos - b
                mark = state[q]
                if mark == 0:
                    state[q] = 2; dist_to[q] = depth_to; append(q)
                elif mark == 1:
                    cand = depth_to + dist_from[q]
                    if cand < best: best = cand
                q = pos + c
                mark = state[q]
                if mark == 0:
                    state[q] = 2; dist_to[q] = depth_to; append(q)
                elif mark == 1:
                    cand = depth_to + dist_from[q]
                    if cand < best: best = cand
                q = pos - c
                mark = state[q]
                if mark == 0:
                    state[q] = 2; dist_to[q] = depth_to; append(q)
                elif mark == 1:
                    cand = depth_to + dist_from[q]
                    if cand < best: best = cand
                q = pos + d
                mark = state[q]
                if mark == 0:
                    state[q] = 2; dist_to[q] = depth_to; append(q)
                elif mark == 1:
                    cand = depth_to + dist_from[q]
                    if cand < best: best = cand
                q = pos - d
                mark = state[q]
                if mark == 0:
                    state[q] = 2; dist_to[q] = depth_to; append(q)
                elif mark == 1:
                    cand = depth_to + dist_from[q]
                    if cand < best: best = cand
            front_to = nxt
    return best if best <= size else -1


def solve_board(rows, n_rows, n_cols):
    width = n_cols + 4
    # Guard columns absorb sideways wrap; guard rows keep every offset
    # inside the board, so neither engine needs a bounds check.
    guard = b"#" * (2 * width)
    board = guard + b"##" + b"####".join(rows) + b"##" + guard
    start = board.find(b"S")
    target = board.find(b"E")

    # One jump away needs no search at all (common on huge empty boards).
    sr, sc = divmod(start, width)
    tr, tc = divmod(target, width)
    if (abs(sr - tr), abs(sc - tc)) in ((1, 2), (2, 1)):
        return 1

    a, b, c, d = _offsets(width)
    deg_start = _degree(board, start, a, b, c, d)
    deg_target = _degree(board, target, a, b, c, d)
    if deg_start == 0 or deg_target == 0:
        return -1  # an endpoint is walled in

    if n_rows * n_cols > 1536:
        # Average degree from the open mask: each of the four offset pairs
        # counts every knight edge once.
        mask = int(board.translate(_TO_BITS), 2)
        edges = (
            (mask & (mask << a)).bit_count()
            + (mask & (mask << b)).bit_count()
            + (mask & (mask << c)).bit_count()
            + (mask & (mask << d)).bit_count()
        )
        if edges * 40 < 49 * mask.bit_count():  # average degree < 2.45
            return _percell(board, width, start, target)

    # Search from the quieter endpoint: a small pocket dies in a few levels
    # instead of flooding the whole board from the other side.
    if deg_target < deg_start:
        start, target = target, start
    return _bitboard(board, width, start, target)


def solve(data):
    tokens = data.split()
    if not tokens:
        return []
    total = int(tokens[0])
    answers = []
    pos = 1
    for _ in range(total):
        n_rows = int(tokens[pos])
        n_cols = int(tokens[pos + 1])
        pos += 2
        rows = tokens[pos:pos + n_rows]
        pos += n_rows
        answers.append(solve_board(rows, n_rows, n_cols))
    return answers


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = [n for n in os.listdir(in_dir) if n.endswith(".in")]
    except OSError:
        names = []
    if not names:
        # No mounted input (trying the sample by hand): stdin to stdout.
        answers = solve(sys.stdin.buffer.read())
        sys.stdout.write("".join(f"{ans}\n" for ans in answers))
        return
    name = names[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        answers = solve(fh.read())
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
        fh.write("".join(f"{ans}\n" for ans in answers))


if __name__ == "__main__":
    main()
