"""Exact constants for the headline statements in THEOREM.md (all rational arithmetic, rounded up).

Closed form of the block sweep (see global_bound.closed_form):
    a(n) <= theta + H m^2 + C gamma^m,   m = ceil(n/k),
    C = (theta / w_min) * (2 w_max/(gamma-1) + 2 E gamma/(gamma-1)^3).
Uniform form for all n >= 1:  a(n) <= C' alpha^n  with alpha^k >= gamma and
    C' = C * gamma^((k-1)/k)   [since gamma^m <= gamma^((n+k-1)/k) <= gamma^((k-1)/k) alpha^n]
        + max_{n>=1} (theta + H ceil(n/k)^2) / alpha^n .
"""
from fractions import Fraction as F
import math
from global_bound import load, exact_2x2_cert, closed_form


def up(x, digits=3):
    s = F(10 ** digits)
    return F(math.ceil(x * s), s)


def uniform(c, alpha):
    k, g = c["k"], c["gamma"]
    assert alpha ** k >= g
    _, C = closed_form(k, c)
    # gamma^((k-1)/k) <= alpha^(k-1)
    lead = C * alpha ** (k - 1)
    poly = max((c["theta"] + c["H"] * (-(-n // k)) ** 2) / alpha ** n for n in range(1, 400))
    # beyond n = 400 the ratio is decreasing (alpha^k > 1 grows faster than the polynomial)
    return lead + poly, C


if __name__ == "__main__":
    c3 = load("cert_k3_g19773_1000.json")
    c2r = load("cert_k2_g8_1.json")
    c2 = exact_2x2_cert(c2r["theta"], c2r["H"])
    for label, c, alpha in [("2x2 exact (gamma = 3+2sqrt6)", c2, F(281052, 10 ** 5)),
                            ("2x2 gamma = 8", c2r, F(282843, 10 ** 5)),
                            ("3x3 gamma = 19773/1000", c3, F(270411, 10 ** 5))]:
        Cp, C = uniform(c, alpha)
        print(f"{label}:")
        print(f"   alpha = {float(alpha)} (alpha^{c['k']} = {float(alpha ** c['k']):.6f} >= gamma = {float(c['gamma']):.6f})")
        print(f"   a(n) <= {c['theta']} + {c['H']}*ceil(n/{c['k']})^2 + {float(up(C))} * gamma^ceil(n/{c['k']})")
        print(f"   a(n) <= {float(up(Cp, 1))} * {float(alpha)}^n   for all n >= 1")
    # Theorem A sanity: closed form vs alpha=3
    print("Theorem A: a(n) <= (5*3^n - 2n^2 - 4n - 7)/2 < 2.5 * 3^n")
    # growth-rate summary
    print("bases:  cells 3,  2x2 sqrt(3+2sqrt6) =", math.sqrt(3 + 2 * math.sqrt(6)),
          ",  3x3 19.773^(1/3) =", 19.773 ** (1 / 3))
