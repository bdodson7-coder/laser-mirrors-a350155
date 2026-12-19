"""Joint search over (2-state core interface, width-1 ring) pairs.

Abstract core of size m with states 0 (=S0) and 1 (=S1).
  M  : (0, P) -> (1, Q)                       fixed
  resets: (1, X) -> (0, Y)                    discovered lazily
Ring: width-1 frame of the (m+2)-board, cells decided lazily.
Accept when the outer board realizes M and every reset at the same port labels,
using only interface passes of the core.  Reports call matrix and ring hits.
Port labels: (side, k) with k in {0,1,'c',-2,-1}  ('c' = centre, m odd).
"""
import sys, itertools
import numpy as np
sys.setrecursionlimit(100000)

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

class Joint:
    def __init__(self, m, P, Q, labels, max_calls=14, max_resets=3, max_steps=600,
                 allow_s0_cheap=False):
        self.m, self.N = m, m + 2
        self.P, self.Q = P, Q
        self.labels = labels
        # core port lookup: (cell, inward dir) -> label ; exits: label -> (cell, outward dir)
        self.in_lab = {}
        for lab in labels:
            c, d = port_in(lab, m)
            self.in_lab[(c, d)] = lab
        self.max_calls, self.max_resets, self.max_steps = max_calls, max_resets, max_steps
        self.results = []
        self.nodes = 0

    # ---------- simulation of one outer pass with lazy ring + lazy interface ----------
    def sim(self, ring0, ring, iface, s, pos, d, calls, hits, k):
        """k(ring0, ring, iface, s, exitlab, calls, hits) at board exit."""
        N, m = self.N, self.m
        steps = 0
        while True:
            self.nodes += 1
            r, c = pos
            if not (0 <= r < N and 0 <= c < N):
                # exit label on outer board
                lab = None
                if r < 0: lab = ('T', c)
                elif r >= N: lab = ('B', c)
                elif c < 0: lab = ('L', r)
                else: lab = ('R', r)
                k(ring0, ring, iface, s, lab, calls, hits)
                return
            if 1 <= r <= N - 2 and 1 <= c <= N - 2:
                cc = (r - 1, c - 1)
                lab = self.in_lab.get((cc, d))
                if lab is None:
                    return  # entering core at a non-port position (impossible geometrically)
                if sum(calls.values()) >= self.max_calls:
                    return
                if s == 0:
                    if lab != self.P:
                        return
                    out = self.Q; s2 = 1; name = 'M'
                    calls2 = dict(calls); calls2[name] = calls2.get(name, 0) + 1
                    oc, od = port_out(out, m)
                    self.sim(ring0, ring, iface, s2, (oc[0] + 1 + od[0], oc[1] + 1 + od[1]), od, calls2, hits, k)
                    return
                # s == 1 : reset
                key = lab
                if key in iface:
                    if iface[key] is None:
                        return
                    out = iface[key]
                    calls2 = dict(calls); nm = 'R' + str(key); calls2[nm] = calls2.get(nm, 0) + 1
                    oc, od = port_out(out, m)
                    self.sim(ring0, ring, iface, 0, (oc[0] + 1 + od[0], oc[1] + 1 + od[1]), od, calls2, hits, k)
                    return
                # undecided: forbid, or create reset to any exit label
                i2 = dict(iface); i2[key] = None
                self.sim(ring0, ring, i2, s, pos, d, calls, hits, k)
                if sum(1 for v in iface.values() if v is not None) >= self.max_resets:
                    return
                for out in self.labels:
                    if out == key:
                        continue
                    i2 = dict(iface); i2[key] = out
                    self.sim(ring0, ring, i2, s, pos, d, calls, hits, k)
                return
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

    def outer_label_ok(self, lab, want):
        """compare exit label (side, absolute idx) on N-board with interface label."""
        side, k = want
        return lab == (side, kpos(k, self.N))

    def search(self):
        N = self.N
        pc, pd = port_in(self.P, N)
        def after_M(ring0, ring, iface, s, lab, calls, hits):
            if s != 1 or not self.outer_label_ok(lab, self.Q):
                return
            if calls.get('M', 0) < 2:
                return
            R1 = dict(ring)
            self.check_resets(ring0, R1, iface, [('M', calls, hits)], set())
        self.sim({}, {}, {}, 0, pc, pd, {}, 0, after_M)
        return self.results

    def check_resets(self, ring0, R1, iface, rec, done):
        todo = [x for x, v in iface.items() if v is not None and x not in done]
        if not todo:
            self.results.append((dict(ring0), dict(iface), list(rec)))
            return
        X = todo[0]; Y = iface[X]
        N = self.N
        xc, xd = port_in(X, N)
        start_ring = dict(ring0); start_ring.update(R1)
        def after_R(r0, ring, i2, s, lab, calls, hits):
            if s != 0 or not self.outer_label_ok(lab, Y):
                return
            # final ring must equal R0 on all decided cells
            for cell, v in ring.items():
                if r0.get(cell) != v:
                    return
            # R1 must be extended by newly decided cells (they equal R0 values)
            newR1 = dict(R1)
            for cell, v in r0.items():
                if cell not in newR1:
                    newR1[cell] = v
            self.check_resets(r0, newR1, i2, rec + [('R' + str(X), calls, hits)], done | {X})
        # ring state at start of reset: R1 on cells decided so far (others undecided = R0 later)
        self.sim_reset(ring0, R1, iface, xc, xd, after_R)

    def sim_reset(self, ring0, R1, iface, pos, d, k):
        # cells decided later in this pass must be added to ring0 too (same value in R0 and R1)
        self.sim(ring0, dict(R1), iface, 1, pos, d, {}, 0, k)

def analyze(results):
    out = []
    for ring0, iface, rec in results:
        labs = ['M'] + ['R' + str(x) for x, v in iface.items() if v is not None]
        A = np.zeros((len(labs), len(labs)))
        H = {}
        for name, calls, hits in rec:
            i = labs.index(name)
            for nm, cnt in calls.items():
                A[i, labs.index(nm)] = cnt
            H[name] = hits
        rho = max(abs(np.linalg.eigvals(A)))
        out.append((rho, labs, A, H, {c: v for c, v in ring0.items() if v != '.'}, {x: v for x, v in iface.items() if v is not None}))
    out.sort(key=lambda t: -t[0])
    return out

if __name__ == '__main__':
    import time
    m = 5
    labels = [(s, k) for s in 'TBLR' for k in (0, 1, 'c', -2, -1)]
    t0 = time.time()
    J = Joint(m, ('T', 0), ('B', -1), labels, max_calls=int(sys.argv[1]) if len(sys.argv) > 1 else 8)
    res = J.search()
    out = analyze(res)
    print('nodes', J.nodes, 'accepted', len(out), 'time %.1f' % (time.time() - t0))
    for rho, labs, A, H, mir, iface in out[:20]:
        print('rho=%.3f' % rho, labs, A.tolist(), H, iface, sorted(mir.items()))
