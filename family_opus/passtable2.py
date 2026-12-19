from sim import simulate, B472, B120, B233
from passtable import ports, exit_name, flipb
import sys
def r180(b): return [x[::-1] for x in b[::-1]]
def ud(b): return [x for x in b[::-1]]
def lr(b): return [x[::-1] for x in b]
def tr(b): return [''.join(b[j][i] for j in range(len(b))) for i in range(len(b))]
for name, b in [('120', B120), ('472', B472), ('233', B233)]:
    m = len(b)
    S0 = list(b)
    _, _, _, S1 = simulate(S0, 0, 0, (1, 0))
    named = {'S0': S0, 'S1': S1}
    for k, f in [('fl', flipb), ('ud', ud), ('lr', lr), ('r180', r180), ('tr', tr)]:
        for base in ('S0', 'S1'):
            named[k + base] = f(named[base])
    print('board', name)
    for sname in ('S0', 'S1'):
        st = named[sname]
        for (pn, r, c, d) in ports(m):
            h, ex, dd, fin = simulate(st, r, c, d)
            lab = [k for k, v in named.items() if v == fin]
            if lab or h > 20:
                print('   from %s in %-4s -> out %-4s hits %4d final %s' % (sname, pn, exit_name(ex, dd, m), h, lab))
