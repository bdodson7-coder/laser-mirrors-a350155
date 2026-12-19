import sys
from sim import simulate
from passtable import flipb
from collections import Counter
fn = sys.argv[1]
rows = []
for line in open(fn):
    h, rb, rc, b = line.split()
    rows.append((int(h), int(rb), int(rc), b.split('|')))
def r180(b):
    return [x[::-1] for x in b[::-1]]
pal = 0; stats = Counter(); topnp = []
for h, rb, rc, b in rows:
    _, _, _, S1 = simulate(b, 0, 0, (1, 0))
    isp = (S1 == flipb(r180(b)))
    pal += isp
    stats[(isp, rb == rc)] += 1
    if not isp:
        topnp.append((h, rb, rc, b))
print('total', len(rows), 'R180-palindromic', pal, stats)
topnp.sort(reverse=True)
for t in topnp[:5]:
    print(t)
