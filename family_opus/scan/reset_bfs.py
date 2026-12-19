"""BFS: can a short sequence of passes bring a good board from S1 back to S0 (or to another
useful state such as one where the main pass can be repeated)?"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sim import simulate, B120, B472, B233
from passtable import ports, exit_name
def key(b): return '|'.join(b)
for name, b in [('120', B120), ('233', B233), ('472', B472)]:
    m = len(b)
    S0 = list(b)
    _, _, _, S1 = simulate(S0, 0, 0, (1, 0))
    goal = key(S0)
    frontier = {key(S1): []}
    seen = {key(S1)}
    found = None
    for depth in range(1, 4):
        nxt = {}
        for k, path in frontier.items():
            st = k.split('|')
            for (pn, r, c, d) in ports(m):
                h, ex, dd, fin = simulate(st, r, c, d)
                fk = key(fin)
                if fk == goal:
                    found = path + [(pn, exit_name(ex, dd, m), h)]
                    break
                if fk not in seen:
                    seen.add(fk); nxt[fk] = path + [(pn, exit_name(ex, dd, m), h)]
            if found: break
        print(name, 'depth', depth, 'states', len(seen), 'found' if found else '', found if found else '', flush=True)
        if found: break
        frontier = nxt
        if len(frontier) > 20000: break
