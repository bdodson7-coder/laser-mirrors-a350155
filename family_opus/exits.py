from sim import simulate, B472, B120, B233, B428, B810
from passtable import exit_name, flipb
def diffcells(a, b):
    return [(i, j) for i in range(len(a)) for j in range(len(a)) if a[i][j] != b[i][j]]
for name, b in [('120', B120), ('233', B233), ('472', B472), ('428', B428)]:
    m = len(b)
    h, ex, d, fin = simulate(b, 0, 0, (1, 0))
    D = diffcells(b, fin)
    print(name, 'hits', h, 'exit', exit_name(ex, d, m), 'dir', d, '|D| =', len(D))
    print('   D =', D)
    for row_s, row_f in zip(b, fin):
        print('   ', row_s, '  ', row_f)
