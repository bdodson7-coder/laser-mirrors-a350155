"""Joint search over 2-state interfaces (main pass M fixed, resets discovered lazily) and frames
of thickness (tT, tB, tL, tR) around an abstract m-core.  The outer board must realize M and all
discovered resets at the same port labels (labels = (side, k), k in 0,1,c,-2,-1)."""
import sys, os, time, ctypes
import numpy as np
sys.setrecursionlimit(100000)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from thick_designer import reflect, FLIP, kpos, port_in, port_out

class JF:
    def __init__(self, m, th, P, Q, labels, max_calls=10, max_resets=3, max_steps=800, node_limit=None, minM=2):
        tT, tB, tL, tR = th
        self.m, self.N, self.oy, self.ox = m, m + tT + tB, tT, tL
        self.P, self.Q, self.labels = P, Q, labels
        self.in_lab = {}
        for lab in labels:
            c, d = port_in(lab, m)
            self.in_lab[(c, d)] = lab
        self.max_calls, self.max_resets, self.max_steps = max_calls, max_resets, max_steps
        self.node_limit, self.nodes, self.results, self.minM = node_limit, 0, [], minM

    def sim(self, ring0, ring, iface, s, pos, d, calls, hits, k):
        N, m, oy, ox = self.N, self.m, self.oy, self.ox
        steps = 0
        while True:
            self.nodes += 1
            if self.node_limit and self.nodes > self.node_limit:
                raise TimeoutError
            r, c = pos
            if not (0 <= r < N and 0 <= c < N):
                lab = ('T', c) if r < 0 else ('B', c) if r >= N else ('L', r) if c < 0 else ('R', r)
                k(ring0, ring, iface, s, lab, calls, hits); return
            if oy <= r < oy + m and ox <= c < ox + m:
                lab = self.in_lab.get(((r - oy, c - ox), d))
                if lab is None: return
                if sum(calls.values()) >= self.max_calls: return
                if s == 0:
                    if lab != self.P: return
                    out, s2, nm = self.Q, 1, 'M'
                else:
                    if lab not in iface:
                        i2 = dict(iface); i2[lab] = None
                        self.sim(ring0, ring, i2, s, pos, d, calls, hits, k)
                        if sum(1 for v in iface.values() if v is not None) >= self.max_resets: return
                        for out in self.labels:
                            i2 = dict(iface); i2[lab] = out
                            self.sim(ring0, ring, i2, s, pos, d, calls, hits, k)
                        return
                    out = iface[lab]
                    if out is None: return
                    s2, nm = 0, 'R%s%s' % lab
                calls = dict(calls); calls[nm] = calls.get(nm, 0) + 1
                oc, od = port_out(out, m)
                s, d = s2, od
                pos = (oc[0] + oy + od[0], oc[1] + ox + od[1])
                continue
            v = ring.get(pos)
            if v is None:
                for ch in ('.', '\\', '/'):
                    r0 = dict(ring0); r0[pos] = ch
                    r1 = dict(ring); r1[pos] = ch
                    self.sim(r0, r1, iface, s, pos, d, calls, hits, k)
                return
            if v != '.':
                d = reflect(v, d); ring = dict(ring); ring[pos] = FLIP[v]; hits += 1
            pos = (r + d[0], c + d[1])
            steps += 1
            if steps > self.max_steps: return

    def lab_ok(self, lab, want):
        return lab == (want[0], kpos(want[1], self.N))

    def search(self):
        pc, pd = port_in(self.P, self.N)
        def after_M(ring0, ring, iface, s, lab, calls, hits):
            if not self.lab_ok(lab, self.Q): return
            if calls.get('M', 0) < self.minM: return
            self.xend = s
            self.check(ring0, dict(ring), iface, [('M%d' % s, calls, hits)], set(), s)
        self.sim({}, {}, {}, 0, pc, pd, {}, 0, after_M)
        return self.results

    def check(self, ring0, R1, iface, rec, done, x1=1):
        todo = [x for x, v in iface.items() if v is not None and x not in done]
        if not todo:
            self.results.append((dict(ring0), dict(iface), list(rec))); return
        X = todo[0]; Y = iface[X]
        xc, xd = port_in(X, self.N)
        start = dict(ring0); start.update(R1)
        def after(r0, ring, i2, s, lab, calls, hits):
            if s != 0 or not self.lab_ok(lab, Y): return
            for cell, v in ring.items():
                if r0.get(cell) != v: return
            newR1 = dict(R1)
            for cell, v in r0.items():
                if cell not in newR1: newR1[cell] = v
            self.check(r0, newR1, i2, rec + [('R%s%s' % X, calls, hits)], done | {X}, x1)
        self.sim(ring0, start, iface, x1, xc, xd, {}, 0, after)

if __name__ == '__main__':
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)
    m = int(sys.argv[1]); th = tuple(int(x) for x in sys.argv[2].split(','))
    maxc = int(sys.argv[3]); lim = float(sys.argv[4]); minM = int(sys.argv[5]) if len(sys.argv) > 5 else 2
    labels = [(s, k) for s in 'TBLR' for k in (0, 1, 'c', -2, -1)]
    t0 = time.time()
    tot = 0
    for P in labels:
        for Q in labels:
            J = JF(m, th, P, Q, labels, max_calls=maxc, node_limit=int(lim), minM=minM)
            try:
                res = J.search(); st = 'ok'
            except TimeoutError:
                res = J.results; st = 'TIMEOUT'
            tot += 1
            if res or st != 'ok':
                print('P=%s Q=%s %s nodes=%d accepted=%d t=%.0f' % (P, Q, st, J.nodes, len(res), time.time() - t0), flush=True)
                seen = set()
                for ring0, iface, rec in res[:200]:
                    sig = (tuple(sorted((k, v) for k, v in iface.items() if v is not None)), tuple((n, tuple(sorted(c.items())), h) for n, c, h in rec))
                    if sig in seen: continue
                    seen.add(sig)
                    print('    ', rec, {k: v for k, v in iface.items() if v is not None}, sorted((c, v) for c, v in ring0.items() if v != '.'), flush=True)
    print('DONE', tot, 'pairs %.0fs' % (time.time() - t0))
