"""The Kamenetsky-Butin (2022) doubling ring, extracted from the 428/810 boards.

wrap(core) puts an m x m core inside the 2022 ring, giving an (m+2) x (m+2) board.
Ring (size N = m+2): '\\' at (0,0),(0,1),(0,N-2),(0,N-1),(N-1,0),(N-1,1);
'/' at (N-1,N-2),(N-1,N-1); every other ring cell empty.
"""
from sim import simulate

def wrap(core):
    m = len(core)
    N = m + 2
    g = [['.'] * N for _ in range(N)]
    for i in range(m):
        for j in range(m):
            g[i + 1][j + 1] = core[i][j]
    for (r, c) in [(0, 0), (0, 1), (0, N - 2), (0, N - 1), (N - 1, 0), (N - 1, 1)]:
        g[r][c] = '\\'
    for (r, c) in [(N - 1, N - 2), (N - 1, N - 1)]:
        g[r][c] = '/'
    return [''.join(x) for x in g]

def interface(core):
    """Return (c, rB, rC, ok) for the M/B/C interface of the 2022 ring."""
    m = len(core)
    c, ex, d, S1 = simulate(core, 0, 0, (1, 0))
    okM = (ex == (m, m - 1) and d == (1, 0))
    if not okM:
        return c, None, None, False
    rB, exB, dB, SB = simulate(S1, m - 1, 0, (-1, 0))
    okB = (exB == (-1, m - 1) and dB == (-1, 0) and SB == list(core))
    rC, exC, dC, SC = simulate(S1, 0, m - 1, (1, 0))
    okC = (exC == (m, 0) and dC == (1, 0) and SC == list(core))
    return c, rB, rC, okM and okB and okC

if __name__ == '__main__':
    from sim import B428, B810
    for b in (B428, B810):
        core = [row[1:-1] for row in b[1:-1]]
        print(interface(core), interface(b))
        w = wrap(core)
        print(w == b)
