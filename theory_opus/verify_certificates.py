"""Independent checker for the block-lemma certificates in ./certificates.

It does NOT import blocks.py or make_certificates.py.  The block automaton is rebuilt here with a
separate simulator (complex coordinates, as in proof_astra/check_witness.py) and every certificate
inequality is checked in exact arithmetic (Python integers / Fractions / Q(sqrt 6)).

State code convention (shared with the certificate files): base-3 digits over the k*k cells in
row-major order, digit 0 = empty, 1 = '\\', 2 = '/'.

For a rational certificate (k, p, q, W, psi, tn, td, chi) it checks, for every state s and every
entry port:
    q * Out_e - p * In_e <= psi[s2] - psi[s]        (block lemma, gamma = p/q)
    td * hits_e - tn     <= chi[s2] - chi[s]        (hits per visit <= theta = tn/td on average)
where Out_e (In_e) is the W-weighted number of output (input) ports among the entry and exit port
of that visit; outputs = right/bottom sides, inputs = left/top sides, weight index = row for
left/right ports and column for top/bottom ports.
"""
import json, sys
from fractions import Fraction
from pathlib import Path

CERT_DIR = Path(__file__).resolve().parent / "certificates"


def transitions(k):
    """Yield (s, s2, kind_pos_list, hits) for every state and every entry port."""
    n2 = k * k
    for s in range(3 ** n2):
        cells = {}
        x = s
        for t in range(n2):
            cells[complex(t % k, t // k)] = x % 3
            x //= 3
        entries = []
        for j in range(k):
            entries.append((complex(j, 0), 1j, ("in", j)))          # top, moving down
            entries.append((complex(j, k - 1), -1j, ("out", j)))    # bottom, moving up
        for i in range(k):
            entries.append((complex(0, i), 1, ("in", i)))           # left, moving right
            entries.append((complex(k - 1, i), -1, ("out", i)))     # right, moving left
        for pos, d, eport in entries:
            g = dict(cells)
            hits = 0
            while pos in g:
                v = g[pos]
                if v:
                    d = d.conjugate() * (1j if v == 1 else -1j)
                    g[pos] = 3 - v
                    hits += 1
                pos += d
            x, y = int(pos.real), int(pos.imag)
            if y < 0:
                xport = ("in", x)       # left through the top
            elif x < 0:
                xport = ("in", y)       # left through the left side
            elif x >= k:
                xport = ("out", y)      # right side
            else:
                xport = ("out", x)      # bottom
            s2 = 0
            for t in range(n2 - 1, -1, -1):
                s2 = 3 * s2 + g[complex(t % k, t // k)]
            yield s, s2, (eport, xport), hits


def check_rational(path):
    c = json.loads(Path(path).read_text())
    k, p, q, W, psi = c["k"], c["gamma_p"], c["gamma_q"], c["weights"], c["psi"]
    tn, td, chi = c["theta_n"], c["theta_d"], c["chi"]
    assert len(psi) == 3 ** (k * k) and len(chi) == 3 ** (k * k)
    assert all(w > 0 for w in W)
    cnt = 0
    tight = 0
    for s, s2, ports, h in transitions(k):
        out = sum(W[pos] for kind, pos in ports if kind == "out")
        inn = sum(W[pos] for kind, pos in ports if kind == "in")
        lhs = q * out - p * inn
        assert lhs <= psi[s2] - psi[s], ("block lemma violated", s, ports)
        tight += lhs == psi[s2] - psi[s]
        assert td * h - tn <= chi[s2] - chi[s], ("hits certificate violated", s, ports, h)
        cnt += 1
    assert cnt == 4 * k * 3 ** (k * k)
    E = Fraction(max(psi) - min(psi), q)
    H = Fraction(max(chi) - min(chi), td)
    return {"file": Path(path).name, "k": k, "gamma": Fraction(p, q), "weights": W,
            "transitions_checked": cnt, "tight": tight, "E": E, "theta": Fraction(tn, td), "H": H}


class Q6:
    """a + b*sqrt(6) with rational a, b; exact sign."""
    def __init__(self, a, b=0):
        self.a, self.b = Fraction(a), Fraction(b)
    def __add__(s, o): return Q6(s.a + o.a, s.b + o.b)
    def __sub__(s, o): return Q6(s.a - o.a, s.b - o.b)
    def __mul__(s, o): return Q6(s.a * o.a + 6 * s.b * o.b, s.a * o.b + s.b * o.a)
    def sign(s):
        a, b = s.a, s.b
        if a == 0 and b == 0: return 0
        if a >= 0 and b >= 0: return 1
        if a <= 0 and b <= 0: return -1
        d = a * a - 6 * b * b
        return 0 if d == 0 else (1 if (d > 0) == (a > 0) else -1)


def check_exact_2x2(path):
    c = json.loads(Path(path).read_text())
    rd = lambda v: Q6(Fraction(v[0]), Fraction(v[1]))
    gam = rd(c["gamma"]); W = [rd(w) for w in c["weights"]]; phi = [rd(v) for v in c["phi"]]
    assert (gam - Q6(3, 2)).sign() == 0 and (W[0] - Q6(0, 1)).sign() == 0 and (W[1] - Q6(1)).sign() == 0
    inv = Q6(Fraction(-1, 5), Fraction(2, 15))           # (2 sqrt6 - 3)/15
    assert (gam * inv - Q6(1)).sign() == 0
    cnt = tight = 0
    for s, s2, ports, h in transitions(2):
        out = Q6(0); inn = Q6(0)
        for kind, pos in ports:
            if kind == "out": out = out + W[pos]
            else: inn = inn + W[pos]
        lhs = out * inv - inn
        rhs = phi[s2] - phi[s]
        sg = (rhs - lhs).sign()
        assert sg >= 0, ("exact 2x2 certificate violated", s, ports)
        tight += sg == 0
        cnt += 1
    mx = phi[0]; mn = phi[0]
    for v in phi:
        if (v - mx).sign() > 0: mx = v
        if (mn - v).sign() > 0: mn = v
    spread = mx - mn
    return {"file": Path(path).name, "transitions_checked": cnt, "tight": tight,
            "spread_phi": f"{spread.a} + {spread.b}*sqrt6",
            "spread_phi_float": float(spread.a) + float(spread.b) * 6 ** 0.5}


if __name__ == "__main__":
    files = sorted(CERT_DIR.glob("cert_k*_g*.json"))
    for f in files:
        r = check_rational(f)
        print(f"{r['file']}: k={r['k']} gamma={r['gamma']} (={float(r['gamma']):.6f}) weights={r['weights']}")
        print(f"   {r['transitions_checked']} transitions OK ({r['tight']} tight);  E = {r['E']} = {float(r['E']):.4f};"
              f"  theta = {r['theta']} = {float(r['theta']):.4f};  H = {r['H']} = {float(r['H']):.4f}")
    ex = CERT_DIR / "cert_k2_exact_3p2sqrt6.json"
    if ex.exists():
        r = check_exact_2x2(ex)
        print(f"{r['file']}: gamma = 3 + 2 sqrt6, weights (sqrt6, 1): {r['transitions_checked']} transitions OK"
              f" ({r['tight']} tight); spread(phi) = {r['spread_phi']} ~ {r['spread_phi_float']:.4f}")
    print("ALL CERTIFICATES VERIFIED")
