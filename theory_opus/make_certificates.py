"""Produce exact certificates for the k x k block lemma (k = 1, 2, 3).

Block lemma (top-left orientation).  Weights w_0..w_{k-1} > 0 are attached to port positions
(row index for L/R ports, column index for T/B ports).  For one block and ANY finite sequence of
visits (free returns), with Out = sum_i w_i R_i + sum_j w_j B_j and In = sum_i w_i L_i + sum_j w_j T_j
(port crossing counts):
          Out <= gamma * In + E .
Certificate: integers p, q (gamma = p/q), integer weights W, integer potentials psi on all 3^(k^2)
states with   q*Out_e - p*In_e <= psi(s2) - psi(s)   for every transition e: s -> s2.
Then summing along any walk:  q*Out - p*In <= max psi - min psi  =>  E = (max psi - min psi)/q.

Hits certificate: rational theta = tn/td and integer chi with  td*hits_e - tn <= chi(s2) - chi(s),
so hits(block) <= theta * visits(block) + (max chi - min chi)/td.

k = 2 additionally gets an exact certificate over Q(sqrt 6) for the optimal gamma = 3 + 2 sqrt 6.
"""
import json, math, sys, time
from fractions import Fraction
import numpy as np
from blocks import build, port_kind_pos, port_names
from common import HERE

CERT_DIR = HERE / "certificates"


def edge_arrays(k):
    nxt, qout, hits = build(k)
    N, P = nxt.shape
    src = np.repeat(np.arange(N, dtype=np.int64), P)
    pin = np.tile(np.arange(P, dtype=np.int64), N)
    dst = nxt.reshape(-1)
    pout = qout.reshape(-1)
    h = hits.reshape(-1)
    return N, P, src, dst, pin, pout, h


def int_longest_path(N, src, dst, c, max_iter=None):
    """Exact integer Bellman-Ford for longest walks (virtual source -> every node with weight 0).
    Returns potentials psi with psi[dst] >= psi[src] + c on every edge, or None if a positive cycle."""
    psi = np.zeros(N, dtype=object)  # Python ints: exact
    srcl, dstl, cl = src.tolist(), dst.tolist(), [int(x) for x in c.tolist()]
    E = len(srcl)
    order = sorted(range(E), key=lambda e: srcl[e])
    max_iter = max_iter or (N + 2)
    for it in range(max_iter):
        changed = False
        for e in order:
            val = psi[srcl[e]] + cl[e]
            if val > psi[dstl[e]]:
                psi[dstl[e]] = val
                changed = True
        if not changed:
            return [int(x) for x in psi], it
    return None, max_iter


def int_longest_path_np(N, src, dst, c, max_iter=100000, init=None):
    """Vectorised version (int64, magnitudes checked) used for speed on k = 3.
    Optional warm start `init` (any integer vector): relaxations only raise values, and the
    result is a fixpoint, i.e. a valid potential, whatever the start."""
    psi = np.zeros(N, dtype=np.int64) if init is None else np.array(init, dtype=np.int64)
    assert np.abs(c).max() < 2 ** 40
    for it in range(max_iter):
        cand = psi[src] + c
        new = psi.copy()
        np.maximum.at(new, dst, cand)
        if np.array_equal(new, psi):
            assert np.abs(psi).max() < 2 ** 60
            return psi, it
        psi = new
    return None, max_iter


def out_in_counts(k, pin, pout):
    """Per edge and per position: number of output ports and input ports used (0,1,2)."""
    kp = port_kind_pos(k)
    E = len(pin)
    outc = np.zeros((E, k), dtype=np.int64)
    inc = np.zeros((E, k), dtype=np.int64)
    for arr in (pin, pout):
        kinds = np.array([1 if kp[p][0] == "out" else 0 for p in range(4 * k)])[arr]
        pos = np.array([kp[p][1] for p in range(4 * k)])[arr]
        for t in range(k):
            outc[:, t] += ((kinds == 1) & (pos == t))
            inc[:, t] += ((kinds == 0) & (pos == t))
    return outc, inc


def lp_weights(k, N, src, dst, outc, inc, gamma):
    """LP: find weights (sum 1, >= 0) and real potentials certifying gamma. Returns weights or None."""
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix
    E = len(src)
    ar = np.arange(E)
    rows, cols, vals = [], [], []
    for t in range(k):
        coef = outc[:, t] / gamma - inc[:, t]
        nz = coef != 0
        rows.append(ar[nz]); cols.append(np.full(nz.sum(), t)); vals.append(coef[nz])
    rows += [ar, ar]; cols += [k + src, k + dst]; vals += [np.ones(E), -np.ones(E)]
    A = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                   shape=(E, k + N)).tocsr()
    Aeq = np.zeros((1, k + N)); Aeq[0, :k] = 1
    res = linprog(np.zeros(k + N), A_ub=A, b_ub=np.zeros(E), A_eq=Aeq, b_eq=[1.0],
                  bounds=[(1e-6, None)] * k + [(None, None)] * N, method="highs")
    return (res.x[:k], res.x[k:]) if res.status == 0 else None


def rational_certificate(k, data, p, q, W, init=None):
    N, P, src, dst, pin, pout, h = data
    outc, inc = out_in_counts(k, pin, pout)
    Wv = np.array(W, dtype=np.int64)
    c = q * (outc @ Wv) - p * (inc @ Wv)
    if N > 100:
        psi, it = int_longest_path_np(N, src, dst, c, init=init)
    else:
        psi, it = int_longest_path(N, src, dst, c)
    if psi is None:
        return None
    psi = [int(x) for x in psi]
    psi = [x - min(psi) for x in psi]
    return {"k": k, "gamma_p": p, "gamma_q": q, "weights": [int(x) for x in W], "psi": psi,
            "spread_psi": max(psi) - min(psi), "bf_iterations": int(it)}


def theta_certificate(k, data, tn, td, init=None, max_iter=5000):
    """Integer chi with td*h_e - tn <= chi(s2) - chi(s).  Started from zero (init=None), Bellman-Ford
    returns the least such chi >= 0, whose spread max(0, heaviest walk) is the smallest possible
    spread H for this theta: any valid chi' has chi'(s2) - chi'(s) >= weight of every walk s -> s2."""
    N, P, src, dst, pin, pout, h = data
    c = td * h - tn
    if N > 100:
        chi, it = int_longest_path_np(N, src, dst, c.astype(np.int64), init=init, max_iter=max_iter)
    else:
        chi, it = int_longest_path(N, src, dst, c.astype(np.int64))
    if chi is None:
        return None
    chi = [int(x) for x in chi]
    return {"theta_n": tn, "theta_d": td, "chi": chi, "spread_chi": max(chi) - min(chi)}


def hits_certificate(k, data):
    """Hits certificate with the optimal theta.  theta* = LP optimum = max mean hits per visit over
    the automaton's cycles; we certify the smallest rational with denominator <= 1000 that is >= it
    (theta* = 1, 4, 13 for k = 1, 2, 3, all certified exactly), chi from zero (least spread)."""
    th_star, _ = best_theta(k, data)
    fr = Fraction(th_star).limit_denominator(1000)
    if fr < th_star - 1e-9:
        fr = Fraction(math.ceil(th_star * 1000 - 1e-9), 1000)
    for _ in range(50):
        th = theta_certificate(k, data, fr.numerator, fr.denominator)
        if th is not None:
            return th, float(th_star)
        fr += Fraction(1, 1000)
    raise RuntimeError("no hits certificate found")


def update_summary(name, entry, fresh=False):
    path = CERT_DIR / "summary.json"
    summ = {} if (fresh or not path.exists()) else json.loads(path.read_text())
    summ[name] = entry
    path.write_text(json.dumps(summ, indent=1))


def best_theta(k, data, **kw):
    """Max mean hits per visit over cycles = LP  min theta  s.t.  h_e - theta <= chi(s2) - chi(s)."""
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix
    N, P, src, dst, pin, pout, h = data
    E = len(src)
    ar = np.arange(E)
    A = coo_matrix((np.concatenate([-np.ones(E), np.ones(E), -np.ones(E)]),
                    (np.concatenate([ar, ar, ar]), np.concatenate([np.zeros(E, dtype=np.int64), 1 + src, 1 + dst]))),
                   shape=(E, 1 + N)).tocsr()
    cobj = np.zeros(1 + N); cobj[0] = 1.0
    res = linprog(cobj, A_ub=A, b_ub=-h.astype(float), bounds=[(None, None)] * (1 + N), method="highs")
    assert res.status == 0
    return res.x[0], res.x[1:]


# ---------- exact arithmetic in Q(sqrt 6) for the optimal 2x2 certificate ----------
class QS6:
    __slots__ = ("a", "b")  # a + b*sqrt(6)

    def __init__(self, a, b=0):
        self.a = Fraction(a); self.b = Fraction(b)

    def __add__(self, o):
        o = o if isinstance(o, QS6) else QS6(o)
        return QS6(self.a + o.a, self.b + o.b)

    def __sub__(self, o):
        o = o if isinstance(o, QS6) else QS6(o)
        return QS6(self.a - o.a, self.b - o.b)

    def __mul__(self, o):
        o = o if isinstance(o, QS6) else QS6(o)
        return QS6(self.a * o.a + 6 * self.b * o.b, self.a * o.b + self.b * o.a)

    def sign(self):
        a, b = self.a, self.b
        if a >= 0 and b >= 0: return 0 if (a == 0 and b == 0) else 1
        if a <= 0 and b <= 0: return -1
        # opposite signs: compare a^2 with 6 b^2
        s = a * a - 6 * b * b
        if s == 0: return 0
        return (1 if s > 0 else -1) * (1 if a > 0 else -1)

    def __gt__(self, o): return (self - o).sign() > 0
    def __ge__(self, o): return (self - o).sign() >= 0
    def __float__(self): return float(self.a) + float(self.b) * 6 ** 0.5
    def tojson(self): return [str(self.a), str(self.b)]


def exact_2x2():
    k = 2
    data = edge_arrays(k)
    N, P, src, dst, pin, pout, h = data
    outc, inc = out_in_counts(k, pin, pout)
    s6 = QS6(0, 1)
    W = [s6, QS6(1)]
    inv_gamma = QS6(Fraction(-3, 15), Fraction(2, 15))  # 1/(3+2 sqrt6) = (2 sqrt6 - 3)/15
    gam = QS6(3, 2)
    assert (gam * inv_gamma - QS6(1)).sign() == 0
    cs = []
    for e in range(len(src)):
        o = QS6(0); i_ = QS6(0)
        for t in range(k):
            o = o + W[t] * int(outc[e, t]); i_ = i_ + W[t] * int(inc[e, t])
        cs.append(o * inv_gamma - i_)
    phi = [QS6(0) for _ in range(N)]
    for it in range(N + 2):
        changed = False
        for e in range(len(src)):
            val = phi[src[e]] + cs[e]
            if val > phi[dst[e]]:
                phi[dst[e]] = val; changed = True
        if not changed:
            break
    else:
        raise RuntimeError("positive cycle at the optimal gamma (should not happen)")
    mx = max(phi, key=float); mn = min(phi, key=float)
    # exact max/min
    for x in phi:
        if x > mx: mx = x
        if mn > x: mn = x
    spread = mx - mn
    return {"k": 2, "field": "Q(sqrt6)", "gamma": gam.tojson(), "weights": [w.tojson() for w in W],
            "phi": [x.tojson() for x in phi], "spread_phi": spread.tojson(),
            "spread_phi_float": float(spread), "bf_iterations": it,
            "note": "certifies (1/gamma) Out - In <= phi(s2) - phi(s) on every transition"}


def summary_entry(cert, th_star):
    q, td = cert["gamma_q"], cert["theta_d"]
    return {"gamma": f"{cert['gamma_p']}/{q}", "gamma_float": cert["gamma_p"] / q,
            "weights": cert["weights"], "E": cert["spread_psi"] / q,
            "theta": f"{cert['theta_n']}/{td}", "theta_lp": th_star, "H": cert["spread_chi"] / td}


def main():
    CERT_DIR.mkdir(exist_ok=True)
    first = True
    # k = 1 : gamma = 3, weights (1);  k = 2 : gamma = 8 and 79/10
    for k, p, q, W in [(1, 3, 1, [1]), (2, 8, 1, [5, 2]), (2, 79, 10, [49, 20])]:
        data = edge_arrays(k)
        cert = rational_certificate(k, data, p, q, W)
        assert cert is not None, (k, p, q, W)
        th, th_star = hits_certificate(k, data)
        cert.update(th)
        name = f"cert_k{k}_g{p}_{q}.json"
        (CERT_DIR / name).write_text(json.dumps(cert))
        entry = summary_entry(cert, th_star)
        update_summary(name, entry, fresh=first); first = False
        print(name, entry, flush=True)
    # exact optimal 2x2
    t = time.time()
    ex = exact_2x2()
    (CERT_DIR / "cert_k2_exact_3p2sqrt6.json").write_text(json.dumps(ex))
    print("exact 2x2 over Q(sqrt6): spread phi =", ex["spread_phi"], "~", ex["spread_phi_float"],
          f"({time.time() - t:.1f}s)", flush=True)
    # k = 3 : LP weights at gamma_lp slightly above the optimum (19.77287 < gamma* <= 19.77295),
    # certified exactly at the slightly larger gamma = 791/40 = 19.775 (rounding slack).
    k = 3
    t = time.time()
    data = edge_arrays(k)
    N, P, src, dst, pin, pout, h = data
    outc, inc = out_in_counts(k, pin, pout)
    print(f"k=3 automaton built: {N} states, {len(src)} transitions ({time.time() - t:.1f}s)", flush=True)
    gamma_lp = 19.7731
    p, q = 791, 40
    sol = lp_weights(k, N, src, dst, outc, inc, gamma_lp)
    assert sol is not None, "LP infeasible"
    w, pi = sol
    S = 10 ** 5
    W = [int(round(x / w.max() * S)) for x in w]
    # warm start: psi ~ S/max(w) * q * gamma_lp * pi   (see docstring of int_longest_path_np)
    init = np.floor(pi * (S / w.max()) * q * gamma_lp).astype(np.int64)
    init -= init.min()
    t = time.time()
    cert = rational_certificate(k, data, p, q, W, init=init)
    assert cert is not None, "rounded weights failed"
    print(f"  gamma={p}/{q} W={W}: certified, BF iterations {cert['bf_iterations']} ({time.time() - t:.1f}s)", flush=True)
    th, th_star = hits_certificate(k, data)
    cert.update(th)
    name = f"cert_k3_g{p}_{q}.json"
    (CERT_DIR / name).write_text(json.dumps(cert))
    entry = summary_entry(cert, th_star)
    update_summary(name, entry)
    print(name, entry, flush=True)


if __name__ == "__main__":
    main()
