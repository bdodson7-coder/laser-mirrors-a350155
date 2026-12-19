import verify as v
from pathlib import Path
import subprocess
from fractions import Fraction as Q
def caps(path):
    v.prepare(v.here/path,True)
    data=[4,4,1,*v.shape,len(v.charges)]
    for key,x in v.charges.items():data.extend([*key,x])
    count,*flat=map(int,subprocess.check_output([str(v.here/'four.exe')],input=' '.join(map(str,data)),text=True).split())
    assert count==87421248
    print(path,flat,flush=True)
    return flat

A=caps('primary.json')
b=v.b
U=caps('correction.json')
L=[max(x,y) for x,y in zip(A,U)]
o,s,f,a=[L[16*i:16*i+16] for i in range(4)]
d=[max(0,y-x,w-z) for x,y,z,w in zip(o,s,f,a)]
e=[max(0,z-x) for x,z in zip(o,f)]
def cap(n):
    w=[(1-b**(-n))*b/(b-1) if n else b/(b-1),b,b*b,b**3]
    return sum(w[i]*w[j]*o[i*4+j] for i in range(4) for j in range(4))
def orbit(g,n):
    def allowance(r,c):
        return sum(b**(i+j-r-c)*g[4*max(i-r,0)+max(j-c,0)] for i,j in v.cells)
    return max(sum(allowance(r,c) for r,c in [(0,j),(j,n-1),(n-1,n-1-j),(n-1-j,0)]) for j in range(n))
for n in range(1,12):
    M=cap(n if n<11 else 0)
    print(n,float(M), float((4*M+orbit(d,n)+orbit(e,n))/(2*150000000000*b)+b**-n))
