"""Root LP/MILP relaxation of the flipping-mirror walk (traffic-flow bound).
Variables per cell: 8 mirror transitions + 4 straight transitions (entry side -> exit side).
Sides: 0=N 1=E 2=S 3=W.  Flip constraint: |#'\\' hits - #'/' hits| <= 1 per cell."""
import sys, numpy as np
from scipy.optimize import linprog, milp, LinearConstraint, Bounds
N_,E_,S_,W_=0,1,2,3
BACK=[(N_,E_),(E_,N_),(S_,W_),(W_,S_)]   # '\'
FWD =[(N_,W_),(W_,N_),(S_,E_),(E_,S_)]   # '/'
STR =[(N_,S_),(S_,N_),(E_,W_),(W_,E_)]
def build(n,col,integer=False,typed=False):
    T=BACK+FWD+STR; nt=len(T)
    nv=n*n*nt + (n*n if typed else 0)
    vid=lambda r,c,k:(r*n+c)*nt+k
    rows=[];lo=[];hi=[]
    def add(coef,l,h): rows.append(coef);lo.append(l);hi.append(h)
    def inflow(r,c,s): return {vid(r,c,k):1 for k,(a,b) in enumerate(T) if a==s}
    def outflow(r,c,s): return {vid(r,c,k):1 for k,(a,b) in enumerate(T) if b==s}
    nb={N_:(-1,0),E_:(0,1),S_:(1,0),W_:(0,-1)}
    bout={}
    for r in range(n):
        for c in range(n):
            # flip balance
            d={vid(r,c,k):1 for k in range(4)}
            for k in range(4,8): d[vid(r,c,k)]=-1
            add(d,-1,1)
            for s in range(4):
                dr,dc=nb[s]; r2,c2=r+dr,c+dc
                if 0<=r2<n and 0<=c2<n:
                    # out of (r,c) via s == in of (r2,c2) via opposite
                    d=dict(outflow(r,c,s))
                    for key,v in inflow(r2,c2,(s+2)%4).items(): d[key]=d.get(key,0)-v
                    add(d,0,0)
                else:
                    ent = 1 if (s==N_ and r==0 and c==col) else 0
                    add(inflow(r,c,s),ent,ent)
                    for key,v in outflow(r,c,s).items(): bout[key]=bout.get(key,0)+v
    add(bout,1,1)
    if typed:
        M=10**4
        for r in range(n):
            for c in range(n):
                y=n*n*nt+r*n+c   # y=1 mirror
                d={vid(r,c,k):1 for k in range(8)}; d[y]=-M; add(d,-np.inf,0)
                d={vid(r,c,k):1 for k in range(8,12)}; d[y]=M; add(d,-np.inf,M)
    A=np.zeros((len(rows),nv))
    for i,d in enumerate(rows):
        for k,v in d.items(): A[i,k]=v
    cobj=np.zeros(nv)
    for r in range(n):
        for c in range(n):
            for k in range(8): cobj[vid(r,c,k)]=-1
    return A,np.array(lo,float),np.array(hi,float),cobj,nv
if __name__=="__main__":
 for n in range(2,int(sys.argv[1])+1 if len(sys.argv)>1 else 8):
     out=[]
     for col in range((n+1)//2):
         A,lo,hi,cobj,nv=build(n,col)
         res=milp(cobj,constraints=LinearConstraint(A,lo,hi),bounds=Bounds(0,np.inf))
         lpv = -res.fun if res.status==0 else res.message
         A,lo,hi,cobj,nv=build(n,col)
         ub=np.full(nv,np.inf)
         res2=milp(cobj,constraints=LinearConstraint(A,lo,hi),bounds=Bounds(0,ub),integrality=np.ones(nv),options={"time_limit":60})
         ipv = -res2.fun if res2.status in (0,1) and res2.fun is not None else res2.message
         out.append((col,lpv,ipv))
     print(n,out,flush=True)
