import verify as v
from collections import Counter
from fractions import Fraction as Q
import sys
v.prepare(v.here/sys.argv[1])
B=v.b
A=Counter(v.charges)
v.prepare(v.here/sys.argv[2],True)
q=v.b
U=Counter(v.charges)
def lower(k,z):
 c=Counter()
 for (o,i,j,*key),x in k.items():
  if i+j>=z:c[tuple(key)]+=q**(i+j)*x
 return min(c[-1,-1,0,0,-1]+c[p,t,0,0,-1]+sum(
    min(c[p,t,u,w,l] for l in range(3)) for u,w in v.offsets)
    for p,t in v.product(range(3),repeat=2))
for scale in [1]:
 k=Counter(U)
 k.subtract(A)
 d={z:lower(k,z) for z in range(-1,8)}
 print('D', [round(x/10**6,3) for x in d.values()])
 for shift in range(-2,6):
  a=[q**(-z)*d[max(-1,z)]+q**(1+z+2*shift)*d[max(-1,-1-z-2*shift)] for z in range(-shift,8)]
  print(shift, [round(x/10**6) for x in a], 'min norm',float(min(a)/10**6*B**(-shift)))
