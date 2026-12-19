import verify as v
from fractions import Fraction as Q
import sys
from collections import Counter
def aggregate(f):
 c=Counter()
 for (o,i,j,*k),x in v.charges.items():c[tuple(k)]+=f(i+j)*x
 return min(c[-1,-1,0,0,-1]+c[p,q,0,0,-1]+sum(
       min(c[p,q,u,w,z] for z in range(3)) for u,w in v.offsets)
       for p,q in v.product(range(3),repeat=2))
for arg in sys.argv[1:]:
 v.prepare(v.here/arg)
 for q in [1.5,1.8,2,2.15,2.25,2.3,2.32]:
  g=[aggregate(lambda d:-q**d if d>=z else 0)/q**z for z in range(-1,7)]
  a=[q**z*g[0]+g[z+1] for z in range(6)]
  print(q,[round(x/v.delta,1) for x in g],round(min(a)/v.delta,1))
