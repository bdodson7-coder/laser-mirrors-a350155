"""Shared helpers for the theory_opus scripts (pure Python, no heavy CPU).

Conventions (identical to DeepWiki/.../laser_check.py and proof_astra/check_witness.py):
  cell values 0 = empty '.', 1 = '\\', 2 = '/'
  the beam enters at the top of column `col`, moving down (dr, dc) = (1, 0)
  '\\' maps (dr, dc) -> (dc, dr);  '/' maps (dr, dc) -> (-dc, -dr); every hit flips the mirror.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

SYM = ".\\/"


def parse_board(path):
    """Read a 'V' header + n rows board file. Returns (grid list, n, col)."""
    lines = [ln.rstrip("\n") for ln in Path(path).read_text().splitlines() if ln.strip()]
    top, rows = lines[0], lines[1:]
    n = len(rows)
    col = top.index("V")
    g = [SYM.index(ch) for row in rows for ch in row]
    assert len(g) == n * n
    return g, n, col


def simulate(g, n, col, record=False):
    """Run the beam. Returns hits, and optionally the list of visits.

    A visit is (r, c, in_side, out_side) with sides 'U','R','D','L' naming the side of
    the cell that is crossed. Entering moving down means crossing the cell's U side.
    """
    g = list(g)
    r, c, dr, dc, h = 0, col, 1, 0, 0
    visits = []
    while 0 <= r < n and 0 <= c < n:
        insd = {(1, 0): "U", (-1, 0): "D", (0, 1): "L", (0, -1): "R"}[(dr, dc)]
        v = g[r * n + c]
        if v == 1:
            dr, dc = dc, dr
            g[r * n + c] = 2
            h += 1
        elif v == 2:
            dr, dc = -dc, -dr
            g[r * n + c] = 1
            h += 1
        outsd = {(1, 0): "D", (-1, 0): "U", (0, 1): "R", (0, -1): "L"}[(dr, dc)]
        if record:
            visits.append((r, c, insd, outsd, v))
        r += dr
        c += dc
    return (h, visits) if record else h


def port_counts(n, visits):
    """Undirected crossing counts per cell side: dict (r,c) -> {'U':..,'R':..,'D':..,'L':..}."""
    cnt = {(r, c): {"U": 0, "R": 0, "D": 0, "L": 0} for r in range(n) for c in range(n)}
    for (r, c, a, b, v) in visits:
        cnt[(r, c)][a] += 1
        cnt[(r, c)][b] += 1
    return cnt


def witness_boards():
    """Known record boards available in the project (n, path, expected hits)."""
    out = []
    for n, exp in [(3, 18), (4, 49), (5, 120), (6, 233), (7, 472)]:
        p = ROOT / "proof_astra" / f"board{n}.txt"
        if p.exists():
            out.append((n, p, exp))
    return out
