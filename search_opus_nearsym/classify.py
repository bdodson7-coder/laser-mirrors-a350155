# For every board (V + n rows) in a file: hits (independent sim) + min broken pairs per exact palindrome class.
import sys
from midscan2 import scan, sim
L=[l.rstrip('\r\n') for l in open(sys.argv[1])]; n=int(sys.argv[2]); seen=set()
for i,l in enumerate(L):
    if l.strip()=='V' and i+n<len(L):
        rows=tuple(L[i+1:i+1+n])
        if rows in seen: continue
        seen.add(rows); s=scan(list(rows),l.index('V')); pal=[k for k,v in s.items() if v[0]==0]
        print(sim(list(rows),l.index('V')), 'PALINDROME '+','.join(pal) if pal else 'ASYMMETRIC', dict(sorted(s.items())), rows[0])
