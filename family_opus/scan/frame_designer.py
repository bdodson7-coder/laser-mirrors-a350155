"""Asymmetric frame designer: thicknesses (tT, tB, tL, tR) around an abstract 2-state core.
Outer board N x N with N = m + tT + tB = m + tL + tR.  Core at rows tT.., cols tL..
The outer board must realize the given interface (same port labels) using only
interface passes of the core.  Ring cells lazily decided.
"""
import sys, time
import numpy as np
sys.setrecursionlimit(200000)
from thick_designer import reflect, FLIP, kpos, port_in, port_out, PASSES_2022

class Frame:
    def __init__(self, m, th, passes, max_calls=40, max_steps=4000, min_M=2, node_limit=None, preset=None):
        tT, tB, tL, tR = th
        assert tT + tB == tL + tR
        self.m, self.th, self.N = m, th, m + tT + tB
        self.oy, self.ox = tT, tL
        self.passes = passes
        self.table = {}
        for (s, a, s2, b, nm) in passes:
            c, d = port_in(a, m)
            self.table[(s, c, d)] = (s2, b, nm)
        self.max_calls, self.max_steps, self.min_M = max_calls, max_steps, min_M
        self.node_limit = node_limit
        self.nodes = 0
        self.results = []
        self.preset = dict(preset or {})

    def sim(self, ring0, ring, s, pos, d, calls, hits, k):
        N, m, oy, ox = self.N, self.m, self.oy, self.ox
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
            if oy <= r < oy + m and ox <= c < ox + m:
                key = (s, (r - oy, c - ox), d)
                if key not in self.table:
                    return
                s2, outlab, nm = self.table[key]
                if sum(calls.values()) >= self.max_calls:
                    return
                calls = dict(calls); calls[nm] = calls.get(nm, 0) + 1
                oc, od = port_out(outlab, m)
                s = s2; d = od
                pos = (oc[0] + oy + od[0], oc[1] + ox + od[1])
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
        main = self.passes[0]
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
        start = dict(ring0)
        if s == 1:
            start.update(R1)
        def after(r0, ring, s_end, lab, calls, hits):
            if s_end != s2 or not self.lab_ok(lab, b):
                return
            for cell, v in ring.items():
                w = r0.get(cell) if s2 == 0 else R1.get(cell, r0.get(cell))
                if w != v:
                    return
            newR1 = dict(R1)
            for cell, v in r0.items():
                if cell not in newR1:
                    newR1[cell] = v
            self.rest(idx + 1, r0, newR1, rec + [(nm, calls, hits)])
        self.sim(ring0, start, s, pc, pd, {}, 0, after)

def analyze(F, results):
    names = [p[4] for p in F.passes]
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

if __name__ == '__main__':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)
    m = int(sys.argv[1]); th = tuple(int(x) for x in sys.argv[2].split(','))
    minM = int(sys.argv[3]); lim = int(float(sys.argv[4])); maxc = int(sys.argv[5]) if len(sys.argv) > 5 else 40
    t0 = time.time()
    F = Frame(m, th, PASSES_2022, min_M=minM, node_limit=lim, max_calls=maxc)
    try:
        res = F.search(); st = 'complete'
    except TimeoutError:
        res = F.results; st = 'TIMEOUT'
    out = analyze(F, res)
    print(st, 'nodes', F.nodes, 'accepted', len(out), 'time %.1f' % (time.time() - t0), flush=True)
    for rho, A, H, mir in out[:20]:
        print('rho=%.3f' % rho, A.tolist(), H)
        print('   ', sorted(mir.items()))
