"""Width-t ring designer around an abstract 2-state core (default: the 2022 interface).

Outer board size N = m + 2t, core occupies [t, t+m-1]^2.  Ring cells decided lazily
(optionally some pre-set).  The outer board must realize the same interface
(M, and each reset) at the same port labels, using only interface passes of the core.
"""
import sys, time
import numpy as np
sys.setrecursionlimit(200000)
FLIP = {'\\': '/', '/': '\\'}
def reflect(ch, d):
    dr, dc = d
    return (dc, dr) if ch == '\\' else (-dc, -dr)
def kpos(k, n):
    return (n - 1) // 2 if k == 'c' else k % n
def port_in(lab, n):
    side, k = lab; k = kpos(k, n)
    return {'T': ((0, k), (1, 0)), 'B': ((n - 1, k), (-1, 0)),
            'L': ((k, 0), (0, 1)), 'R': ((k, n - 1), (0, -1))}[side]
def port_out(lab, n):
    side, k = lab; k = kpos(k, n)
    return {'T': ((0, k), (-1, 0)), 'B': ((n - 1, k), (1, 0)),
            'L': ((k, 0), (0, -1)), 'R': ((k, n - 1), (0, 1))}[side]

class Thick:
    def __init__(self, m, t, passes, preset=None, max_calls=40, max_steps=4000, min_M=2, node_limit=None):
        self.m, self.t, self.N = m, t, m + 2 * t
        self.passes = passes     # list of (s, inlab, s2, outlab, name)
        self.table = {}
        for (s, a, s2, b, nm) in passes:
            c, d = port_in(a, m)
            self.table[(s, c, d)] = (s2, b, nm)
        self.preset = dict(preset or {})
        self.max_calls, self.max_steps, self.min_M = max_calls, max_steps, min_M
        self.results = []
        self.nodes = 0
        self.node_limit = node_limit
        self.names = sorted(set(p[4] for p in passes))

    def sim(self, ring0, ring, s, pos, d, calls, hits, k):
        N, m, t = self.N, self.m, self.t
        steps = 0
        while True:
            self.nodes += 1
            if self.node_limit and self.nodes > self.node_limit:
                raise TimeoutError
            r, c = pos
            if not (0 <= r < N and 0 <= c < N):
                if r < 0: lab = ('T', c)
                elif r >= N: lab = ('B', c)
                elif c < 0: lab = ('L', r)
                else: lab = ('R', r)
                k(ring0, ring, s, lab, calls, hits)
                return
            if t <= r < t + m and t <= c < t + m:
                key = (s, (r - t, c - t), d)
                if key not in self.table:
                    return
                s2, outlab, nm = self.table[key]
                if sum(calls.values()) >= self.max_calls:
                    return
                calls = dict(calls); calls[nm] = calls.get(nm, 0) + 1
                oc, od = port_out(outlab, m)
                s = s2; d = od
                pos = (oc[0] + t + od[0], oc[1] + t + od[1])
                continue
            v = ring.get(pos)
            if v is None:
                for ch in ('.', '\\', '/'):
                    r0 = dict(ring0); r0[pos] = ch
                    r1 = dict(ring); r1[pos] = ch
                    self.sim(r0, r1, s, pos, d, calls, hits, k)
                return
            if v != '.':
                d = reflect(v, d)
                ring = dict(ring); ring[pos] = FLIP[v]
                hits += 1
            pos = (r + d[0], c + d[1])
            steps += 1
            if steps > self.max_steps:
                return

    def lab_ok(self, lab, want):
        return lab == (want[0], kpos(want[1], self.N))

    def search(self):
        P = self.passes
        main = P[0]
        pc, pd = port_in(main[1], self.N)
        def after_main(ring0, ring, s, lab, calls, hits):
            if s != main[2] or not self.lab_ok(lab, main[3]):
                return
            if calls.get(main[4], 0) < self.min_M:
                return
            self.rest(1, ring0, dict(ring), [(main[4], calls, hits)])
        r0 = dict(self.preset)
        self.sim(r0, dict(r0), main[0], pc, pd, {}, 0, after_main)
        return self.results

    def rest(self, idx, ring0, R1, rec):
        if idx == len(self.passes):
            self.results.append((dict(ring0), list(rec)))
            return
        s, a, s2, b, nm = self.passes[idx]
        pc, pd = port_in(a, self.N)
        start = dict(ring0) if s == 0 else dict(ring0, **{}) 
        if s == 1:
            start = dict(ring0); start.update(R1)
        def after(r0, ring, s_end, lab, calls, hits):
            if s_end != s2 or not self.lab_ok(lab, b):
                return
            want = r0 if s2 == 0 else None
            if s2 == 0:
                for cell, v in ring.items():
                    if r0.get(cell) != v:
                        return
            else:
                for cell, v in ring.items():
                    w = R1.get(cell, r0.get(cell))
                    if w != v:
                        return
            newR1 = dict(R1)
            for cell, v in r0.items():
                if cell not in newR1:
                    newR1[cell] = v
            self.rest(idx + 1, r0, newR1, rec + [(nm, calls, hits)])
        self.sim(ring0, start, s, pc, pd, {}, 0, after)

def analyze(T, results):
    names = [p[4] for p in T.passes]
    out = []
    for ring0, rec in results:
        A = np.zeros((len(names), len(names))); H = {}
        for nm, calls, hits in rec:
            for k2, v in calls.items():
                A[names.index(nm), names.index(k2)] = v
            H[nm] = hits
        rho = max(abs(np.linalg.eigvals(A)))
        out.append((rho, A, H, {c: v for c, v in ring0.items() if v != '.'}))
    out.sort(key=lambda x: (-x[0], -x[2].get(names[0], 0)))
    return out

PASSES_2022 = [(0, ('T', 0), 1, ('B', -1), 'M'),
               (1, ('B', 0), 0, ('T', -1), 'B'),
               (1, ('T', -1), 0, ('B', 0), 'C')]

def ring2022_cells(m, t_offset, N):
    """2022 ring of the (m+2)-board placed with its top-left at (t_offset, t_offset)."""
    n = m + 2
    o = t_offset
    cells = {}
    for rr in range(n):
        for cc in range(n):
            if rr in (0, n - 1) or cc in (0, n - 1):
                cells[(rr + o, cc + o)] = '.'
    for (rr, cc) in [(0, 0), (0, 1), (0, n - 2), (0, n - 1), (n - 1, 0), (n - 1, 1)]:
        cells[(rr + o, cc + o)] = '\\'
    for (rr, cc) in [(n - 1, n - 2), (n - 1, n - 1)]:
        cells[(rr + o, cc + o)] = '/'
    return cells

if __name__ == '__main__':
    m = 5
    mode = sys.argv[1] if len(sys.argv) > 1 else 'w1'
    t0 = time.time()
    if mode == 'w1':
        T = Thick(m, 1, PASSES_2022)
    elif mode == 'inner2022':
        T = Thick(m, 2, PASSES_2022, preset=ring2022_cells(m, 1, m + 4), min_M=int(sys.argv[2]) if len(sys.argv) > 2 else 2)
    res = T.search()
    out = analyze(T, res)
    print('nodes', T.nodes, 'accepted', len(out), 'time %.1f' % (time.time() - t0))
    for rho, A, H, mir in out[:15]:
        print('rho=%.3f' % rho, A.tolist(), H)
        print('   ', sorted(mir.items()))
