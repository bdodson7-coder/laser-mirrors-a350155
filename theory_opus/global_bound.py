"""Assemble the global upper bounds from the verified block certificates and tabulate them.

Bounds (all rigorous, see THEOREM.md):
  Thm A (cells, elementary):   a(n) <= (5*3^n - 2n^2 - 4n - 7)/2
  Thm B (2x2 blocks, exact):   gamma = 3 + 2 sqrt6        alpha = sqrt(gamma)       = 2.81050
  Thm C (3x3 blocks):          gamma = certified p/q      alpha = gamma^(1/3)       ~ 2.7042
General k x k bound with certificate (gamma, w, E, theta, H), m = ceil(n/k):
  a(n) <= theta*(1 + sum_K X_K) + H*m^2,  X_K <= min(Phi_K, Phi'_{K+1}) / w_min,
  Phi_K  <= gamma*(Phi_{K-1}  + beta_K)  + E*n_K      (top-left sweep over block antidiagonals)
  Phi'_K <= gamma*(Phi'_{K+1} + beta'_K) + E*n_K      (bottom-right sweep)
and the closed form  a(n) <= theta + H m^2 + (theta/w_min) gamma^m [2 w_max/(gamma-1) + 2 E gamma/(gamma-1)^3].
The exact bound maximises over every entry column and every exit edge.

Also re-checks every inequality of the assembly on real trajectories (record boards and random
boards, padded with empty cells to a multiple of k).
"""
import math, random, sys
from fractions import Fraction as F
from pathlib import Path
from common import simulate, port_counts, witness_boards, parse_board
from verify_certificates import check_rational, CERT_DIR
from percell_bound import theorem_A_bound, KNOWN, LOWER, kb_lower

# ---------------------------------------------------------------- certificates
def load(name):
    r = check_rational(CERT_DIR / name)  # re-verifies the certificate exactly
    W = [F(x) for x in r["weights"]]
    return {"k": r["k"], "gamma": r["gamma"], "w": W, "E": r["E"], "theta": r["theta"], "H": r["H"],
            "name": name}


def exact_2x2_cert(theta, H):
    """Optimal 2x2 certificate over Q(sqrt6) (verified by verify_certificates.check_exact_2x2),
    rounded UP to rationals (the bound is increasing in gamma, w_max, E and decreasing in w_min)."""
    s6_up = F(24494898, 10 ** 7)          # sqrt6 < 2.4494898
    assert s6_up * s6_up > 6
    gamma = 3 + 2 * s6_up                  # >= 3 + 2 sqrt6
    E = 12 + 4 * s6_up                     # = gamma * spread(phi) = (3+2s6)(4/5)(1+s6) = 12 + 4 s6
    return {"k": 2, "gamma": gamma, "w": [s6_up, F(1)], "E": E, "theta": theta, "H": H,
            "name": "2x2 exact (3+2sqrt6, rounded up)"}


# ---------------------------------------------------------------- the bound
def block_bound(n, c, return_parts=False):
    k, g, W, E, th, H = c["k"], c["gamma"], c["w"], c["E"], c["theta"], c["H"]
    m = -(-n // k)
    N = k * m
    KK = 2 * m - 1
    nK = [min(K + 1, 2 * m - 1 - K) for K in range(KK)]
    wmin = min(W)
    # boundary ports: (side, block antidiagonal, TL weight, BR weight)
    tl, br = [], []
    for col in range(N):
        J, j = divmod(col, k)
        tl.append(("T", col, J, W[j]))                 # top edge, TL input
        br.append(("B", col, (m - 1) + J, W[k - 1 - j]))  # bottom edge, BR input (reversed weights)
    for row in range(N):
        I, i = divmod(row, k)
        tl.append(("L", row, I, W[i]))
        br.append(("R", row, I + (m - 1), W[k - 1 - i]))
    best = None
    for entry in tl[:N]:  # entry = top edge of some column
        for ex in tl + br:
            beta = [F(0)] * KK
            betap = [F(0)] * KK
            beta[entry[2]] += entry[3]
            if ex[0] in "TL":
                beta[ex[2]] += ex[3]
            else:
                betap[ex[2]] += ex[3]
            Phi = [F(0)] * KK
            for K in range(KK):
                Phi[K] = g * ((Phi[K - 1] if K else 0) + beta[K]) + E * nK[K]
            Php = [F(0)] * KK
            for K in range(KK - 1, -1, -1):
                Php[K] = g * ((Php[K + 1] if K < KK - 1 else 0) + betap[K]) + E * nK[K]
            X = sum(min(Phi[K], Php[K + 1]) for K in range(KK - 1)) / wmin
            val = th * (1 + X) + H * m * m
            if best is None or val > best:
                best = val
    return best


def closed_form(n, c):
    k, g, W, E, th, H = c["k"], c["gamma"], c["w"], c["E"], c["theta"], c["H"]
    m = -(-n // k)
    C = th / min(W) * (2 * max(W) / (g - 1) + 2 * E * g / (g - 1) ** 3)
    return th + H * m * m + C * g ** m, C


# ---------------------------------------------------------------- checks on real trajectories
def check_assembly(g, n, col, c):
    """Pad to N = k*ceil(n/k) with empty cells (right/bottom), simulate, verify every step."""
    k, gam, W, E, th, H = c["k"], c["gamma"], c["w"], c["E"], c["theta"], c["H"]
    m = -(-n // k); N = k * m
    G = [0] * (N * N)
    for r in range(n):
        for cc in range(n):
            G[r * N + cc] = g[r * n + cc]
    h, vis = simulate(G, N, col, record=True)
    h0 = simulate(g, n, col)
    assert h == h0, "padding changed the hit count"
    cnt = port_counts(N, vis)
    Out = {}; In = {}; Outp = {}; Inp = {}; bvis = {}; bh = {}
    for I in range(m):
        for J in range(m):
            o = i_ = op = ip = F(0)
            for t in range(k):
                rR = cnt[(I * k + t, J * k + k - 1)]["R"]; rL = cnt[(I * k + t, J * k)]["L"]
                cB = cnt[(I * k + k - 1, J * k + t)]["D"]; cT = cnt[(I * k, J * k + t)]["U"]
                o += W[t] * (rR + cB); i_ += W[t] * (rL + cT)
                op += W[k - 1 - t] * (rL + cT); ip += W[k - 1 - t] * (rR + cB)   # rotated frame
            Out[I, J], In[I, J], Outp[I, J], Inp[I, J] = o, i_, op, ip
            assert o <= gam * i_ + E, ("block lemma TL", I, J)
            assert op <= gam * ip + E, ("block lemma BR", I, J)
    # block visits and hits per block
    total_bv = 0
    for I in range(m):
        for J in range(m):
            ports = 0
            for t in range(k):
                ports += cnt[(I * k + t, J * k + k - 1)]["R"] + cnt[(I * k + t, J * k)]["L"]
                ports += cnt[(I * k + k - 1, J * k + t)]["D"] + cnt[(I * k, J * k + t)]["U"]
            assert ports % 2 == 0
            bvis[I, J] = ports // 2
            total_bv += ports // 2
            hb = sum(1 for (r, cc, a, b, v) in vis if r // k == I and cc // k == J and v)
            assert hb <= th * bvis[I, J] + H, ("hits certificate", I, J)
    # cut counts and Phi recursion
    KK = 2 * m - 1
    Phi = [sum(Out[I, K - I] for I in range(m) if 0 <= K - I < m) for K in range(KK)]
    Php = [sum(Outp[I, K - I] for I in range(m) if 0 <= K - I < m) for K in range(KK)]
    X = []
    for K in range(KK - 1):
        x = 0
        for I in range(m):
            J = K - I
            if not (0 <= J < m): continue
            for t in range(k):
                if J + 1 < m: x += cnt[(I * k + t, J * k + k - 1)]["R"]
                if I + 1 < m: x += cnt[(I * k + k - 1, J * k + t)]["D"]
        X.append(x)
        assert min(W) * x <= Phi[K] and min(W) * x <= Php[K + 1]
    assert total_bv == 1 + sum(X), (total_bv, sum(X))
    assert h <= th * total_bv + H * m * m
    assert h <= block_bound(n, c) if n <= 9 else True
    return h


if __name__ == "__main__":
    c2r = load("cert_k2_g8_1.json")
    names3 = sorted(p.name for p in CERT_DIR.glob("cert_k3_g*.json"))
    c3 = min((load(nm) for nm in names3), key=lambda c: c["gamma"])
    c2 = exact_2x2_cert(c2r["theta"], c2r["H"])
    c1 = load("cert_k1_g3_1.json")
    certs = [("cells (k=1)", c1), ("2x2 exact", c2), ("2x2 gamma=8", c2r), (f"3x3 gamma={c3['gamma']}", c3)]
    # sanity checks of the assembly
    rng = random.Random(7)
    for label, c in certs:
        tested = 0
        for n, p, exp in witness_boards():
            g, n2, col = parse_board(p)
            assert check_assembly(g, n2, col, c) == exp
            tested += 1
        for n in (4, 5, 6, 7, 8, 9):
            for _ in range(60):
                g = [rng.choice((0, 1, 2, 1, 2)) for _ in range(n * n)]
                check_assembly(g, n, rng.randrange(n), c)
                tested += 1
        print(f"assembly checks passed for {label}: {tested} trajectories (record boards + random)")
    print()
    for label, c in certs:
        k = c["k"]; g = c["gamma"]
        alpha = float(g) ** (1.0 / k)
        _, C = closed_form(k, c)
        print(f"{label:22s}: gamma <= {float(g):.7f}, alpha = gamma^(1/{k}) = {alpha:.6f},  closed form "
              f"a(n) <= {float(c['theta'])} + {float(c['H'])}*m^2 + {float(C):.3f}*gamma^m, m=ceil(n/{k})")
    print()
    hdr = f"{'n':>3} {'a(n)':>9} | {'Thm A (3^n)':>12} | {'2x2 exact':>12} | {'3x3':>12} | best"
    print(hdr); print("-" * len(hdr))
    rows = []
    for n in range(1, 16):
        A = theorem_A_bound(n)
        assert A == F(5 * 3 ** n - 2 * n * n - 4 * n - 7, 2)
        B2 = block_bound(n, c2); B3 = block_bound(n, c3)
        kn = KNOWN.get(n, LOWER.get(n, kb_lower(n)))
        tag = "=" if n in KNOWN else ">="
        best = min(A, B2, B3)
        assert kn <= best
        rows.append((n, kn, A, B2, B3))
        print(f"{n:>3} {tag + str(kn):>9} | {math.floor(A):>12} | {math.floor(B2):>12} | {math.floor(B3):>12} | {math.floor(best)}")
    # crossover: smallest n from which the block bounds beat Theorem A
    for label, c in certs[1:]:
        for n in range(2, 400):
            A = F(5 * 3 ** n - 2 * n * n - 4 * n - 7, 2)
            if closed_form(n, c)[0] < A and all(closed_form(t, c)[0] < F(5 * 3 ** t - 2 * t * t - 4 * t - 7, 2) for t in range(n, n + 30)):
                print(f"{label}: closed form beats Theorem A for all checked n >= {n}")
                break
