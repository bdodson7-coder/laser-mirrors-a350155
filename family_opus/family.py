"""family_opus/family.py -- clean generators for OEIS A350155 laser-mirror boards.

Self-contained: no imports from the rest of the project, so verify_family.py can check
it against two independent simulators.

Board format: a list of n strings over {'\\', '/', '.'}, row 0 on top.  The scored entry
is the top of column 0 with the beam moving down; a mirror flips ('\\' <-> '/') after
every hit; score = number of hits before the beam leaves the board.

    ring2022(core)    the Kamenetsky-Butin (2022) ring: m x m core -> (m+2) x (m+2) board
    kb2022(n)         the 2022 doubling family, n >= 3
    kb2022_formula(n) 7*2^(n-1) - 2n - 6 (n odd), 13*2^(n-2) - 2n - 6 (n even)
    RECORD_7x7_472    this project's 7x7 board, score 472 (beats kb2022(7) = 428)
    best_known(n)     the best board this project has for size n

No construction found by family_opus beats kb2022 for every large n (see FAMILY.md);
best_known() therefore differs from kb2022() only at n = 5, 6, 7.
"""

# 2022 seeds.  SEED3 is the centre of the 2022 7x7 board (score 16 = kb2022_formula(3));
# SEED4 is the centre of the 2022 8x8 board (score 38 = kb2022_formula(4)).
SEED3 = ["\\\\\\",
         "/.\\",
         "\\\\/"]
SEED4 = ["\\\\\\\\",
         ".\\\\.",
         "/..\\",
         "\\\\//"]

# Records.  n = 5 and n = 6 are the OEIS optima a(5) = 120 and a(6) = 233.
# n = 7 is this project's 472 board (records/board_7x7_472_raw.txt).
RECORD_5x5_120 = ["\\\\\\.\\",
                  "/\\\\\\\\",
                  "/./\\\\",
                  "\\/\\//",
                  "\\\\/./"]
RECORD_6x6_233 = ["\\\\\\/\\\\",
                  "\\\\..\\\\",
                  "/\\//\\/",
                  ".//\\\\.",
                  "\\\\\\\\//",
                  "\\.\\/./"]
RECORD_7x7_472 = ["\\.\\/\\.\\",
                  "//\\\\\\\\\\",
                  ".//\\\\\\.",
                  "/\\./.\\/",
                  ".//\\//.",
                  "\\\\\\////",
                  "\\.\\//./"]


def ring2022(core):
    """Wrap an m x m core in the 2022 ring.

    Ring of the (m+2) x (m+2) board, N = m+2:
        '\\' at (0,0), (0,1), (0,N-2), (0,N-1), (N-1,0), (N-1,1)
        '/'  at (N-1,N-2), (N-1,N-1)
    every other ring cell empty.
    """
    m = len(core)
    assert m >= 2 and all(len(row) == m for row in core)
    N = m + 2
    g = [['.'] * N for _ in range(N)]
    for i in range(m):
        for j in range(m):
            g[i + 1][j + 1] = core[i][j]
    for (r, c) in ((0, 0), (0, 1), (0, N - 2), (0, N - 1), (N - 1, 0), (N - 1, 1)):
        g[r][c] = '\\'
    for (r, c) in ((N - 1, N - 2), (N - 1, N - 1)):
        g[r][c] = '/'
    return [''.join(row) for row in g]


def kb2022(n):
    """The 2022 family: SEED3 (odd n) or SEED4 (even n) inside (n-3)//2 or (n-4)//2 rings."""
    if n < 3:
        raise ValueError('the 2022 family starts at n = 3')
    board = SEED3 if n % 2 else SEED4
    while len(board) < n:
        board = ring2022(board)
    return board


def kb2022_formula(n):
    """Closed form of the 2022 family score (proved in FAMILY.md, section 2)."""
    if n % 2:
        return 7 * 2 ** (n - 1) - 2 * n - 6
    return 13 * 2 ** (n - 2) - 2 * n - 6


def best_known(n):
    """Best board family_opus can name for size n (n >= 3)."""
    special = {5: RECORD_5x5_120, 6: RECORD_6x6_233, 7: RECORD_7x7_472}
    return special.get(n) or kb2022(n)


if __name__ == '__main__':
    for n in range(3, 13):
        print(n, kb2022_formula(n))
        print('\n'.join('    ' + row for row in kb2022(n)))
