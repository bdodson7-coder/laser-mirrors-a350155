from sim import *
from trace_ring import core_passes
import sys
boards = {'428': B428, '810': B810, '472': B472, '120': B120, '233': B233}
b = boards[sys.argv[1]]; k = int(sys.argv[2])
segs, final = core_passes(b, k)
tot = 0
for s in segs:
    tot += s[2]
    print(('CORE' if s[0] else 'ring'), 'enter', s[1], 'hits %4d' % s[2], 'exit', s[3], 'cum', tot, (' '.join(s[4]) if s[0] else ''))
