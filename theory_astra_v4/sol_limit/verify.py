"""Replay the 2022 ring seam counts and exact base-2 weights."""
import ctypes
import os
from collections import Counter
from fractions import Fraction

SEED = ("BBB", "S.B", "BBS")
FLIP = {"B": "S", "S": "B"}


def wrap(core):
    gap = "." * (len(core) - 2)
    return ("BB" + gap + "BB", *("." + row + "." for row in core),
            "BB" + gap + "SS")


def run(board, position, direction, crossings=None):
    grid = [list(row) for row in board]
    n = len(board)
    r, c = position
    dr, dc = direction
    while 0 <= r < n and 0 <= c < n:
        mirror = grid[r][c]
        if mirror != ".":
            sign = 1 if mirror == "B" else -1
            dr, dc = sign * dc, sign * dr
            grid[r][c] = FLIP[mirror]
        if crossings is not None and 0 <= r + dr < n and 0 <= c + dc < n:
            crossings[r, c, dr, dc] += 1
        r, c = r + dr, c + dc
    return (r, c), (dr, dc), tuple("".join(row) for row in grid)


def geometric_mass(crossings):
    return sum(Fraction(count, 2 ** (r + c + min(0, dr) + min(0, dc)))
               for (r, c, dr, dc), count in crossings.items())


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if os.name == "nt":
        assert ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)
    board = SEED
    print("rings | n | deepest down count | seam mass lower bound | full base-2 mass")
    for k in range(8):
        n = len(board)
        crossings = Counter()
        exit_cell, exit_direction, after = run(board, (0, 0), (1, 0), crossings)
        assert (exit_cell, exit_direction) == ((n, n - 1), (1, 0))
        assert run(after, (n - 1, 0), (-1, 0)) == ((-1, n - 1), (-1, 0), board)
        assert run(after, (0, n - 1), (1, 0)) == ((n, 0), (1, 0), board)
        seam_mass = 0
        for j in range(1, k + 1):
            count = crossings[j - 1, j, 1, 0]
            assert count == 4 ** j
            seam_mass += Fraction(count, 2 ** (2 * j - 1))
        assert seam_mass == 2 * k
        mass = geometric_mass(crossings)
        assert mass >= seam_mass
        deepest = crossings[k - 1, k, 1, 0] if k else "-"
        print(f"{k:5d} | {n:2d} | {deepest:18} | {str(seam_mass):21} | {mass} ({float(mass):.6f})")
        board = wrap(board)
    print("PASS")


if __name__ == "__main__":
    main()
