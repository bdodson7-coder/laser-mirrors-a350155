"""Search width-1 ring designs around an ABSTRACT core with a given pass interface.

The abstract core (size m) has states {0 (=S0), 1 (=S1)} and a finite list of allowed
passes  (state, entry port) -> (new state, exit port, label).  Ports are (side, k):
side in T,B,L,R and k an index along the side (negative = from the far end).
Entry into the core at any (state, port) not in the interface is forbidden.

A ring design is accepted when the outer (m+2)-board realizes the SAME interface
(ports re-indexed on the larger board), so the construction recurses forever.  For every
accepted design we report the matrix A with  value'(pass) = sum_j A[pass][j] value(j) + ring hits.
The growth rate per ring is the spectral radius of A.
"""
import sys, itertools
import numpy as np

DIRS = {'D': (1, 0), 'U': (-1, 0), 'R': (0, 1), 'L': (0, -1)}

def port_cell(side, k, n):
    """cell just inside the board for port (side,k) of an n-board, and inward direction."""
    k = k % n
    if side == 'T': return (0, k), (1, 0)
    if side == 'B': return (n - 1, k), (-1, 0)
    if side == 'L': return (k, 0), (0, 1)
    if side == 'R': return (k, n - 1), (0, -1)

def exit_cell(side, k, n):
    """last cell inside the board and outward direction for an exit through (side,k)."""
    k = k % n
    if side == 'T': return (0, k), (-1, 0)
    if side == 'B': return (n - 1, k), (1, 0)
    if side == 'L': return (k, 0), (0, -1)
    if side == 'R': return (k, n - 1), (0, 1)

def reflect(ch, d):
    dr, dc = d
    return (dc, dr) if ch == '\\' else (-dc, -dr)

FLIP = {'\\': '/', '/': '\\'}

class Designer:
    def __init__(self, m, passes, max_core_passes=40, max_steps=4000):
        self.m = m; self.N = m + 2
        self.passes = passes  # list of (s, (side,k), s2, (side,k), label)
        self.labels = sorted(set(p[4] for p in passes))
        # lookup: (state, core cell, dir) -> (s2, exit core cell, exit dir, label)
        self.table = {}
        for (s, pin, s2, pout, lab) in passes:
            cin, din = port_cell(pin[0], pin[1], m)
            cout, dout = exit_cell(pout[0], pout[1], m)
            self.table[(s, cin, din)] = (s2, cout, dout, lab)
        self.max_core = max_core_passes
        self.max_steps = max_steps
        N = self.N
        self.ring = [(r, c) for r in range(N) for c in range(N) if r in (0, N - 1) or c in (0, N - 1)]
        self.results = []

    def run_pass(self, ring_cur, ring_init, s, pos, d, counts, hits, after):
        """Simulate on the outer board from pos/dir; lazily branch on undecided ring cells.
        `after(ring_init, ring_cur, s, exitpos, exitdir, counts, hits)` is called at each exit."""
        N, m = self.N, self.m
        steps = 0
        while True:
            r, c = pos
            if not (0 <= r < N and 0 <= c < N):
                after(ring_init, ring_cur, s, pos, d, counts, hits)
                return
            if 1 <= r <= N - 2 and 1 <= c <= N - 2:
                key = (s, (r - 1, c - 1), d)
                if key not in self.table:
                    return  # forbidden core entry
                s2, cout, dout, lab = self.table[key]
                counts = dict(counts); counts[lab] = counts.get(lab, 0) + 1
                if sum(counts.values()) > self.max_core:
                    return
                s = s2
                d = dout
                pos = (cout[0] + 1 + d[0], cout[1] + 1 + d[1])
                continue
            v = ring_cur.get(pos)
            if v is None:
                for ch in ('.', '\\', '/'):
                    ri = dict(ring_init); ri[pos] = ch
                    rc = dict(ring_cur); rc[pos] = ch
                    self.run_pass(rc, ri, s, pos, d, counts, hits, after)
                return
            if v != '.':
                d = reflect(v, d)
                ring_cur = dict(ring_cur); ring_cur[pos] = FLIP[v]
                hits += 1
            pos = (r + d[0], c + d[1])
            steps += 1
            if steps > self.max_steps:
                return

    def search(self):
        N = self.N
        P = self.passes
        main = P[0]  # first pass defines S0' -> S1' and R1
        others = P[1:]
        def start(pidx, ring_init, R1, results_so_far):
            if pidx == len(P):
                self.results.append((dict(ring_init), results_so_far))
                return
            s, pin, s2, pout, lab = P[pidx]
            cin, din = port_cell(pin[0], pin[1], N)
            cexit, dexit = exit_cell(pout[0], pout[1], N)
            target_exit = (cexit[0] + dexit[0], cexit[1] + dexit[1])
            if pidx == 0:
                ring_cur = dict(ring_init)
            else:
                # ring state for outer state s: R0 (=ring_init restricted) or R1
                ring_cur = dict(ring_init) if s == 0 else dict(R1)
            def after(ri, rc, s_end, epos, edir, counts, hits):
                if epos != target_exit or edir != dexit or s_end != s2:
                    return
                if pidx == 0:
                    newR1 = dict(rc)
                    start(1, ri, newR1, results_so_far + [(lab, counts, hits)])
                else:
                    # final ring must equal R0 (if s2==0) or R1 (if s2==1) on all decided cells
                    want = ri if s2 == 0 else R1
                    # cells decided during this pass but not in R1 have R1 value == R0 value
                    for cell, v in rc.items():
                        w = want.get(cell, ri.get(cell))
                        if w != v:
                            return
                    # also cells in R1 (if needed) must match
                    newR1 = dict(R1)
                    for cell in ri:
                        if cell not in newR1:
                            newR1[cell] = ri[cell]
                    start(pidx + 1, ri, newR1, results_so_far + [(lab, counts, hits)])
            self.run_pass(ring_cur, ring_init, s, cin, din, {}, 0, after)
        start(0, {}, {}, [])
        return self.results

def analyze(designer, results, show=10):
    labs = designer.labels
    out = []
    for ri, res in results:
        A = np.zeros((len(labs), len(labs)))
        h = []
        for i, (lab, counts, hits) in enumerate(res):
            for j, l2 in enumerate(labs):
                A[labs.index(lab), j] = counts.get(l2, 0)
            h.append(hits)
        rho = max(abs(np.linalg.eigvals(A)))
        mirrors = {k: v for k, v in ri.items() if v != '.'}
        out.append((rho, [ (lab, counts, hits) for (lab, counts, hits) in res], mirrors))
    out.sort(key=lambda t: -t[0])
    return out

if __name__ == '__main__':
    m = 6
    # 2022 interface: M: S0 T0 -> S1 B(-1) ; B: S1 B0 -> S0 T(-1) ; C: S1 T(-1) -> S0 B0
    passes = [(0, ('T', 0), 1, ('B', -1), 'M'),
              (1, ('B', 0), 0, ('T', -1), 'B'),
              (1, ('T', -1), 0, ('B', 0), 'C')]
    D = Designer(m, passes)
    res = D.search()
    out = analyze(D, res)
    print('accepted designs:', len(out))
    for rho, res_, mirrors in out[:10]:
        print('rho=%.4f' % rho, res_, sorted(mirrors.items()))
