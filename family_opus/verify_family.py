"""family_opus/verify_family.py -- verify every claim of FAMILY.md that is about concrete boards.

  1. The two simulators agree: sim.py (string grid, (dr,dc) vectors) and sim_indep.py
     (flat bytearray, direction indices).  They share no code.
  2. The 2022 family kb2022(n) from family.py: for n = 3..MAXN the T0 score equals
     kb2022_formula(n), on both simulators, and the board satisfies the ring interface
     I(p(n), 2n-2, 2n-2), checked directly on the concrete board (M, B, C passes and exact
     state restoration).  This is the induction hypothesis of FAMILY.md section 2,
     confirmed numerically.
  3. kb2022(7) and kb2022(8) are the 2022 boards 428 and 810 stored in sim.py.
  4. For n = 7..12: best_known(n) against the 2022 score.  Only n = 7 (472 > 428)
     beats it.  No family found by family_opus beats 2022 at n = 8..12.

usage: python verify_family.py [MAXN]    (default 16; runs at idle priority)
"""
import sys
import time

import family
import sim
import sim_indep


def low_priority():
    try:
        import ctypes
        k = ctypes.windll.kernel32
        k.SetPriorityClass(k.GetCurrentProcess(), 0x40)   # IDLE_PRIORITY_CLASS
    except Exception:
        pass


def interface(board):
    """(c, rB, rC, ok) of the ring interface I, on the concrete board, via sim_indep."""
    m = len(board)
    c, exM, S1 = sim_indep.run(board, 'T0')
    if exM != 'B%d' % (m - 1):
        return c, None, None, False
    rB, exB, SB = sim_indep.run(S1, 'B0')
    rC, exC, SC = sim_indep.run(S1, 'T%d' % (m - 1))
    ok = exB == 'T%d' % (m - 1) and SB == list(board) and exC == 'B0' and SC == list(board)
    return c, rB, rC, ok


def main():
    low_priority()
    maxn = int(sys.argv[1]) if len(sys.argv) > 1 else 16
    t0 = time.time()
    fails = 0

    print('1. simulator cross-check on the stored record boards')
    for name in ('B120', 'B233', 'B428', 'B472', 'B810'):
        b = getattr(sim, name)
        h1 = sim.simulate(b, 0, 0, (1, 0))[0]
        h2 = sim_indep.run(b, 'T0')[0]
        bp = sim_indep.best_port(b)
        print('   %-5s n=%d  sim.py T0=%d  sim_indep T0=%d  best port %s=%d' % (name, len(b), h1, h2, bp[1], bp[0]))
        fails += h1 != h2

    print('2. 2022 family: score, formula and interface for n = 3..%d' % maxn)
    print('    n   T0 score(sim_indep)  sim.py   formula   (c, rB, rC)       interface ok')
    for n in range(3, maxn + 1):
        b = family.kb2022(n)
        c, rB, rC, ok = interface(b)
        h_sim = sim.simulate(b, 0, 0, (1, 0))[0]
        f = family.kb2022_formula(n)
        good = ok and c == f == h_sim and rB == rC == 2 * n - 2
        fails += not good
        print('   %2d   %10d        %8d  %8d   (%d, %s, %s)   %s' % (n, c, h_sim, f, c, rB, rC, 'OK' if good else 'FAIL'))

    print('3. kb2022(7) == sim.B428 : %s,  kb2022(8) == sim.B810 : %s'
          % (family.kb2022(7) == sim.B428, family.kb2022(8) == sim.B810))
    fails += family.kb2022(7) != sim.B428 or family.kb2022(8) != sim.B810

    print('4. best known board vs 2022, n = 7..12')
    print('    n    2022 score   best known   (best port)   verdict')
    for n in range(7, 13):
        f = family.kb2022_formula(n)
        b = family.best_known(n)
        h = sim_indep.run(b, 'T0')[0]
        h2 = sim.simulate(b, 0, 0, (1, 0))[0]
        bp = sim_indep.best_port(b) if n <= 12 else (h, 'T0')
        fails += h != h2
        verdict = 'BEATS 2022 (+%d)' % (h - f) if h > f else ('= 2022' if h == f else 'below 2022')
        print('   %2d   %10d   %10d   (%s=%d)   %s' % (n, f, h, bp[1], bp[0], verdict))

    print('done in %.1fs, %s' % (time.time() - t0, 'ALL CHECKS PASSED' if not fails else '%d FAILURES' % fails))
    return fails


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
