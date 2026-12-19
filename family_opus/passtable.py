from sim import simulate, B428, B810
import sys

def ports(m):
    out = []
    for s in range(m):
        out.append(('T%d' % s, 0, s, (1, 0)))
        out.append(('B%d' % s, m - 1, s, (-1, 0)))
        out.append(('L%d' % s, s, 0, (0, 1)))
        out.append(('R%d' % s, s, m - 1, (0, -1)))
    return out

def exit_name(ex, d, m):
    r, c = ex
    if r < 0: return 'T%d' % c
    if r >= m: return 'B%d' % c
    if c < 0: return 'L%d' % r
    return 'R%d' % r

def flipb(b):
    return [x.translate(str.maketrans('\\/', '/\\')) for x in b]

def table(core):
    m = len(core)
    S0 = list(core)
    _, _, _, S1 = simulate(S0, 0, 0, (1, 0))
    states = {'S0': S0, 'S1': S1, 'fS0': flipb(S0), 'fS1': flipb(S1)}
    for sname in ('S0', 'S1'):
        st = states[sname]
        print('from', sname)
        for (pn, r, c, d) in ports(m):
            h, ex, dd, fin = simulate(st, r, c, d)
            lab = [k for k, v in states.items() if v == fin]
            lab = lab[0] if lab else ('diff%d' % sum(a != b for x, y in zip(fin, st) for a, b in zip(x, y)))
            print('   in %-4s -> out %-4s hits %4d  final %s' % (pn, exit_name(ex, dd, m), h, lab))

if __name__ == "__main__":
    core = [row[1:-1] for row in B428[1:-1]]
    table(core)
