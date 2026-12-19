"""Optional numerical discovery for the certificates. See THEOREM_ASTRA.md.
Mode 1 uses endpoint pairs. Mode 7 adds third sites for nonempty endpoints.
Only verify.py establishes the inequalities, including after rounding.
"""
import ctypes, os
if os.name=='nt':
    k=ctypes.windll.kernel32
    assert k.SetPriorityClass(ctypes.c_void_p(-1),64)
    m=ctypes.c_size_t()
    assert k.GetProcessAffinityMask(ctypes.c_void_p(-1),ctypes.byref(m),ctypes.byref(ctypes.c_size_t()))
    assert k.SetProcessAffinityMask(ctypes.c_void_p(-1),ctypes.c_size_t(m.value & -m.value))
for var in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):
    os.environ[var]='1'
import numpy as np
from scipy.sparse import coo_matrix
from scipy.optimize import linprog
import time,sys

T=time.time()
D=[(-1,0),(0,-1),(1,0),(0,1)]
flip=[0,2,1]
def build(k,mode):
    # Each row of C counts the charge features of one complete window visit.
    # Interior edge gains for each signature sum to 0 after exponential tilting.
    P=4*k; N=3**(k*k)
    nxt=np.zeros(N*P,np.int32)
    costs=[]; rows=[]; cols=[]
    idx={}
    def add(name, pos, weight=1):
        if name not in idx: idx[name]={}
        if pos not in idx[name]:idx[name][pos]=sum(map(len,idx.values()))
        costs.append(weight);rows.append(e);cols.append(idx[name][pos])
    for s in range(N):
        g0=[s//3**i%3 for i in range(k*k)]
        for p in range(P):
            e=s*P+p
            side,j=divmod(p,k)
            add(('ext',j),int(side>=2))
            r,c=[(0,j),(j,0),(k-1,j),(j,k-1)][side]
            g=g0[:]; d=side^2; t=s
            while True:
                a=r*k+c; x=g[a]
                if x:
                    d^=1 if x==1 else 3
                    t+=(3-2*x)*3**a
                    g[a]=3-x
                u,v=r+D[d][0],c+D[d][1]
                if not(0<=u<k and 0<=v<k):
                    add(('ext',r if d&1 else c),int(d>=2))
                    nxt[e]=t;break
                i,j=(r,min(c,v)) if d&1 else (c,min(r,u))
                l,h=(g[a],g[u*k+v]) if d>=2 else (flip[g[u*k+v]],flip[g[a]])
                if mode>=1: add(('pair',l,h),(i,j))
                if mode>=2:
                    for di,dj in [(-1,0),(-1,1),(1,0),(1,1),(0,-1),(0,2)]:
                        I,J=i+di,j+dj
                        if 0<=I<k and 0<=J<k:
                            b=g[I*k+J if d&1 else J*k+I]
                            b=b if d>=2 else flip[b]
                            if mode==7 and (l==0 or h==0):continue
                            add(('triple',di,dj,l,h,b),(i,j))
                r,c=u,v
    print('built',len(costs),len(idx),time.time()-T,flush=True)
    return coo_matrix((costs,(rows,cols)),shape=(N*P,sum(map(len,idx.values()))),dtype=float).tocsr(),nxt.reshape(N,P),idx

def project(idx,alpha):
    # The affine space b + V*x fixes a positive aggregate boundary charge.
    # Each pair and triple has zero weighted sum over its possible positions.
    vectors=[]
    m=sum(map(len,idx.values()))
    b=np.zeros(m)
    for name,ps in idx.items():
        if name[0]=='ext':
            b[ps[1]]=1
            b[ps[0]]=-alpha**k+1
            v=np.zeros(m);v[ps[1]]=1;v[ps[0]]=-alpha**k
            vectors.append(v)
        else:
            z=max(ps,key=sum)
            for p in ps:
                if p!=z:
                    v=np.zeros(m);v[ps[p]]=1;v[ps[z]]=-alpha**(sum(p)-sum(z))
                    vectors.append(v)
    for j in range(2 if mode==7 else 0):
        v=np.zeros(m);v[idx[('ext',j)][0]]=1;v[idx[('ext',2)][0]]=-alpha**(j-2)
        vectors.append(v)
    return np.array(vectors).T,b
def cycles(cost,nxt):
    # Longest-walk relaxations. Extract positive cycles from the current policy.
    # This is a heuristic separator. A failed solve gives no lower bound.
    n,p=nxt.shape
    a=np.zeros(n)
    ids=np.arange(n)
    pred=ids.copy()
    out=np.zeros(n,int)
    for it in range(1,600):
        z=cost+a[nxt]
        j=z.argmax(1)
        z=z[ids,j]
        ok=z>a+1e-8
        if not ok.any():return []
        a[ok]=z[ok];out[ok]=j[ok];pred[ok]=nxt[ids[ok],j[ok]]
        if it in (6,12,24,48,96,192,384,599):
            u=pred
            for _ in range(10):u=u[u]
            todo=set(u[ok].tolist())
            cs=[]
            while todo:
                i=todo.pop();e=[];seen={}
                while i not in seen:
                    todo.discard(i);seen[i]=len(e);e.append(i*p+out[i]);i=pred[i]
                e=e[seen[i]:]
                if cost.ravel()[e].sum()>1e-7:cs.append(e)
            if cs and (it>=24 or len(cs)>100):return cs
    raise ValueError(it)
def solve(C,nxt,idx,al,init):
    # Add nonpositive-cycle constraints as needed, minimizing the L1 norm.
    V,b=project(idx,al)
    cons=init[:]
    M=len(V.T)
    for it in range(500):
        if cons:
            A=np.array(cons)
            lp=linprog(np.ones(2*M),A_ub=A@np.hstack([V,-V]),b_ub=-A@b,bounds=(0,5000 if mode==7 else None),method='highs',options={'threads':1})
            if not lp.success: print(lp.message);return cons,False
            x=lp.x[:M]-lp.x[M:]
        else:x=np.zeros(M)
        w=V@x+b
        c=(C@w).reshape(nxt.shape)
        cy=cycles(c,nxt)
        if it%2==0 or not cy: print(al,it,len(cons),len(cy),np.abs(x).sum(),time.time()-T,flush=True)
        if not cy:
            print('FEASIBLE',al,flush=True)
            import json
            with open('opt%s_%s_%s.json'%(k,mode,al),'w') as f:json.dump([[name,[[p,w[z]] for p,z in ps.items()]] for name,ps in idx.items()],f)
            return cons,True
        ii=np.repeat(np.arange(len(cy)),[len(e) for e in cy])
        es=np.concatenate(cy)
        cs=coo_matrix((np.ones(len(ii)),(ii,es)),shape=(len(cy),c.size)).tocsr()@C
        cons.extend(np.unique(cs.toarray(),axis=0))
if __name__=='__main__':
    k,mode=map(int,sys.argv[1:3])
    assert k==3 and mode in (1,7)
    C,nxt,idx=build(k,mode)
    cons=[]
    for a in sys.argv[3:]:
        cons,ok=solve(C,nxt,idx,float(a),cons)

