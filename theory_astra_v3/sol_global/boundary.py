"""Audit exact boundary-cap refinement. Run from any working directory."""
from fractions import Fraction as Q
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
import verify as v

v.prepare(here.parent / "int_l2_2.315.json")
H, W = len(v.shape), len(v.shape[0])
data = [H, W, int(v.sym), *v.shape, len(v.charges)]
for key, value in v.charges.items():
    data.extend([*key, value])
count, *flat = map(int, subprocess.check_output(
    [str(here / "boundary.exe")], input=" ".join(map(str, data)), text=True
).split())
assert len(flat) == 4 * H * W
caps = [flat[k*H*W:(k+1)*H*W] for k in range(4)]
print("count", count, "caps", caps, flush=True)

b, delta = v.b, v.delta
w = [b/(b-1)] + [b**i for i in range(1, max(H, W))]
def uniform(cap):
    return sum(w[i]*w[j]*cap[i*W+j] for i in range(H) for j in range(W))

ordinary, start, finish, both = caps
D1 = [max(0, s-o, u-f) for o, s, f, u in zip(*caps)]
D2 = [max(0, f-o) for o, f in zip(ordinary, finish)]

def excess(cap, r, c):
    return sum(b**(i+j-r-c)*cap[max(0,i-r)*W+max(0,j-c)] for i,j in v.cells)

def pair(cap, r, c, n):
    return (excess(cap,r,c) + excess(cap,c,n-1-r) + excess(cap,n-1-r,n-1-c) + excess(cap,n-1-c,r)) / 2

def frame(n):
    return {(r,c) for j in range(n) for r,c in [(0,j),(j,0),(n-1,j),(j,n-1)]}

def allowances(n):
    return max(pair(D1,r,c,n) for r,c in frame(n))+max(pair(D2,r,c,n) for r,c in frame(n))

# For n >= tail, both end orbits are monotone by side-position clipping and convexity.
tail = int(sys.argv[1]) if len(sys.argv)>1 else 32
assert tail >= 2*max(H,W)-1
tail_allowance = allowances(tail)
old = (1/b) + 2*uniform(both)/(delta*b*(1+b))
best = b**(-tail)+ (2*uniform(ordinary)+tail_allowance)/(delta*b*(1+b))
finite = 162*(Q(12,5)/b)**(tail-1)  # Existing theorem covers n below tail.
print("ordinary M", float(uniform(ordinary)), "generic M", float(uniform(both)))
print("tail allowance",float(tail_allowance), "tail constant",float(best), "finite",float(finite))
print("generic constant", float(old), "improved constant", float(max(best,finite)))


bound=max(best,finite)
print("exact integer prefactor", (bound.numerator+bound.denominator-1)//bound.denominator)
