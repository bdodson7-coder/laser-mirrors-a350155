"""Exact obstruction for the original mode-7 charges, using closed 3x3 visits."""

from collections import Counter
from itertools import product

import verify as v

def counts(cycle):
    # A visit is encoded by 12 * ternary state (least significant cell first)
    # plus the entry port (top, left, bottom or right, in increasing coordinate).
    c=Counter()
    assert cycle
    for event,after in zip(cycle,cycle[1:]+cycle[:1]):
        assert type(event) is int and 0<=event<12*3**9
        state,port=divmod(event,12)
        g=[state//3**k%3 for k in range(9)]
        side,i=divmod(port,3)
        r,x,dr,dx=[(0,i,1,0),(i,0,0,1),(2,i,-1,0),(i,2,0,-1)][side]
        c[(),i,-1 if side<2 else 2]+=1
        for _ in range(4*9*512+1):
            pos=3*r+x
            m=g[pos]
            if m==1:dr,dx=dx,dr
            if m==2:dr,dx=-dx,-dr
            g[pos]=v.flip[m]
            y,z=r+dr,x+dx
            if min(y,z)<0 or max(y,z)>2:
                c[(),x if dr else r,-1 if min(y,z)<0 else 2]+=1
                break
            i,j=(x,min(y,r)) if dr else (r,min(z,x))
            def code(u,w):
                q=g[3*w+u if dr else 3*u+w]
                return q if dr+dx>0 else v.flip[q]
            pair=code(i,j),code(i,j+1)
            c[pair,i,j]+=1
            if all(pair):
                for di,dj in v.offsets:
                    if 0<=i+di<3 and 0<=j+dj<3:
                        c[pair+(di,dj,code(i+di,j+dj)),i,j]+=1
            r,x=y,z
        else:raise ArithmeticError('visit failed to terminate')
        assert sum(a*3**k for k,a in enumerate(g))==after//12
    return c

def locations(key):
    if not key:return list(product(range(3),(-1,2)))
    if len(key)==2:return v.sites
    return [(i,j) for i,j in v.sites if 0<=i+key[2]<3 and 0<=j+key[3]<3]
