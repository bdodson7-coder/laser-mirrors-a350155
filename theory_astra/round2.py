"""Verify both round 2 bounds and replay both orientations of each witness."""
from critical import (HERE, P, L, H, D, RADIX, Q, bounds, derivative, lower, upper,
                      polynomial_bounds, enclosure, v, json)
from collections import Counter
import specialize
from itertools import product
def partial(W,V,b,start):
    # Lower bound on each retained term of V-W even before the environment minimum.
    def term(x,y):
        return Q(y,10**6)-enclosure(x)[1]
    ext=sum(b**(i+j)*term(W[h][i],V[h][i]) for i in range(3)
            for h,j in enumerate((-1,2)) if i+j>=start)
    T={}
    for key in W[2].keys()|V[2].keys():
        w=W[2].get(key,[0]*6);z=V[2].get(key,[0]*6)
        T[key]=sum(b**(i+j)*term(w[2*i+j],z[2*i+j]) for i,j in v.sites if i+j>=start)
    return ext+min(T.get(p,0)+sum(min(T.get(p+d+(z,),0) for z in range(3))
                                for d in v.offsets) for p in product(range(3),repeat=2))


def ledger(hist,table):
    # Accumulate integer or packed polynomial coefficients before any weighting.
    low,high,charges=table
    out=Counter()
    zero=[0]*6
    for (r,c,vertical,pat),m in hist.items():
        for i,j in product(range(3),range(-1,3)):
            if j==-1:x=low[i]
            elif j==2:x=high[i]
            else:
                pos=2*i+j
                x=charges.get(pat[:2],zero)[pos]
                for d,z in zip(v.offsets,pat[2:]):
                    x+=charges.get(pat[:2]+d+(z,),zero)[pos]
            anchor=(r-j,c-i) if vertical else (r-i,c-j)
            out[anchor]+=m*x
    return out

def replay(W,V,A,B,b,M,J):
    lo,hi=Q(L,D),Q(H,D)
    print('n hits visits floor(35*(L/D)^n)')
    for n,h in enumerate([1,6,18,49,120,233,472,810,1768,3302,7140,13282,28640,53214],1):
        T=n-1
        lower_sum=upper_sum=0
        for rot in (False,True):
            visits,hist=v.replay(n,h,rot)
            assert visits*7*3022206<RADIX//2
            w,z=ledger(hist,W),ledger(hist,V)
            assert w.keys()==z.keys()
            for (r,c),packed in w.items():
                t=r+c;i=max(0,-r);j=max(0,-c)
                assert -2<=r<n and -2<=c<n
                x,y=enclosure(packed)
                u=Q(z[r,c],10**6)
                assert y<=A[i][j] and u<=Q(B[i][j],10**6)
                # beta^-t W + b^(T-t) beta^-T (V-W) for t<=T.
                vals=[a**(-t)*e for e in (x,y) for a in (lo,hi)]
                lower_sum+=min(vals);upper_sum+=max(vals)
                if t<=T:
                    vals=[b**(T-t)*a**(-T)*(u-e) for e in (x,y) for a in (lo,hi)]
                    lower_sum+=min(vals);upper_sum+=max(vals)
        assert (visits-1)*J*lo**(-T)<=lower_sum<=upper_sum<=2*M
        assert h<=visits<=35*lo**n
        print(n,h,visits,(35*lo**n)//1)

def verify():
    assert bounds(P,L,L)[1]<0<bounds(P,H,H)[0] and bounds(derivative(P))[0]>0
    print('critical root between',L,'/',D,'and',H,'/',D)
    lower()
    W=upper()
    A=polynomial_bounds(W)
    assert A==[[258,202,149],[202,129,84],[149,84,10]]
    b,*V=v.read(HERE/'blend.json')
    assert b==Q(9,5)
    _,B=v.local_bounds(b,*V)
    assert all(B[i][j]<=10**6*A[i][j] for i,j in product(range(3),repeat=2))
    w=[Q(L,L-D),Q(H,D),Q(H,D)**2]
    M=sum(w[i]*w[j]*A[i][j] for i,j in product(range(3),repeat=2))
    assert M<8478
    ds=[partial(W,V,b,j) for j in range(-1,5)]+[0]
    print('partial lower bounds, rounded down to hundredths',[int((100*d)//1) for d in ds],'/100')
    J=211
    assert ds[0]>0
    # Past z=5 the second contribution vanishes and the first only increases.
    paired=[b**(z+1)*ds[0]+b**(-z)*ds[z+1] for z in range(6)]
    print('paired lower bounds, rounded down',[int(d//1) for d in paired])
    assert min(paired)>J
    assert (1+2*8478/Q(J))*Q(D,L)<35
    print('M < 8478, paired contribution > 211, uniform constant 35')
    v.small=json.loads((HERE/'small.json').read_text())
    replay(W,V,A,B,b,M,J)
    assert specialize.make()==(HERE/'sharp.json').read_text()
    C=v.verify(HERE/'sharp.json')
    assert C+Q(D,H)<263000000000
    print('standalone rational constant 263000000000')
    print('PASS')
if __name__=='__main__':
    verify()
