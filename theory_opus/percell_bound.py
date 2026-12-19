"""Theorem A (elementary, base 3): staircase-cut bound from the single-cell alternation lemma.

Lemma 1: for every cell X and every pair of adjacent sides {P,Q}:  visits(X) <= 2(N(P)+N(Q)) + eps,
         eps = 1 only for a mirror whose initial orientation pairs the two opposite sides.
Lemma 2: with A_k = {(i,j): i+j=k}, D_k = crossings into A_k through left/top sides,
         D'_k = crossings out of A_k through right/bottom sides:
             D'_k <= 3 D_k + 2 mu_k,   D'_k ... and symmetrically D_k <= 3 D'_k + 2 mu_k,
         and D_{k+1} = D'_k - beta'_k + beta_{k+1}  (beta = board-boundary crossings).
This script
  (1) checks Lemma 1 and Lemma 2 on every record board and on many random boards (all four corner
      orientations), and exhaustively for n = 2, 3 (all boards, all entry columns);
  (2) computes the exact maximum of the Theorem-A bound over entry/exit positions for n = 1..15,
      and checks the closed form  a(n) <= (3^(n+1) - 1)/2 ... (whichever closed form is printed).
"""
import itertools, random, sys
from fractions import Fraction
from common import simulate, port_counts, witness_boards, parse_board

OPP = {"U": "D", "D": "U", "L": "R", "R": "L"}
PAIRS = [("L", "U"), ("U", "R"), ("R", "D"), ("D", "L")]


def eps(v, P, Q):
    """+1 allowance of Lemma 1 for a cell with initial value v (0 empty, 1 '\\', 2 '/')."""
    if v == 0:
        return 0
    # visits avoiding P,Q use the opposite pair; that pair is '/'-type for {R,D},{L,U}
    opp = {OPP[P], OPP[Q]}
    slash_pair = opp in ({"R", "D"}, {"L", "U"})
    return 1 if (slash_pair and v == 2) or ((not slash_pair) and v == 1) else 0


def check_board(g, n, col):
    h, vis = simulate(g, n, col, record=True)
    cnt = port_counts(n, vis)
    # Lemma 1, all cells, all four pairs
    for (r, c), d in cnt.items():
        V = sum(d.values()) // 2
        assert 2 * V == sum(d.values())
        for P, Q in PAIRS:
            assert V <= 2 * (d[P] + d[Q]) + eps(g[r * n + c], P, Q), ((r, c), P, Q, d)
    # Lemma 2 in both diagonal directions and both orientations
    for flip in (False, True):  # flip = mirror left-right (uses the other diagonal family)
        def cc(r, c):
            return (r, n - 1 - c) if flip else (r, c)
        Din = [0] * (2 * n - 1)
        Dout = [0] * (2 * n - 1)
        mu = [0] * (2 * n - 1)
        for r in range(n):
            for c in range(n):
                rr, c2 = cc(r, c)  # coordinates in the (possibly reflected) frame
                k = rr + c2
                d = cnt[(r, c)]
                left, right = ("R", "L") if flip else ("L", "R")
                Din[k] += d["U"] + d[left]
                Dout[k] += d["D"] + d[right]
                v = g[r * n + c]
                if flip:
                    v = {0: 0, 1: 2, 2: 1}[v]  # reflection swaps mirror types
                mu[k] += 1 if v == 2 else 0
        for k in range(2 * n - 1):
            assert Dout[k] <= 3 * Din[k] + 2 * mu[k], ("TL", flip, k)
            assert Din[k] <= 3 * Dout[k] + 2 * mu[k], ("BR", flip, k)
    return h, len(vis)


def theorem_A_bound(n):
    """Max over entry column and exit edge of the Theorem A bound on the number of visits.
    Worst case mu_k = |A_k| (all cells '/' mirrors). Uses exact integers.
    For each k: visits(A_k) <= min(2 F_k + mu_k, 2 G_k + mu_k, (F_k + G_k)/2)
    where F_k bounds D_k (from the top-left) and G_k bounds D'_k (from the bottom-right)."""
    K = 2 * n - 1
    size = [min(k + 1, 2 * n - 1 - k) for k in range(K)]
    # boundary edges: top/left edges sit at antidiagonal k for cells (0,k) [top] and (k,0) [left]
    tl_edges = [("T", j, j) for j in range(n)] + [("Lb", i, i) for i in range(n)]
    br_edges = [("Bb", j, (n - 1) + j) for j in range(n)] + [("Rb", i, i + (n - 1)) for i in range(n)]
    all_edges = tl_edges + br_edges
    best = 0
    for c in range(n):  # entry = top side of cell (0,c), antidiagonal c, a TL edge
        for ex in all_edges:  # exit edge (may coincide with the entry edge)
            beta = [0] * K
            betap = [0] * K
            beta[c] += 1
            if ex in tl_edges:
                beta[ex[2]] += 1
            else:
                betap[ex[2]] += 1
            F = [0] * K
            for k in range(K):
                prev = 0 if k == 0 else 3 * F[k - 1] + 2 * size[k - 1] - betap[k - 1]
                # D_k <= D'_{k-1} - beta'_{k-1} + beta_k ,  D'_{k-1} <= 3 D_{k-1} + 2 mu_{k-1}
                F[k] = max(0, prev) + beta[k]
            G = [0] * K
            for k in range(K - 1, -1, -1):
                prev = 0 if k == K - 1 else 3 * G[k + 1] + 2 * size[k + 1] - beta[k + 1]
                G[k] = max(0, prev) + betap[k]
            tot = Fraction(0)
            for k in range(K):
                tot += min(Fraction(2 * F[k] + size[k]), Fraction(2 * G[k] + size[k]),
                           Fraction(F[k] + G[k], 2))
            best = max(best, tot)
    return best


KNOWN = {1: 1, 2: 6, 3: 18, 4: 49, 5: 120, 6: 233}
LOWER = {7: 472, 8: 810, 9: 1768}


def kb_lower(n):
    """Kamenetsky-Butin construction lower bound (OEIS A350155)."""
    return 7 * 2 ** (n - 1) - 2 * n - 6 if n % 2 else 13 * 2 ** (n - 2) - 2 * n - 6


if __name__ == "__main__":
    # (1a) record boards
    for n, p, exp in witness_boards():
        g, n2, col = parse_board(p)
        h, V = check_board(g, n2, col)
        assert h == exp
        print(f"record board n={n}: hits={h}, visits={V}: Lemma 1 and Lemma 2 hold (all orientations)")
    # (1b) exhaustive n = 1,2,3 (every board, every entry column)
    for n in (1, 2, 3):
        mx = 0
        for g in itertools.product((0, 1, 2), repeat=n * n):
            for col in range(n):
                h, V = check_board(list(g), n, col)
                mx = max(mx, h)
        print(f"exhaustive n={n}: all {3 ** (n * n) * n} (board, entry) pairs satisfy the lemmas; max hits = {mx}")
    # (1c) random boards
    rng = random.Random(1)
    for n in (4, 5, 6, 7, 8, 9, 10):
        for _ in range(400):
            g = [rng.choice((0, 1, 2, 1, 2)) for _ in range(n * n)]
            check_board(g, n, rng.randrange(n))
    print("random boards n=4..10 (2800 boards): lemmas hold")
    # (2) Theorem A bound table
    print()
    # theorem_A_bound maximises the Lemma 2 recursion over every entry column and exit edge; it must
    # equal the closed form (5*3^n - 2n^2 - 4n - 7)/2 of Theorem A.
    print(f"{'n':>3} {'a(n) known/lower':>18} {'Thm A (exact max)':>18} {'(5*3^n-2n^2-4n-7)/2':>20} {'bound/3^n':>10}")
    for n in range(1, 16):
        b = theorem_A_bound(n)
        cf = Fraction(5 * 3 ** n - 2 * n * n - 4 * n - 7, 2)
        kn = KNOWN.get(n, LOWER.get(n, kb_lower(n)))
        tag = "=" if n in KNOWN else ">="
        assert b == cf, (n, b, cf)
        assert kn <= b
        print(f"{n:>3} {tag + str(kn):>18} {str(b):>18} {str(cf):>20} {float(b) / 3 ** n:>10.4f}")
    print("Theorem A closed form = exact maximum of the bound for n = 1..15; bound/3^n -> 5/2")
