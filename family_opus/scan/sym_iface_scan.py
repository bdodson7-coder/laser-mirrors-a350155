"""Scan 'symmetric alternating' interfaces with the width-1 ring designer.

Core interface: M1: (S0, p) -> (S1, q) ; M2 = g(M1): (S1, g(p)) -> (S0, g(q))
(valid for any core whose main pass satisfies S1 = g(S0), g a dihedral involution).
Reports every width-1 ring design that reproduces the interface on the (m+2)-board.
"""
import sys, os, time, itertools
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ring_designer as R

def norm(k, m):
    return k % m

OFF = [0, 1, 'c', -2, -1]
def kidx(k, m):
    return (m - 1) // 2 if k == 'c' else k % m

def g_port(g, side, k):
    """map an offset-labelled port under symmetry g; k in OFF (negative = from far end)."""
    neg = lambda k: 'c' if k == 'c' else (-1 - k)
    if g == 'UD':
        return {'T': ('B', k), 'B': ('T', k), 'L': ('L', neg(k)), 'R': ('R', neg(k))}[side]
    if g == 'LR':
        return {'T': ('T', neg(k)), 'B': ('B', neg(k)), 'L': ('R', k), 'R': ('L', k)}[side]
    if g == 'R180':
        return {'T': ('B', neg(k)), 'B': ('T', neg(k)), 'L': ('R', neg(k)), 'R': ('L', neg(k))}[side]
    if g == 'TR':
        return {'T': ('L', k), 'L': ('T', k), 'B': ('R', k), 'R': ('B', k)}[side]
    if g == 'ATR':
        return {'T': ('R', neg(k)), 'R': ('T', neg(k)), 'B': ('L', neg(k)), 'L': ('B', neg(k))}[side]

class D2(R.Designer):
    pass

_pc, _ec = R.port_cell, R.exit_cell
def _fix(k, n):
    return (n - 1) // 2 if k == 'c' else k
R.port_cell = lambda side, k, n: _pc(side, _fix(k, n), n)
R.exit_cell = lambda side, k, n: _ec(side, _fix(k, n), n)

def make_passes(m, plist):
    return list(plist)

def run(m, plist, max_core=30, max_steps=3000):
    passes = make_passes(m, plist)
    D = R.Designer(m, passes, max_core_passes=max_core, max_steps=max_steps)
    # the designer re-indexes ports on the N board using the same k; 'c' and negative
    # offsets must be re-mapped for N, so patch: store offset labels separately
    res = D.search()
    return D, res

if __name__ == '__main__':
    m = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    t0 = time.time()
    found = []
    ports = [(s, k) for s in 'TBLR' for k in OFF]
    for p in [('T', 0), ('T', 1), ('T', 'c')]:
        for q in ports:
            if q == p: continue
            for g in ['UD', 'LR', 'R180', 'TR', 'ATR']:
                gp, gq = g_port(g, *p), g_port(g, *q)
                if gp == p and gq == q:
                    continue
                plist = [(0, p, 1, q, 'M1'), (1, gp, 0, gq, 'M2')]
                try:
                    D, res = run(m, plist)
                except RecursionError:
                    print('recursion', p, q, g); continue
                if res:
                    out = R.analyze(D, res)
                    for rho, r_, mir in out[:3]:
                        found.append((rho, p, q, g, r_, sorted(mir.items())))
                        print('FOUND rho=%.3f p=%s q=%s g=%s' % (rho, p, q, g), r_, sorted(mir.items()), flush=True)
    print('done', len(found), 'time %.1f' % (time.time() - t0))
