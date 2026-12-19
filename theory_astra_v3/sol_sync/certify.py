"""Exact check of a synchronized table using only standard Python."""
from collections import defaultdict
from fractions import Fraction
from itertools import product
from decimal import Decimal
from math import floor, prod
from pathlib import Path
from time import monotonic
import ctypes
import json
import os
import sys

if os.name == 'nt':
    assert ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 64)
assert __debug__

D = [(-1,0),(0,-1),(1,0),(0,1)]
EXTRA = [(-1,0),(-1,1),(1,0),(1,1),(0,-1),(0,2)]
PATTERNS = [
    ((0,-1),(0,0)), ((0,1),(0,2)), ((0,0),(-1,0)), ((0,1),(-1,1)),
    ((-1,0),(-1,1)), ((1,0),(1,1)),
    ((0,0),), ((0,1),), ((-1,0),), ((-1,1),), ((1,0),), ((1,1),),
    ((0,0),(1,0)), ((0,1),(1,1)),
]

def certify(b, shape, sym, rows):
    cells = [(r,c) for r,line in enumerate(shape) for c,x in enumerate(line) if x=='1']
    cell_indices = {c:i for i,c in enumerate(cells)}
    assert sym and set(cells) == {(c,r) for r,c in cells}
    assert len(cells) <= 16
    assert all(len(line)==len(shape[0]) and set(line)<=set('01') for line in shape)
    caps = [[0]*len(shape[0]) for _ in shape]
    moves = []
    ports = []
    active = set()
    for a,(r,c) in enumerate(cells):
        row=[]
        for d,(dr,dc) in enumerate(D):
            nxt = cell_indices.get((r+dr,c+dc),-1)
            i,j = (c,r-(d<2)) if dr else (r,c-(d<2))
            def at(u,v):
                return cell_indices.get((j+v,i+u) if dr else (i+u,j+v),-1)
            samples=[]
            if nxt<0:
                ports.append((a,d))
                active.add((0,i,j,-1,-1,0,0,-1))
            else:
                for p,q in product(range(3),repeat=2):
                    active.add((0,i,j,p,q,0,0,-1))
                    for u,v in EXTRA:
                        if at(u,v)>=0:
                            active.update((0,i,j,p,q,u,v,t) for t in range(3))
            for k,pat in enumerate(PATTERNS):
                locations=tuple(at(*pt) for pt in pat)
                if min(locations)<0:
                    continue
                ps=product(range(3),repeat=len(pat))
                for p,*q in ps:
                    active.add((0,i,j,p,q[0] if q else 0,k,0,-2))
                samples.append((k,locations))
            row.append((nxt,i,j,tuple(at(*uv) for uv in EXTRA),samples))
        moves.append(row)
    assert rows.keys() <= active
    tilted=defaultdict(Fraction)
    for (_,i,j,*suffix),value in rows.items():
        tilted[tuple(suffix)]+=value*b**(i+j)
    delta = tilted[-1,-1,0,0,-1]
    for k,pat in enumerate(PATTERNS):
        delta+=min(tilted[p,q,k,0,-2] for p in range(3) for q in range(3 if len(pat)==2 else 1))
    delta+=min(tilted[p,q,0,0,-1]+sum(min(tilted[p,q,u,v,z] for z in range(3)) for u,v in EXTRA)
               for p,q in product(range(3),repeat=2))
    assert delta>0, delta
    print('Positive tilted aggregate',float(delta),flush=True)

    rules={}
    for (o,i,j,p,q,u,v,z),w in rows.items():
        if w:
            rules.setdefault((i,j),{})[p,q,u,v,z]=w
    transitions=0
    start=monotonic()
    for mask in range(1<<len(cells)):
        occupied=[a for a in range(len(cells)) if mask>>a&1]
        bits=[0]*len(cells)
        for k,a in enumerate(occupied):
            bits[a]=1<<k
        n=1<<len(occupied)
        f=[0]*n
        graph=[]
        def charge(a, edge, direction, state):
            nxt,i,j,sites,samples=moves[a][edge]
            term=rules.get((i,j))
            if term is None:
                return 0
            u=state if direction>=2 else ~state
            def code(l):
                return 1+bool(u&bits[l]) if l>=0 and bits[l] else 0
            get=term.get
            if nxt<0:
                total=get((-1,-1,0,0,-1),0)
            else:
                p,q=(code(a),code(nxt)) if direction>=2 else (code(nxt),code(a))
                total=get((p,q,0,0,-1),0)
                total+=sum(get((p,q,di,dj,code(k)),0) for (di,dj),k in zip(EXTRA,sites) if k>=0)
            for k,loc in samples:
                total+=get((code(loc[0]),code(loc[1]) if len(loc)==2 else 0,k,0,-2),0)
            return total
        for s in range(n):
            for a,e in ports:
                d=e^2
                t=s
                y=charge(a,e,d,t)
                low,high=min(0,y),max(0,y)
                sub=high
                for _ in range(4*len(cells)*n):
                    if bits[a]:
                        d^=3 if bits[a]&t else 1
                        t^=bits[a]
                    y+=charge(a,d,d,t)
                    high=max(high,y)
                    low=min(low,y)
                    sub=max(sub,y-low)
                    a=moves[a][d][0]
                    if a<0:
                        break
                else:
                    raise AssertionError('Local visit failed to exit')
                graph.append((s,t,y,high,sub))
                f[t]=max(f[t],y-low)
        for _ in range(n):
            changed=False
            for s,t,y,_,_ in graph:
                if f[s]+y>f[t]:
                    f[t]=f[s]+y
                    changed=True
            if not changed:
                break
        else:
            raise AssertionError(('Positive cycle',mask))
        E=max(max(f[s]+high,sub) for s,_,_,high,sub in graph)
        top=min([len(shape)-1]+[cells[a][0] for a in occupied])
        left=min([len(shape[0])-1]+[cells[a][1] for a in occupied])
        for r in range(top+1):
            for c in range(left+1):
                caps[r][c]=max(caps[r][c],E)
        transitions+=len(graph)
    assert transitions == len(ports)*3**len(cells)
    weights=lambda n:[b/(b-1)]+[b**i for i in range(1,n)]
    M=sum(x*y*E for x,line in zip(weights(len(caps)),caps)
          for y,E in zip(weights(len(caps[0])),line))
    C=2*M/(delta*b*(1+b))+1/b
    print('base',b,'transitions',transitions,'caps',caps,'ceiling',-(-C//1),'seconds',round(monotonic()-start,2),flush=True)

if __name__=='__main__':
    source=Path(sys.argv[1])
    b,shape,sym,items=json.loads(source.read_text(),parse_float=Decimal)
    if not isinstance(b,str):
        scale=10**10
        rows={tuple(k):floor(scale*v) for k,v in items}
        cells={(r,c) for r,line in enumerate(shape) for c,x in enumerate(line) if x=='1'}
        for i,j in {(r,min(c,c+d)) for r,c in cells for d in [-1,1] if (r,c+d) not in cells}:
            key=(0,i,j,-1,-1,0,0,-1)
            rows[key]=rows.get(key,0)-32_000
        b=str(b)
        source.with_name('integer_'+source.name).write_text(json.dumps([b,shape,sym,list(rows.items())]))
    else:
        rows={tuple(k):v for k,v in items}
        assert len(rows)==len(items) and all(type(v)==int for v in rows.values())
    assert Fraction(b)>1
    certify(Fraction(b),shape,sym,rows)

