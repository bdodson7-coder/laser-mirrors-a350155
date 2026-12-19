"""Enumerate R180∘T-invariant 2-state interfaces (main pass + resets) and run palgen (C++)
for frame thickness t.  Report any design whose main pass calls M more than 4^t times or
with 4^t calls but different structure from 2022^t."""
import sys, os, subprocess, itertools, time, re
EXE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cpp', 'palgen.exe')
m = int(sys.argv[1]); t = int(sys.argv[2]); limit = sys.argv[3]; mode = sys.argv[4] if len(sys.argv) > 4 else 'one'
OFF = ['0', '1', 'c', '-2', '-1']
def neg(k): return 'c' if k == 'c' else str(-1 - int(k))
def r180(side, k):
    return ({'T': 'B', 'B': 'T', 'L': 'R', 'R': 'L'}[side], neg(k))
ports = [(s, k) for s in 'TBLR' for k in OFF]
selfsym = [((s, k), r180(s, k)) for (s, k) in ports]
pairs = []
seen = set()
for X in ports:
    for Y in ports:
        if Y == X or Y == r180(*X):
            continue
        a = (X, Y); b = (r180(*Y), r180(*X))
        key = tuple(sorted([a, b]))
        if key in seen: continue
        seen.add(key); pairs.append(key)
orbits = [[s] for s in selfsym] + [list(p) for p in pairs]
def fmt(s, X, s2, Y): return '%d:%s:%s:%d:%s:%s' % (s, X[0], X[1], s2, Y[0], Y[1])
t0 = time.time()
out = open('scan/palgen_enum_m%d_t%d_%s.log' % (m, t, mode), 'w')
def run(P, resets):
    Q = r180(*P)
    args = [EXE, str(m), str(t), limit, 'NUL', '60', fmt(0, P, 1, Q)] + [fmt(1, X, 0, Y) for (X, Y) in resets]
    r = subprocess.run(args, capture_output=True, text=True)
    txt = r.stdout
    designs = [l for l in txt.splitlines() if 'DESIGN' in l]
    done = [l for l in txt.splitlines() if l.startswith('DONE')]
    best = 0
    for l in designs:
        mm = re.search(r"M''=(\d+)M", l)
        if mm: best = max(best, int(mm.group(1)))
    line = 'P=%s resets=%s designs=%d bestM=%d %s' % (P, resets, len(designs), best, done[0] if done else txt[-200:])
    out.write(line + '\n'); out.flush()
    if best >= 4 ** t:
        for l in designs[:5]:
            out.write('    ' + l + '\n')
        out.flush()
        print(line, flush=True)
        for l in designs[:3]: print('   ', l, flush=True)
    return best
cnt = 0
for P in [('T', '0'), ('T', '1'), ('T', 'c')]:
    if mode == 'one':
        sets = [o for o in orbits]
    else:
        sets = [a + b for a, b in itertools.combinations([[s] for s in selfsym], 2)]
    for rs in sets:
        run(P, rs); cnt += 1
print('DONE', cnt, 'runs, %.0fs' % (time.time() - t0))
out.write('DONE %d runs %.0fs\n' % (cnt, time.time() - t0))
