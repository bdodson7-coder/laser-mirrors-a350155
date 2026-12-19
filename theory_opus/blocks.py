"""k x k block automaton with free returns (builder used by make_certificates.py).

State of a block: base-3 code over its k*k cells in row-major order (digit 0 empty, 1 '\\', 2 '/').
Ports (index order):  T_0..T_{k-1}, L_0..L_{k-1}, R_0..R_{k-1}, B_0..B_{k-1}
   T_j = top side of cell (0,j)      L_i = left side of cell (i,0)
   R_i = right side of cell (i,k-1)  B_j = bottom side of cell (k-1,j)
A transition = one visit: the beam enters through port p in state s, runs inside the block with the
usual reflect-then-flip rule until it leaves through port q; the block is then in state s2.
`hits` = number of mirror hits during that visit.
Inputs of the top-left sweep are T and L ports, outputs are R and B ports.
"""
import numpy as np


def port_names(k):
    return [f"T{j}" for j in range(k)] + [f"L{i}" for i in range(k)] + \
           [f"R{i}" for i in range(k)] + [f"B{j}" for j in range(k)]


def port_kind_pos(k):
    """For each port index: (kind, position), kind in 'in'/'out'."""
    out = []
    for name in port_names(k):
        side, pos = name[0], int(name[1:])
        out.append(("in" if side in "TL" else "out", pos))
    return out


def build(k):
    ncell = k * k
    N = 3 ** ncell
    P = 4 * k
    pw = [3 ** t for t in range(ncell)]
    starts = [(0, j, 1, 0) for j in range(k)] + [(i, 0, 0, 1) for i in range(k)] + \
             [(i, k - 1, 0, -1) for i in range(k)] + [(k - 1, j, -1, 0) for j in range(k)]
    nxt = np.zeros((N, P), dtype=np.int64)
    qout = np.zeros((N, P), dtype=np.int64)
    hits = np.zeros((N, P), dtype=np.int64)
    for code in range(N):
        g0 = [(code // pw[t]) % 3 for t in range(ncell)]
        for p, (r, c, dr, dc) in enumerate(starts):
            g = g0[:]
            h = 0
            steps = 0
            while 0 <= r < k and 0 <= c < k:
                t = r * k + c
                v = g[t]
                if v == 1:
                    dr, dc = dc, dr
                    g[t] = 2
                    h += 1
                elif v == 2:
                    dr, dc = -dc, -dr
                    g[t] = 1
                    h += 1
                r += dr
                c += dc
                steps += 1
                if steps > 4 * ncell * (2 ** ncell) + 10:
                    raise RuntimeError("visit does not terminate")  # impossible by reversibility
            if r < 0:
                q = c
            elif c < 0:
                q = k + r
            elif c >= k:
                q = 2 * k + r
            else:
                q = 3 * k + c
            nxt[code, p] = sum(g[t] * pw[t] for t in range(ncell))
            qout[code, p] = q
            hits[code, p] = h
    return nxt, qout, hits
