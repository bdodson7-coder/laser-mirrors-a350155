"""Growth rates of the per-cell (Astra) recurrences and of the exact per-cell LP.

(1) Single-corner sweep  R <= L + 2U + 1, D <= U + 2L + 1  from the top-left corner (all boundary
    caps = 2): the cap on the far corner edge grows like 9^n / sqrt(n)  (exact path-count formula
    sum_r C(n-1,r)^2 4^r  ~ (1+sqrt4)^(2n)), NOT (1+sqrt2)^(2n).
(2) Four-corner minimum of the four single-corner sweeps, and the full 8-inequality fixpoint
    (Astra/Opus flow bound, here with every boundary cap = 2 and no exit conditioning):
    total grows like 3^n.
(3) Exact per-cell LP (every cell a mirror, alternation |#'/' - #'\\'| <= 1, edge consistency,
    boundary = entry + one exit): optimum grows like 3^n as well, so no argument built only from
    single-cell facts can beat base 3.
"""
import math
import numpy as np


def single_corner(n, bcap=2):
    x = np.zeros((n, n), dtype=object); y = np.zeros((n, n), dtype=object)
    for i in range(n):
        for j in range(n):
            L = x[i, j - 1] if j else bcap
            U = y[i - 1, j] if i else bcap
            x[i, j] = L + 2 * U + 1
            y[i, j] = U + 2 * L + 1
    return x, y


def four_corner_total(n, bcap=2):
    """sum over cells of min over the 4 sweeps of (cap on visits of that cell)."""
    caps = []
    for rot in range(4):
        x, y = single_corner(n, bcap)
        # visits bound from this sweep at cell = (L+U+R+D)/2 with R,D from sweep and L,U inputs
        V = np.zeros((n, n), dtype=object)
        for i in range(n):
            for j in range(n):
                L = x[i, j - 1] if j else bcap
                U = y[i - 1, j] if i else bcap
                V[i, j] = (L + U + x[i, j] + y[i, j]) // 2
        V = np.rot90(V, -rot)  # orient the sweep from each corner (shape-symmetric)
        caps.append(V)
    tot = 0
    for i in range(n):
        for j in range(n):
            tot += min(c[i, j] for c in caps)
    return tot


def fixpoint_total(n, bcap=2, iters=400):
    """Iterate all 8 per-cell inequalities (k in [-1,1]) to a fixpoint; return sum of min(U+D, L+R)."""
    INF = 10 ** 30
    H = np.full((n, n + 1), INF, dtype=object)  # H[i,j] = vertical edge left of cell (i,j)
    Vv = np.full((n + 1, n), INF, dtype=object)  # Vv[i,j] = horizontal edge above cell (i,j)
    H[:, 0] = bcap; H[:, n] = bcap; Vv[0, :] = bcap; Vv[n, :] = bcap
    for _ in range(iters):
        ch = False
        for i in range(n):
            for j in range(n):
                U, D, L, R = Vv[i, j], Vv[i + 1, j], H[i, j], H[i, j + 1]
                nR = min(R, L + 2 * U + 1, L + 2 * D + 1)
                nL = min(L, R + 2 * U + 1, R + 2 * D + 1)
                nD = min(D, U + 2 * L + 1, U + 2 * R + 1)
                nU = min(U, D + 2 * L + 1, D + 2 * R + 1)
                if (nR, nL, nD, nU) != (R, L, D, U):
                    ch = True
                    H[i, j + 1], H[i, j], Vv[i + 1, j], Vv[i, j] = nR, nL, nD, nU
        if not ch:
            break
    tot = 0
    for i in range(n):
        for j in range(n):
            tot += min(Vv[i, j] + Vv[i + 1, j], H[i, j] + H[i, j + 1])
    return tot


def percell_lp(n):
    """Max total visits of the exact per-cell LP over all-mirror boards; entry at top of column 0
    (corner), exit anywhere. Returns optimum."""
    from scipy.optimize import linprog
    from scipy.sparse import lil_matrix
    # variables: per cell a,b,c,d (4 n^2), horizontal edges h[i][j] j=0..n, vertical v[i][j] i=0..n
    nc = 4 * n * n
    hidx = lambda i, j: nc + i * (n + 1) + j
    vidx = lambda i, j: nc + n * (n + 1) + i * n + j
    nv = nc + 2 * n * (n + 1)
    rows = []
    A = lil_matrix((4 * n * n + 1 + 2, nv)); b = []
    r = 0
    for i in range(n):
        for j in range(n):
            a, bb, c, d = [4 * (i * n + j) + t for t in range(4)]
            for (e, vars_) in [(vidx(i, j), (a, d)), (hidx(i, j + 1), (a, bb)), (vidx(i + 1, j), (bb, c)), (hidx(i, j), (c, d))]:
                A[r, e] = 1; A[r, vars_[0]] -= 1; A[r, vars_[1]] -= 1; b.append(0); r += 1
    # boundary total = 2, entry edge >= 1 handled by bounds
    for i in range(n):
        A[r, hidx(i, 0)] = 1; A[r, hidx(i, n)] = 1
    for j in range(n):
        A[r, vidx(0, j)] = 1; A[r, vidx(n, j)] = 1
    b.append(2); r += 1
    Aeq = A[:r].tocsr(); beq = np.array(b, dtype=float)
    # alternation |b + d - a - c| <= 1
    Ai = lil_matrix((2 * n * n, nv)); bi = []
    for t in range(n * n):
        a, bb, c, d = 4 * t, 4 * t + 1, 4 * t + 2, 4 * t + 3
        Ai[2 * t, bb] = 1; Ai[2 * t, d] = 1; Ai[2 * t, a] = -1; Ai[2 * t, c] = -1; bi.append(1)
        Ai[2 * t + 1, bb] = -1; Ai[2 * t + 1, d] = -1; Ai[2 * t + 1, a] = 1; Ai[2 * t + 1, c] = 1; bi.append(1)
    bounds = [(0, None)] * nv
    bounds[vidx(0, 0)] = (1, None)  # entry through the top of cell (0,0)
    obj = np.zeros(nv); obj[:nc] = -1.0  # maximise total visits = sum(a+b+c+d)
    res = linprog(obj, A_ub=Ai.tocsr(), b_ub=np.array(bi, dtype=float), A_eq=Aeq, b_eq=beq,
                  bounds=bounds, method="highs")
    assert res.status == 0, res.message
    return -res.fun


if __name__ == "__main__":
    print("(1) single-corner sweep, cap on the edge at the far corner (right side of cell (n-1,n-1))")
    prev = None
    for n in (5, 10, 20, 40, 80):
        x, y = single_corner(n)
        v = x[n - 1, n - 1]
        print(f"   n={n:3d}: cap = {float(v):.4e}   cap^(1/n) = {float(v) ** (1 / n):.4f}   "
              f"cap*sqrt(n)/9^n = {float(v) * math.sqrt(n) / 9 ** n:.4f}")
    print("(2) four-corner minimum (visit caps) and full 8-inequality fixpoint: total / 3^n")
    for n in (5, 7, 10, 14, 20, 28):
        t4 = four_corner_total(n)
        fp = fixpoint_total(n) if n <= 20 else None
        print(f"   n={n:3d}: 4-corner total/3^n = {t4 / 3 ** n:.4f}" + (f"   fixpoint total/3^n = {fp / 3 ** n:.4f}" if fp else ""))
    print("(3) exact per-cell LP (all-mirror board, corner entry): optimum, ratio to 3^n, successive ratio")
    prev = None
    for n in range(2, 15):
        v = percell_lp(n)
        print(f"   n={n:3d}: LP = {v:12.2f}   LP/3^n = {v / 3 ** n:.4f}" + (f"   LP(n)/LP(n-1) = {v / prev:.4f}" if prev else ""))
        prev = v
