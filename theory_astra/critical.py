"""Exact critical base of the original pair + six third sites (mode 7) LP.
Standard library only. Charge and cycle polynomials have constant term first.
"""
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
from fractions import Fraction as Q
import json
import verify as v
import obstruction as o
HERE=Path(__file__).resolve().parent
P=[180,110,-2268,-1090,2939,-647,-3,-1898,-132,-1202,-26,-211,-183,-93,21,39]
L,H,D=23463168442,23463168444,10**10

def add(target,row,scale=1,shift=0):
    assert shift>=0
    for j,x in enumerate(row):
        target[j+shift]+=scale*x
def poly(row):
    return [row.get(i,0) for i in range(max(row,default=0)+1)]
def derivative(row):
    return [i*c for i,c in enumerate(row)][1:]
def eval_at(row,x):
    r=0
    for y in reversed(row):r=r*x+y
    return r
def bounds(row,lo=L,hi=H):
    # Interval Horner at [lo/D,hi/D], with common denominator D^degree.
    a=b=0; den=1
    for c in reversed(row):
        a=a*(lo if a>=0 else hi)+c*den
        b=b*(hi if b>=0 else lo)+c*den
        den*=D
    return a,b
def factor(row):
    # Exact division by P over Q via pseudo-division. Extra scalar is positive.
    q=[0]*max(0,len(row)-len(P)+1)
    r=row[:]
    for j in reversed(range(len(q))):
        t=r.pop()
        q=[x*P[-1] for x in q];q[j]=t
        r=[x*P[-1] for x in r]
        for i,y in enumerate(P[:-1]):r[i+j]-=t*y
    assert not any(r)
    return q

def lower():
    data=json.loads((HERE/'lower.json').read_text())
    total=defaultdict(lambda:defaultdict(int))
    for cy,w in data:
        assert all(type(c) is int for c in w)
        if bounds(w)[0]<=0:
            factor(w)  # exactly zero at the root
        for key,m in o.counts(cy).items():add(total[key],w,m)
    assert bounds(poly(total[(),0,-1]))[0]>0
    scales=defaultdict(int)
    for p in range(3):
        for q in range(3):add(scales,poly(total[(p,q),0,0]))
    add(scales,poly(total[(),0,-1]),-1,1)
    assert not any(scales.values())
    for k in {k for k,i,j in total}:
        points=sorted(o.locations(k),key=sum)
        r,c=points[0]
        for i,j in points[1:]:
            diff=defaultdict(int)
            add(diff,poly(total[k,r,c]),1,i+j-r-c)
            add(diff,poly(total[k,i,j]),-1)
            assert not any(diff.values())
    print('lower: closed cycles',len(data),'visits',sum(len(c) for c,w in data),'synchronized keys',len({k for k,i,j in total}),flush=True)

RADIX=2**64
def unpack(n):
    a=[]
    while n:
        n,x=divmod(n,RADIX)
        if x>=RADIX//2:
            n+=1;x-=RADIX
        a.append(x)
    return a

def upper():
    # Use the negative of the stored vectors, so the aggregate increases at the root.
    raw=json.loads((HERE/'polynomial.json').read_text())
    low=[0]*3;high=[0]*3;charges={}
    sums=defaultdict(lambda:defaultdict(int))
    largest=0;seen=set()
    for (key,i,j),coeff in raw:
        k=tuple(key)
        assert all(type(x) is int for x in [i,j]+key+coeff)
        assert (k,i,j) not in seen and (i,j) in o.locations(k)
        seen.add((k,i,j))
        assert not k or (len(k) in (2,5) and all(x in range(3) for x in k[:2]))
        if len(k)==5:
            assert all(k[:2]) and k[2:4] in v.offsets and k[-1] in range(3)
        largest=max(largest,max(map(abs,coeff)))
        add(sums[k],coeff,-1,i+j+1)
        cost=-eval_at(coeff,RADIX)
        if not k:(low if j==-1 else high)[i]=cost
        else:charges.setdefault(k,[0]*6)[2*i+j]=cost
    assert all(not any(f.values()) for k,f in sums.items() if k)
    quotient=factor(poly(sums[()]))
    assert bounds(quotient)[0]>0
    print('upper: terms',len(raw),'rows',len(charges),'max coefficient',largest,flush=True)
    # Each transition adds at most 7 charges per step and 2 port charges.
    # Synchronous relaxation uses walks of length <= 500. All differences fit.
    cap=(7*(4*9*512+1)+2)*largest
    assert 1004*cap<RADIX//2

    assert all(len(row)<=32 for k,row in raw)
    return low,high,charges

@lru_cache(None)
def value(n):
    # Common denominator D^31 at L/D. This is only used to choose candidate paths.
    a=unpack(n)
    return bounds(a,L,L)[0]*D**(32-len(a))

@lru_cache(None)
def enclosure(n):
    a=unpack(n)
    lo,hi=bounds(a)
    d=D**max(0,len(a)-1)*10**12
    return Q(lo,d),Q(hi,d)

def local(graph):
    # Candidate potentials consist of sums of actual path polynomials.
    f=[0]*len(graph)
    outgoing=[[] for _ in graph]
    for s,row in enumerate(graph):
        for t,g,x,y in row:
            if y is not None:
                if value(g+y)>value(f[t]):f[t]=g+y
                if x is not None:
                    outgoing[s].append((t,g+x+y,value(g+x+y)))
    a=list(map(value,f))
    for step in range(500):
        nf=f[:];na=a[:]
        for s,row in enumerate(outgoing):
            for t,g,z in row:
                if a[s]+z>na[t]:
                    na[t]=a[s]+z;nf[t]=f[s]+g
        if na==a:break
        f,a=nf,na
    else:raise ArithmeticError('no polynomial potential found')
    # Prove each of the four conditions on the full isolating interval.
    slacks=set(f); finals=set(f)
    for s,row in enumerate(graph):
        for t,g,x,y in row:
            finals.add(g)
            if x is not None:finals.add(f[s]+g+x)
            if y is not None:
                slacks.add(f[t]-g-y)
                if x is not None:slacks.add(f[t]-f[s]-g-x-y)
    for d in slacks:assert enclosure(d)[0]>=0,(unpack(d),enclosure(d))
    return max(-(-enclosure(z)[1]//1) for z in finals)

def polynomial_bounds(W):
    table=[[0]*3 for _ in range(3)]
    count=0
    for r in range(3):
        for c in range(3):
            for i in range(r,3):
                for j in range(c,3):
                    graph=v.transitions(*W,(r,c,i,j))
                    h,w=i-r+1,j-c+1
                    assert len(graph)==3**(h*w) and all(len(row)==2*(h+w) for row in graph)
                    count+=len(graph)*2*(h+w)
                    table[r][c]=max(table[r][c],local(graph))
    assert count==270000
    print('polynomial transitions',count,'bounds',table,flush=True)
    return table
if __name__=='__main__':
    assert bounds(P,L,L)[1]<0<bounds(P,H,H)[0] and bounds(derivative(P))[0]>0
    print('critical root in',L,'/',D,'to',H,'/',D)
    lower()
    polynomial_bounds(upper())
