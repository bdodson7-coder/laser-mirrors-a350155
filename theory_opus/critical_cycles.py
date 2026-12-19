"""Critical cycles of the free-return block automata.

(1) 2x2: replays four explicit visit cycles (A, its transpose B, C, its transpose D) with an
    independent simulator and proves that NO choice of position weights (u0,u1,v0,v1) can certify
    gamma < 3 + 2 sqrt 6 for 2x2 blocks (so the exact 2x2 certificate is optimal).
(2) 3x3: replays three explicit cycles (single input at position 2, 1, 0) and their transposes,
    derives the cycle matrix M3 = [[3,18,46],[2,9,18],[2,2,3]] and brackets rho(M3) exactly, so
    NO weights can certify gamma < rho(M3) = 19.7729287... for 3x3 blocks (Collatz-Wielandt).
A cycle is a walk in the free-return automaton that returns to its start state; the potentials of
any certificate cancel around it, so  sum_out weights <= gamma * sum_in weights  on every cycle.
"""
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent


def step(k, cells, port):
    """cells: dict complex->value. port: ('T'|'B'|'L'|'R', pos). Returns exit port, hits, new cells."""
    side, pos = port
    if side == "T": z, d = complex(pos, 0), 1j
    elif side == "B": z, d = complex(pos, k - 1), -1j
    elif side == "L": z, d = complex(0, pos), 1
    else: z, d = complex(k - 1, pos), -1
    g = dict(cells); h = 0
    while z in g:
        v = g[z]
        if v:
            d = d.conjugate() * (1j if v == 1 else -1j); g[z] = 3 - v; h += 1
        z += d
    x, y = int(z.real), int(z.imag)
    ex = ("T", x) if y < 0 else ("L", y) if x < 0 else ("R", y) if x >= k else ("B", x)
    return ex, h, g


def parse(k, rows):
    return {complex(c, r): ".\\/".index(rows[r][c]) for r in range(k) for c in range(k)}


def replay(k, rows, entries):
    cells = parse(k, rows)
    start = dict(cells)
    tally = {}
    for p in entries:
        ex, h, cells = step(k, cells, p)
        for q in (p, ex):
            tally[q] = tally.get(q, 0) + 1
    assert cells == start, "not a cycle"
    return tally


def transpose_rows(rows):
    k = len(rows)
    return ["".join(rows[c][r] for c in range(k)) for r in range(k)]


def transpose_entries(entries):
    sw = {"T": "L", "L": "T", "R": "B", "B": "R"}
    return [(sw[s], p) for s, p in entries]


if __name__ == "__main__":
    k = 2
    # cycle A: start state rows ['/\\', '\\/'], entries R0, B1, R1
    A = (["/\\", "\\/"], [("R", 0), ("B", 1), ("R", 1)])
    # cycle C: start state rows ['\\.', '\\/'], eight entries at B1
    C = (["\\.", "\\/"], [("B", 1)] * 8)
    B = (transpose_rows(A[0]), transpose_entries(A[1]))
    D = (transpose_rows(C[0]), transpose_entries(C[1]))
    vecs = {}
    for name, (rows, ent) in zip("ABCD", (A, B, C, D)):
        t = replay(k, rows, ent)
        vecs[name] = t
        ins = {q: c for q, c in t.items() if q[0] in "TL"}
        outs = {q: c for q, c in t.items() if q[0] in "RB"}
        print(f"cycle {name}: start {rows}, entries {ent}")
        print(f"    inputs {ins}   outputs {outs}")
    # A: in T1 ; out 2 R0 + 2 R1 + B1        -> gamma >= 1 + 2(u0+u1)/v1
    # B: in L1 ; out 2 B0 + 2 B1 + R1        -> gamma >= 1 + 2(v0+v1)/u1
    # C: in L0 ; out R0 + 4 R1 + 2 B0 + 8 B1 -> gamma >= (u0 + 4u1 + 2v0 + 8v1)/u0
    # D: in T0 ; out B0 + 4 B1 + 2 R0 + 8 R1 -> gamma >= (v0 + 4v1 + 2u0 + 8u1)/v0
    assert vecs["A"] == {("R", 0): 2, ("T", 1): 1, ("B", 1): 1, ("R", 1): 2}
    assert vecs["C"] == {("B", 1): 8, ("R", 1): 4, ("L", 0): 1, ("B", 0): 2, ("R", 0): 1}
    # a transposed cycle has the transposed port counts (T<->L, R<->B, same positions)
    sw = {"T": "L", "L": "T", "R": "B", "B": "R"}
    for X, Y in (("A", "B"), ("C", "D")):
        assert vecs[Y] == {(sw[q], i): c for (q, i), c in vecs[X].items()}
    # per position: inputs and outputs (rows + columns) of each cycle -> rows of M2
    M2 = [[0, 0], [0, 0]]
    for X in "AC":
        inp = [0, 0]; outp = [0, 0]
        for (q, i), c in vecs[X].items():
            (inp if q in "TL" else outp)[i] += c
        pos = inp.index(1)
        assert sum(inp) == 1
        M2[pos] = outp
    assert M2 == [[3, 12], [2, 3]], M2
    print("cycle matrix M2 =", M2, "(row = input position of the cycle, entries = outputs by position)")
    print()
    print("Optimality of 3+2sqrt6 for 2x2 blocks (any weights u0,u1,v0,v1 > 0):")
    print("  if gamma certifies, then (A)+(B):  2 s0 + 3 s1 <= gamma s1,  (C)+(D): 3 s0 + 12 s1 <= gamma s0,")
    print("  with s0 = u0+v0, s1 = u1+v1.  Multiply: (gamma-3)^2 s0 s1 >= 24 s0 s1  =>  gamma >= 3 + 2 sqrt6.")
    # numeric double check of the four ratios at the optimal weights
    import math
    u0 = v0 = math.sqrt(6); u1 = v1 = 1.0
    print("  ratios at weights (sqrt6,1):", 1 + 2 * (u0 + u1) / v1, (u0 + 4 * u1 + 2 * v0 + 8 * v1) / u0,
          " 3+2sqrt6 =", 3 + 2 * math.sqrt(6))

    # (2) 3x3: three explicit cycles (inputs at positions 2, 1, 0) and their transposes
    k = 3
    E = lambda s: [(t[0], int(t[1])) for t in s.split()]
    cyc3 = {
        2: (["..\\", "..\\", "../"], E("R0 B2 R1 R2")),
        1: (["/\\\\", "\\.\\", "///"], E("R1 B2 R2 R1 B2 R2 B2 B2 B2 B2 B2 R2 R1 B2 R2")),
        0: (["\\//", "/.\\", "///"], E("R1 B2 R2 B2 B2 B2 B2 B2 B2 B1 B2 R2 B2 B2 B2 B2 B2 B2 B2 B1 "
                                        "B2 R2 R1 B2 R2 B2 B2 B2 B2 B2 R2 B1 B2 R2")),
    }
    M = [[0] * k for _ in range(k)]
    for pos, (rows, ent) in sorted(cyc3.items()):
        for label, (rr, ee) in (("", (rows, ent)), ("transpose ", (transpose_rows(rows), transpose_entries(ent)))):
            t = replay(k, rr, ee)
            inp = [0] * k; outp = [0] * k
            for (s, x), c in t.items():
                (inp if s in "TL" else outp)[x] += c
            print(f"3x3 {label}cycle (input position {pos}): start {rr}, {len(ee)} visits: inputs by position {inp}, outputs by position {outp}")
            assert inp == [1 if i == pos else 0 for i in range(k)]
            M[pos] = outp
    print("cycle matrix M3 =", M)
    import numpy as np
    ev = max(np.linalg.eigvals(np.array(M, dtype=float)).real)
    # characteristic polynomial (exact integers)
    a, b, c_ = M[0]; d, e, f = M[1]; g, h, i = M[2]
    c2 = -(a + e + i)
    c1 = a * e + a * i + e * i - b * d - c_ * g - f * h
    c0 = -(a * (e * i - f * h) - b * (d * i - f * g) + c_ * (d * h - e * g))
    print(f"char poly: x^3 + ({c2}) x^2 + ({c1}) x + ({c0});  rho(M3) = {ev!r};  rho^(1/3) = {ev ** (1 / 3)!r}")
    assert (c2, c1, c0) == (-15, -101, 131)
    # rigorous bracket of the largest root with exact rationals
    from fractions import Fraction as Fr
    P = lambda x: x ** 3 - 15 * x ** 2 - 101 * x + 131
    lo, hi = Fr(197729287, 10 ** 7), Fr(197729289, 10 ** 7)
    assert P(lo) < 0 < P(hi)
    print(f"largest root in ({float(lo)}, {float(hi)}) (sign change of the exact polynomial)")
    print("=> every 3x3 certificate has gamma >= rho(M3) > 19.7729287, so the 3x3 base is >= 2.704106;")
    print("   the verified certificate has gamma = 19.773, base 2.704109.")
