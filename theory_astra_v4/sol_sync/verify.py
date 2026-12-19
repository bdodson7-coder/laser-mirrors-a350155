"""Exact A350155 certificate verifier. Run with Python 3.9+ and assertions enabled.
The default uses only the standard library. --fast compiles the equivalent
exhaustive local loop in four.cpp (a C++17 compiler named g++ is required).
"""
from collections import Counter
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
from pathlib import Path
import ctypes, json, os, subprocess, sys, tempfile

if not __debug__:
    raise RuntimeError('Enable assertions')
if os.name=='nt':
    assert ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),64)
here=Path(__file__).resolve().parent
D=[(-1,0),(0,-1),(1,0),(0,1)]
offsets=[(-1,0),(-1,1),(1,0),(1,1),(0,-1),(0,2)]
flip=(0,2,1)
patterns=[
    ((0,-1),(0,0)), ((0,1),(0,2)), ((0,0),(-1,0)), ((0,1),(-1,1)),
    ((-1,0),(-1,1)), ((1,0),(1,1)), ((0,0),), ((0,1),),
    ((-1,0),), ((-1,1),), ((1,0),), ((1,1),),
    ((0,0),(1,0)), ((0,1),(1,1)),
]
sample_offsets = [(0,0),(0,1)] + offsets

def patterns_floor(tilted):
    return sum(min(tilted[p,q,k,0,-2] for p in range(3)
                   for q in range(3 if len(pat)==2 else 1))
               for k,pat in enumerate(patterns))

small=json.loads('[["B"], ["BB", "BS"], ["BBB", "SBS", "B.S"], ["BBBB", "BBS.", "BSSS", "BBSS"], ["BBB.B", "SBBBB", "S.SBB", "BSBSS", "BBS.S"], ["BBBSBB", "BB..BB", "SBSSBS", ".SSBB.", "BBBBSS", "B.BS.S"], ["B.BSB.B", "SSBBBBB", ".SSBBB.", "SB.S.BS", ".SSBSS.", "BBBSSSS", "B.BSS.S"]]')
hits=[1,6,18,49,120,233,472,810,1768,3302,7140,13282,28640,53214]

def prepare(path,aux=False):
    global cells,ports,shape,sym,charges,edges,idx,b,delta
    bstr,shape,sym,items=json.loads(path.read_text())
    assert type(bstr)==str and type(sym)==bool
    b=Q(bstr)
    assert 1<b<Q('2.3463')
    H,W=len(shape),len(shape[0])
    assert all(len(row)==W and set(row)<=set('01') for row in shape)
    cells=[(r,c) for r in range(H) for c in range(W) if shape[r][c]=='1']
    idx={rc:i for i,rc in enumerate(cells)}
    assert 0<len(cells)<=16 and 1<=H<=16 and 1<=W<=16
    if sym: assert H==W and all((c,r) in idx for r,c in cells)
    ports=[(a,d) for a,(r,c) in enumerate(cells) for d,(u,v) in enumerate(D)
           if (r+u,c+v) not in idx]
    charges={}
    tilted=Counter()
    edges=[]
    for o in range(1 if sym else 2):
        inside=lambda i,j: ((j,i) if o else (i,j)) in idx
        for i in range(W if o else H):
            for j in range(-1,H if o else W):
                if inside(i,j) or inside(i,j+1):
                    edges.append((o,i,j,inside(i,j) and inside(i,j+1)))
    for key,value in items:
        assert all(type(t)==int for t in key+[value]) and tuple(key) not in charges
        o,i,j,p,q,di,dj,z=key
        if z==-2:
            assert any((o,i,j,x) in edges for x in (True,False))
            assert 0<=di<len(patterns) and dj==0 and 0<=p<3
            assert 0<=q<(3 if len(patterns[di])==2 else 1)
            for u,v in patterns[di]:
                assert ((j+v,i+u) if o else (i+u,j+v)) in idx
        elif p==-1:
            assert key[3:]==[-1,-1,0,0,-1] and (o,i,j,False) in edges
        else:
            assert (o,i,j,True) in edges and p in range(3) and q in range(3)
            if z==-1: assert di==dj==0
            else:
                assert (di,dj) in offsets and z in range(3)
                assert ((j+dj,i+di) if o else (i+di,j+dj)) in idx
        charges[tuple(key)]=value
        tilted[tuple(key[3:])]+=b**(i+j)*value
    delta=min(tilted[-1,-1,0,0,-1]+tilted[p,q,0,0,-1]+sum(
        min(tilted[p,q,di,dj,z] for z in range(3)) for di,dj in offsets)
        for p,q in product(range(3),repeat=2))
    delta+=patterns_floor(tilted)
    if not aux: assert delta>0
    global enabled, evaluate_all
    enabled={edge:[] for edge in edges}
    for o,i,j,p,q,k,v,z in charges:
        if z==-2:
            edge=next(edge for edge in edges if edge[:3]==(o,i,j))
            if k not in enabled[edge]:
                enabled[edge].append(k)

    @lru_cache(maxsize=3**len(sample_offsets))
    def evaluate_all(pat):
        code=dict(zip(sample_offsets,pat))
        return tuple(crossing_charge(*edge,code.__getitem__) for edge in edges)

    print('base',b,'shape',shape,'rows',len(items),'delta',delta,flush=True)

def rich_cost(o,i,j,both,code):
    total=0
    for k in enabled[o,i,j,both]:
        pts=patterns[k]
        p=code(*pts[0])
        q=code(*pts[1]) if len(pts)==2 else 0
        total+=charges[o,i,j,p,q,k,0,-2] if (o,i,j,p,q,k,0,-2) in charges else 0
    return total

def crossing_charge(o,i,j,both,code):
    total=rich_cost(o,i,j,both,code)
    if not both:
        return total+charges.get((o,i,j,-1,-1,0,0,-1),0)
    p,q=code(0,0),code(0,1)
    total+=charges.get((o,i,j,p,q,0,0,-1),0)
    return total+sum(charges.get((o,i,j,p,q,u,v,code(u,v)),0) for u,v in offsets)

def step_charge(a,direction,side,grid,both):
    r,c=cells[a]
    dr,dc=D[side]
    i,j=(c,min(r,r+dr)) if dr else (r,min(c,c+dc))
    def code(u,v):
        rc=(j+v,i+u) if dr else (i+u,j+v)
        t=grid[idx[rc]] if rc in idx else 0
        return t if direction>=2 else flip[t]
    return crossing_charge(0,i,j,both,code)

def rectangles():
    h=len(shape)
    for top,left in product(range(h),repeat=2):
        for bottom,right in product(range(top,h),range(left,h)):
            def within(r,c):
                return top<=r<=bottom and left<=c<=right
            active=[a for a,(r,c) in enumerate(cells) if within(r,c)]
            if not active:continue
            boundary=[]
            for a in active:
                r,c=cells[a]
                for d,(u,v) in enumerate(D):
                    y,x=r+u,c+v
                    if idx.get((y,x)) in active:continue
                    ordinary=within(y,x) or not (0<=y<h and 0<=x<h)
                    boundary.append((a,d,ordinary))
            yield top,left,active,boundary

def visits(occupied,active,boundary):
    exits={(a,d):x for a,d,x in boundary}
    for state in range(1<<len(occupied)):
        g=[0]*len(cells)
        for k,a in enumerate(occupied):g[a]=1+(state>>k&1)
        for a,d,ordinary in boundary:
            grid=g[:]
            x=step_charge(a,d^2,d,grid,False) if ordinary else None
            d^=2
            cost=0
            for step in range(4*len(active)*(1<<len(occupied))):
                r,c=cells[a]
                if grid[a]:
                    d^=1 if grid[a]==1 else 3
                    grid[a]=flip[grid[a]]
                if (a,d) in exits:break
                dr,dc=D[d]
                cost+=step_charge(a,d,d,grid,True)
                a=idx[r+dr,c+dc]
            else:raise RuntimeError('visit did not exit')
            t=sum((grid[u]-1)<<k for k,u in enumerate(occupied))
            yield state,t,cost,x,step_charge(a,d,d,grid,False) if exits[a,d] else None

def standard(max_cells=16):
    count=0
    caps=[[0]*(len(shape)**2) for _ in range(4)]
    for i,j,active,boundary in rectangles():
        if len(active)>max_cells:continue
        for mask in range(1<<len(active)):
            occupied=[a for k,a in enumerate(active) if mask>>k&1]
            n=1<<len(occupied)
            graph=list(visits(occupied,active,boundary))
            assert len(graph)==n*len(boundary)
            count+=len(graph)
            f=[0]*n
            for s,t,g,x,y in graph:
                if y is not None:f[t]=max(f[t],g+y)
            bounds=[]
            for potential in ([0]*n,f):
                for it in range(n):
                    changed=False
                    for s,t,g,x,y in graph:
                        if x is not None and y is not None and potential[s]+x+g+y>potential[t]:
                            potential[t]=potential[s]+x+g+y
                            changed=True
                    if not changed:break
                else:raise ArithmeticError(('positive cycle',i,j,mask))
                ordinary=max(potential)
                last=ordinary
                for s,t,g,x,y in graph:
                    if y is not None:
                        if potential is f:assert f[t]>=g+y
                        if x is not None:assert potential[t]>=potential[s]+x+g+y
                    if potential is f:last=max(last,g)
                    if x is not None:last=max(last,potential[s]+x+g)
                bounds.append((ordinary,last))
            for k in range(4):
                pos=i*len(shape)+j
                caps[k][pos]=max(caps[k][pos],bounds[k%2][k//2])
    return [count]+sum(caps,[])

def fast(source='verify_rich.cpp'):
    data=[len(shape),len(shape[0]),int(sym),*shape,len(charges)]
    for key,x in charges.items():data.extend([*key,x])
    with tempfile.TemporaryDirectory(dir=here) as tmp:
        exe=Path(tmp)/'local.exe'
        env=dict(os.environ,TMP=tmp,TEMP=tmp,TMPDIR=tmp)
        subprocess.run(['g++','-O3','-std=c++17','-static',str(here/source),'-o',str(exe)],check=True,env=env)
        result=subprocess.check_output([str(exe)],input=' '.join(map(str,data)),text=True)
    return map(int,result.split())

def witness(n):
    if n<=7:return small[n-1]
    g=['BBB','S.B','BBS'] if n%2 else ['BBBB','S..B','.BB.','BBSS']
    while len(g)<n:
        gap='.'*(len(g)-2)
        g=['BB'+gap+'BB']+['.'+row+'.' for row in g]+['BB'+gap+'SS']
    return g

def replay(n,rot,E):
    grid=[list(row) for row in witness(n)]
    assert len(grid)==n and all(len(row)==n for row in grid)
    r=c=0
    dr,dc=1,0
    for _ in range(rot):
        grid=[['.SB'['.BS'.index(x)] for x in row] for row in zip(*grid[::-1])]
        r,c=c,n-1-r
        dr,dc=dc,-dr
    start=r,c
    v=h=0
    hist=Counter()
    while 0<=r<n and 0<=c<n:
        v+=1
        assert v<=(hits[n-1]+1)*(n+1)
        x=grid[r][c]
        if x!='.':
            assert x in 'BS'
            h+=1
            sign=1 if x=='B' else -1
            dr,dc=dc*sign,dr*sign
            grid[r][c]='S' if x=='B' else 'B'
        finish=r,c
        R,C=r+dr,c+dc
        if 0<=R<n and 0<=C<n:
            y,z=min(r,R),min(c,C)
            pat=[]
            for u,w in sample_offsets:
                Y,Z=(y+w,z+u) if dr else (y+u,z+w)
                a=grid[Y][Z] if 0<=Y<n and 0<=Z<n else '.'
                pat.append(('.BS' if dr+dc>0 else '.SB').index(a))
            hist[y,z,bool(dr),tuple(pat)]+=1
        r,c=R,C
    assert h==hits[n-1] and sum(hist.values())==v-1
    ledger=Counter()
    depths=Counter()
    for (r,c,vert,pat),freq in hist.items():
        depths[r+c]+=freq
        for (o,i,j,both),cost in zip(edges,evaluate_all(pat)):
            anchor=(r-j,c-i) if vert else (r-i,c-j)
            ledger[anchor]+=freq*cost
    total=0
    for (r,c),x in ledger.items():
        assert 1-len(shape)<=r<n and 1-len(shape)<=c<n
        def contains(rc):
            return (rc[0]-r,rc[1]-c) in idx
        category=int(contains(start))+2*int(contains(finish))
        assert x<=E[category][len(shape)*max(0,-r)+max(0,-c)]
        total+=x*b**(-r-c)
    mass=sum(k*b**(-s) for s,k in depths.items())
    assert mass*delta<=total
    return v,mass,ledger



def certify(path,aux=False):
    prepare(path,aux)
    assert sym  # This final proof uses one template invariant under transpose.
    sizes=[3**len(a)*len(p) for _,_,a,p in rectangles()]
    count,*flat=fast() if '--fast' in sys.argv else standard()
    h=len(shape)
    assert count==sum(sizes) and len(flat)==4*h*h
    print('nonempty clips',len(sizes))
    caps=[flat[i:i+h*h] for i in range(0,len(flat),h*h)]
    assert all(x>=0 for x in flat)
    print('transitions',count,'caps',caps,flush=True)
    logs={(n,r):replay(n,r,caps) for n in range(1,15) for r in range(4)}
    return b,delta,shape,Counter(charges),caps,logs

def partial(diff,q,z):
    t=Counter()
    for (o,i,j,*key),x in diff.items():
        if i+j>=z:
            t[tuple(key)]+=x*q**(i+j)
    return t[-1,-1,0,0,-1]+patterns_floor(t)+min(t[p,r,0,0,-1]+sum(
        min(t[p,r,u,w,k] for k in range(3)) for u,w in offsets)
        for p,r in product(range(3),repeat=2))

def four_bound(B,q,J,A,F,n,tail):
    """Bound all four weighted histories. Tail mode covers every size >= n."""
    h=len(shape)
    T=n-2
    def matrix(pos):
        return [max(x[pos],y[pos]) for x,y in zip(A,F)]
    def cap(r,c):
        pos=h*max(0,-r)+max(0,-c)
        t=r+c
        if tail:
            a=matrix(pos)
        else:
            lam=(q/B)**(T-t) if t<=T else 0
            a=[(1-lam)*x[pos]+lam*y[pos] for x,y in zip(A,F)]
        return [B**(-t)*x for x in a]
    if tail:
        assert n>=2*h-1
        w=[B/(B-1)]+[B**i for i in range(1,h)]
        M=sum(w[i]*w[j]*matrix(h*i+j)[0] for i,j in product(range(h),repeat=2))
    else:
        M=sum(cap(r,c)[0] for r,c in product(range(1-h,n),repeat=2))
    def penalty(r,c,first):
        result=0
        for i,j in cells:
            o,s,f,a=cap(r-i,c-j)
            result+=max(0,s-o,a-f) if first else max(0,f-o)
        return result
    def orbit(first):
        return max(sum(penalty(r,c,first) for r,c in
                      [(0,j),(j,n-1),(n-1,n-1-j),(n-1-j,0)]) for j in range(n))
    X,Y=orbit(True),orbit(False)
    upper=4*M+X+Y
    coefficient=upper/(2*J*B)+B**(-n)
    print('n>= ' if tail else 'n = ',n,'ceil(M,X,Y)',
          [-(-x//1) for x in (M,X,Y)],'factor rounded up in thousandths',-(-1000*coefficient//1))
    return upper,coefficient

def verify(main,aux):
    B,d,S,W,A,L=certify(main)
    q,_,shape2,U,F,R=certify(aux,True)
    assert shape2==S and 1<q<B
    h=len(S)
    diff=U.copy()
    diff.subtract(W)
    # T=n-2. With z=s-T the opposite depth becomes 1-z.
    last=2*h-1
    D={z:partial(diff,q,z) for z in range(-1,last+1)}
    assert D[-1]>0 and D[last]==0
    print('D floors',[x//1 for x in D.values()])
    def term(z):
        return q**(-z)*D[max(-1,z)]
    pairs=[term(z)+term(1-z) for z in range(1,last+1)]
    assert min(pairs)>0
    print('pair floors',[x//1 for x in pairs])
    J=d*(1+B)+B*min(pairs)
    print('J',J,'floor',J//1)
    tail=2*h-1
    estimates=[four_bound(B,q,J,A,F,n,n==tail) for n in range(1,tail+1)]
    worst=max(x[1] for x in estimates)
    factor=Q(-(-1000*worst//1),1000)
    print('uniform factor',factor)
    print('n hits visits floor(factor*B^n)')
    for n,hit in enumerate(hits,1):
        total=0
        T=n-2
        for rot in range(4):
            v,_,ledger=L[n,rot]
            u,_,second=R[n,rot]
            assert v==u==L[n,0][0] and ledger.keys()==second.keys()
            for key,x in ledger.items():
                t=sum(key)
                total+=x*B**(-t)
                if t<=T:
                    total+=(second[key]-x)*q**(T-t)*B**(-T)
        upper=estimates[min(n,tail)-1][0]
        assert 2*(v-1)*J*B**(1-n)<=total<=upper
        assert hit<=v<=1+upper*B**(n-1)/(2*J)<=factor*B**n
        print(n,hit,v,(factor*B**n)//1)
    return B,q,factor


def single(main):
    B,d,S,W,A,L=certify(main)
    h=len(S)
    J=d*(1+B)
    tail=2*h-1
    estimates=[four_bound(B,Q(2),J,A,A,n,n==tail) for n in range(1,tail+1)]
    factor=max(-(-x[1]//1) for x in estimates)
    print('uniform integer factor',factor)
    print('n hits visits floor(factor*B^n)')
    for n,hit in enumerate(hits,1):
        v=L[n,0][0]
        upper=estimates[min(n,tail)-1][0]
        total=sum(x*B**(-sum(rc)) for rot in range(4) for rc,x in L[n,rot][2].items())
        assert all(L[n,rot][0]==v for rot in range(4))
        assert 2*(v-1)*J*B**(1-n)<=total<=upper
        assert hit<=v<=1+upper*B**(n-1)/(2*J)<=factor*B**n
        print(n,hit,v,(factor*B**n)//1)
    return B,factor

if __name__=='__main__':
    args=[here / x for x in sys.argv[1:] if x!='--fast']
    if len(args)==1:
        single(*args)
    else:
        verify(*args)
    print('PASS',flush=True)
