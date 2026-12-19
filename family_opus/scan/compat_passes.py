"""For each 2022-compatible 5x5 core, list every pass between the two states {S0,S1}."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sim import simulate
from passtable import ports, exit_name
from collections import Counter
rows = []
for line in open(sys.argv[1]):
    h, rb, rc, b = line.split()
    rows.append((int(h), int(rb), int(rc), b.split('|')))
rows.sort(key=lambda t: -t[0])
sig = Counter()
best_by_sig = {}
for h, rb, rc, b in rows:
    m = len(b)
    S0 = list(b)
    _, _, _, S1 = simulate(S0, 0, 0, (1, 0))
    st = {'S0': S0, 'S1': S1}
    extra = []
    for sn in ('S0', 'S1'):
        for (pn, r, c, d) in ports(m):
            hh, ex, dd, fin = simulate(st[sn], r, c, d)
            for tn in ('S0', 'S1'):
                if fin == st[tn]:
                    tag = '%s:%s->%s:%s' % (sn, pn, tn, exit_name(ex, dd, m))
                    if tag in ('S0:T0->S1:B4', 'S1:B0->S0:T4', 'S1:T4->S0:B0'):
                        continue
                    extra.append((tag, hh))
    key = tuple(sorted(t for t, _ in extra))
    sig[key] += 1
    if key not in best_by_sig:
        best_by_sig[key] = (h, rb, rc, '|'.join(b), extra)
for key, cnt in sorted(sig.items(), key=lambda kv: -best_by_sig[kv[0]][0])[:25]:
    print(cnt, best_by_sig[key][:4], best_by_sig[key][4])
