"""Exact A350155 proof checker. Python 3.9+, standard library. Run without -O."""
import sys, os, ctypes
if os.name == 'nt':
    kernel = ctypes.windll.kernel32
    handle = ctypes.c_void_p(-1)
    if not kernel.SetPriorityClass(handle, 64):
        raise OSError("cannot set idle priority")
if not __debug__:
    raise RuntimeError("assertions must be enabled")
from fractions import Fraction as Q
from itertools import product
from collections import Counter
from pathlib import Path
import json
HERE = Path(__file__).resolve().parent
flip = (0, 2, 1)
sites = list(product(range(3), range(2)))
offsets = [(-1,0), (-1,1), (1,0), (1,1), (0,-1), (0,2)]

def read(path):
    data = json.loads(path.read_text())
    alpha = Q(data['base'])
    assert alpha > 1
    left, right = data['low'], data['high']
    assert len(left) == len(right) == 3
    assert all(type(x) is int for x in left + right)
    charges = {}
    for key, values in data['internal']:
        assert len(key) in (2,5) and len(values)==6
        assert all(type(x) is int for x in key+values)
        assert all(x in range(3) for x in key[:2])
        if len(key)==5:
            di,dj,v = key[2:]
            assert (di,dj) in offsets and v in range(3)
            for (i,j),w in zip(sites,values):
                if i+di not in range(3) or j+dj not in range(3):
                    assert w==0
        assert tuple(key) not in charges
        charges[tuple(key)] = values
    return alpha,left,right,charges

def aggregate(a, low, high, charges):
    # Factor out a^(-s), s = sum of coordinates of the NW endpoint.
    ext = sum(a**(i-1)*low[i]+a**(i+2)*high[i] for i in range(3))
    def tilted(row):
        return sum(a**(i+j)*x for (i,j),x in zip(sites,row))
    table = {key:tilted(row) for key,row in charges.items()}
    # Minimize separately over each possible value of each other site.
    ds = []
    for pair in product(range(3),repeat=2):
        d = ext + table.get(pair,0)
        for ij in offsets:
            d += min(table.get(pair+ij+(v,),0) for v in range(3))
        ds.append(d)
    assert min(ds)>0
    return min(ds)

def transitions(low,high,charges,rect):
    # The active part of the nominal 3x3 window is its intersection with the board.
    top,left,bottom,right = rect
    active = [3*r+c for r in range(top,bottom+1) for c in range(left,right+1)]
    ports = []
    for i in range(left,right+1):
        ports.extend([(top,i,1,0,low[i] if top==0 else None),
                      (bottom,i,-1,0,high[i] if bottom==2 else None)])
    for i in range(top,bottom+1):
        ports.extend([(i,left,0,1,low[i] if left==0 else None),
                      (i,right,0,-1,high[i] if right==2 else None)])
    graphs = []
    for state in product(range(3),repeat=len(active)):
        edges = []
        start = [0]*9
        for pos,value in zip(active,state):
            start[pos]=value
        for r,c,dr,dc,entry in ports:
            grid=start[:]
            gain=0
            for step in range(4*9*512+1):
                p=3*r+c
                m=grid[p]
                if m==1: dr,dc = dc,dr
                if m==2: dr,dc = -dc,-dr
                grid[p]=flip[m]
                y,x=r+dr,c+dc
                if not (top<=y<=bottom and left<=x<=right):
                    if min(y,x)<0:
                        leave=low[c if dr else r]
                    elif max(y,x)>2:
                        leave=high[c if dr else r]
                    else:
                        leave=None
                    break
                # At the crossing, sample the updated source and untouched destination.
                i,j = (c,min(y,r)) if dr else (r,min(x,c))
                t = 2*i+j
                z = 3*y+x
                forward = dr+dc==1
                pair = (grid[p],grid[z]) if forward else (flip[grid[z]],flip[grid[p]])
                if pair in charges:
                    gain += charges[pair][t]
                for di,dj in offsets:
                    ii,jj=i+di,j+dj
                    if 0<=ii<3 and 0<=jj<3:
                        b=grid[3*jj+ii if dr else 3*ii+jj]
                        key = pair+(di,dj,b if forward else flip[b])
                        if key in charges:
                            gain+=charges[key][t]
                r,c=y,x
            else:
                raise ArithmeticError("nonterminating visit")
            dest=0
            for pos in active:
                dest=3*dest+grid[pos]
            edges.append((dest,gain,entry,leave))
        graphs.append(edges)
    return graphs

def potential(graph):
    # f bounds the gain up through any visit that ends inside the board.
    f=[0]*len(graph)
    ordinary=[]
    for s,edges in enumerate(graph):
        for t,g,x,y in edges:
            if y is not None:
                f[t]=max(f[t],g+y)  # board entry, ordinary exit
                if x is not None:
                    ordinary.append((s,t,g+x+y))
    for iteration in range(min(len(graph),500)):
        changed=False
        for s,t,g in ordinary:
            candidate=f[s]+g
            if f[t]<candidate:
                f[t]=candidate
                changed=True
        if not changed: break
    else:
        raise ArithmeticError("potential not found")
    E=max(f)
    for s,edges in enumerate(graph):
        for t,g,x,y in edges:
            E=max(E,g)  # both endpoints on board boundary
            if x is not None:
                E=max(E,f[s]+x+g)  # board exit
            if y is not None:
                assert g+y<=f[t]
                if x is not None:
                    assert f[s]+x+g+y<=f[t]
    return E

def local_bounds(a,low,high,charges):
    table=[[0]*3 for _ in range(3)]
    count=0
    for top,left in product(range(3),repeat=2):
        for bottom,right in product(range(top,3),range(left,3)):
            rect=(top,left,bottom,right)
            graph=transitions(low,high,charges,rect)
            h,w=bottom-top+1,right-left+1
            assert len(graph)==3**(h*w) and all(len(e)==2*(h+w) for e in graph)
            count+=len(graph)*2*(h+w)
            table[top][left]=max(table[top][left],potential(graph))
    # For a row anchor r, top=max(0,-r). Sum a^(-r) separately for each top.
    weights=[a/(a-1),a,a*a]
    M=sum(weights[i]*weights[j]*table[i][j] for i,j in product(range(3),repeat=2))
    print('transitions',count,'bounds',table)
    assert count==270000
    return M,table

def board(n):
    # B = backslash, S = slash. Top entry at column zero in all cases.
    if n<=7:
        return small[n-1]
    g = ['BBB','S.B','BBS'] if n%2 else ['BBBB','S..B','.BB.','BBSS']
    while len(g)<n:
        gap='.'*(len(g)-2)
        g=['BB'+gap+'BB']+['.'+row+'.' for row in g]+['BB'+gap+'SS']
    return g

def replay(n,expected,rotated):
    # Independent replay with a histogram of the eight-cell environments at crossings.
    g = [list(s) for s in board(n)]
    assert len(g)==n and all(len(s)==n for s in g)
    r,c,dr,dc,h,v=0,0,1,0,0,0
    hist=Counter()
    if rotated:
        g=[row[::-1] for row in g[::-1]]
        r=c=n-1
        dr=-1
    while 0<=r<n and 0<=c<n:
        m=g[r][c]
        assert m in '.BS'
        if m!='.':
            sign=1 if m=='B' else -1
            dr,dc=sign*dc,sign*dr
            g[r][c]='S' if m=='B' else 'B'
            h+=1
        v+=1
        assert h<=expected and v<=(1+expected)*(n+1)
        y,x=r+dr,c+dc
        if 0<=y<n and 0<=x<n:
            R,C=min(r,y),min(c,x)
            pattern=[]
            for di,dj in [(0,0),(0,1)]+offsets:
                u,w=(R+dj,C+di) if dr else (R+di,C+dj)
                symbol=g[u][w] if 0<=u<n and 0<=w<n else '.'
                pattern.append(('.BS' if dr+dc>0 else '.SB').index(symbol))
            hist[R,C,bool(dr),tuple(pattern)]+=1
        r,c=y,x
    assert h==expected,(n,h,expected)
    assert sum(hist.values())==v-1
    return v,hist

def assembly(n,hist,a,low,high,charges,d,M,table):
    # Reassemble the full integer ledger for every nominal window on a real board.
    ledger=Counter()
    depth=Counter()
    for (r,c,vertical,pattern),mult in hist.items():
        depth[r+c]+=mult
        pair=pattern[:2]
        for i in range(3):
            for j in range(-1,3):
                if j==-1:
                    cost=low[i]
                elif j==2:
                    cost=high[i]
                else:
                    cost=charges.get(pair,[0]*6)[2*i+j]
                    for offset,b in zip(offsets,pattern[2:]):
                        key=pair+offset+(b,)
                        if key in charges:
                            cost+=charges[key][2*i+j]
                anchor=(r-j,c-i) if vertical else (r-i,c-j)
                ledger[anchor]+=cost*mult
    total=Q(0)
    for (r,c),value in ledger.items():
        assert -2<=r<n and -2<=c<n
        assert value<=table[max(0,-r)][max(0,-c)]
        total+=value*a**(-r-c)
    tilted=sum(a**(-s)*m for s,m in depth.items())
    assert d*tilted<=total<=M
    return tilted

def verify(path):
    a,low,high,charges=read(path)
    d=aggregate(a,low,high,charges)
    M,table=local_bounds(a,low,high,charges)
    C=2*M/(d*a*(1+a))
    claim={'main.json':(Q(47,20),2180),'compact.json':(Q(12,5),162)}
    if path.name in claim:
        base,constant=claim[path.name]
        assert base==a and C+1/a<=constant
    print(path.name,'base',a,'delta',d,'M',M,'C',C,'ceiling',-(-C//1))
    print('n  witness hits  visits  upper bound')
    for n,h in enumerate([1,6,18,49,120,233,472,810,1768,3302,7140,13282,28640,53214],1):
        tilted=0
        for rotated in (False,True):
            v,hist=replay(n,h,rotated)
            tilted+=assembly(n,hist,a,low,high,charges,d,M,table)
        assert (v-1)*(1+a)*a**(1-n)<=tilted<=2*M/d
        upper=1+(C*a**n)//1
        assert h<=v<=upper
        print(n,h,v,upper)
    return C

if __name__=='__main__':
    small = json.loads((HERE/'small.json').read_text())
    for path in sys.argv[1:] or ['main.json','compact.json']:
        verify(HERE/path)
