"""Joint search over general 2-state interfaces and width-1 rings.

Core states 0,1.  M: (0,P)->(1,Q) fixed.  Every other pass (s, X) -> (s2, Y) for
s,s2 in {0,1}, any exit Y (including Y == X), is discovered lazily (or forbidden).
The outer (m+2)-board must realize M and every discovered pass at the same labels.
"""
import sys, os, time, ctypes
import numpy as np
sys.setrecursionlimit(100000)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from thick_designer import reflect, FLIP, kpos, port_in, port_out

class Joint2:
    def __init__(self, m, P, Q, labels, max_calls=10, max_passes=4, max_steps=600, node_limit=None):
        self.m, self.N = m, m + 2
        self.P, self.Q = P, Q
        self.labels = labels
        self.in_lab = {}
        for lab in labels:
            c, d = port_in(lab, m)
            self.in_lab[(c, d)] = lab
        self.max_calls, self.max_passes, self.max_steps = max_calls, max_passes, max_steps
        self.results = []
        self.nodes = 0
        self.node_limit = node_limit

    def sim(self, ring0, ring, iface, s, pos, d, calls, hits, k):
        N, m = self.N, self.m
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
                k(ring0, ring, iface, s, lab, calls, hits)
                return
            if 1 <= r <= N - 2 and 1 <= c <= N - 2:
                lab = self.in_lab.get(((r - 1, c - 1), d))
                if lab is None:
                    return
                if sum(calls.values()) >= self.max_calls:
                    return
                key = (s, lab)
                if s == 0 and lab == self.P:
                    val = (1, self.Q)
                else:
                    val = iface.get(key, 'undef')
                if val == 'undef':
                    i2 = dict(iface); i2[key] = None
                    self.sim(ring0, ring, i2, s, pos, d, calls, hits, k)
                    if sum(1 for v in iface.values() if v is not None) >= self.max_passes:
                        return
                    for s2 in (0, 1):
                        for out in self.labels:
                            i2 = dict(iface); i2[key] = (s2, out)
                            self.sim(ring0, ring, i2, s, pos, d, calls, hits, k)
                    return
                if val is None:
                    return
                s2, out = val
                nm = 'M' if key == (0, self.P) else '%d%s%s' % (key[0], key[1][0], key[1][1])
                calls = dict(calls); calls[nm] = calls.get(nm, 0) + 1
                oc, od = port_out(out, m)
                s = s2; d = od
                pos = (oc[0] + 1 + od[0], oc[1] + 1 + od[1])
                continue
            v = ring.get(pos)
            if v is None:
                for ch in ('.', '\\', '/'):
                    r0 = dict(ring0); r0[pos] = ch
                    r1 = dict(ring); r1[pos] = ch
                    self.sim(r0, r1, iface, s, pos, d, calls, hits, k)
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
        pc, pd = port_in(self.P, self.N)
        def after_M(ring0, ring, iface, s, lab, calls, hits):
            if s != 1 or not self.lab_ok(lab, self.Q):
                return
            if calls.get('M', 0) < 3:
                return
            self.check(ring0, dict(ring), iface, [('M', calls, hits)], set())
        self.sim({}, {}, {}, 0, pc, pd, {}, 0, after_M)
        return self.results

    def check(self, ring0, R1, iface, rec, done):
        todo = [x for x, v in iface.items() if v is not None and x not in done]
        if not todo:
            self.results.append((dict(ring0), dict(iface), list(rec)))
            return
        key = todo[0]; s, X = key; s2, Y = iface[key]
        xc, xd = port_in(X, self.N)
        start = dict(ring0)
        if s == 1:
            start.update(R1)
        def after(r0, ring, i2, s_end, lab, calls, hits):
            if s_end != s2 or not self.lab_ok(lab, Y):
                return
            for cell, v in ring.items():
                w = r0.get(cell) if s2 == 0 else R1.get(cell, r0.get(cell))
                if w != v:
                    return
            newR1 = dict(R1)
            for cell, v in r0.items():
                if cell not in newR1:
                    newR1[cell] = v
            nm = '%d%s%s' % (s, X[0], X[1])
            self.check(r0, newR1, i2, rec + [(nm, calls, hits)], done | {key})
        self.sim(ring0, start, iface, s, xc, xd, {}, 0, after)

if __name__ == '__main__':
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)
    m = 5
    labels = [(s, k) for s in 'TBLR' for k in (0, 1, 'c', -2, -1)]
    maxc = int(sys.argv[1]); maxp = int(sys.argv[2]); lim = float(sys.argv[3])
    t0 = time.time()
    for P in [('T', 0), ('T', 1), ('T', 'c')]:
        for Q in labels:
            J = Joint2(m, P, Q, labels, max_calls=maxc, max_passes=maxp, node_limit=int(lim))
            try:
                res = J.search(); st = 'ok'
            except TimeoutError:
                res = J.results; st = 'TIMEOUT'
            line = 'P=%s Q=%s %s nodes=%d accepted=%d t=%.0f' % (P, Q, st, J.nodes, len(res), time.time() - t0)
            print(line, flush=True)
            seen = set()
            for ring0, iface, rec in res:
                Mc = rec[0][1].get('M', 0)
                sig = (tuple(sorted((k, v) for k, v in iface.items() if v is not None)), Mc)
                if sig in seen: continue
                seen.add(sig)
                print('   M-calls=%d' % Mc, rec, {k: v for k, v in iface.items() if v is not None},
                      sorted((c, v) for c, v in ring0.items() if v != '.'), flush=True)
    print('DONE %.0f' % (time.time() - t0))
