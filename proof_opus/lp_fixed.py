import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from lp_root import BACK,FWD,STR,N_,E_,S_,W_
def lp_board(rows,col,integer=False):
    n=len(rows); T=BACK+FWD+STR; nt=12
    vid=lambda r,c,k:(r*n+c)*nt+k
    nv=n*n*nt; R=[];lo=[];hi=[]
    def add(d,l,h): R.append(d);lo.append(l);hi.append(h)
    inflow=lambda r,c,s:{vid(r,c,k):1 for k,(a,b) in enumerate(T) if a==s}
    outflow=lambda r,c,s:{vid(r,c,k):1 for k,(a,b) in enumerate(T) if b==s}
    nb={0:(-1,0),1:(0,1),2:(1,0),3:(-1+1,-1)}
    nb={N_:(-1,0),E_:(0,1),S_:(1,0),W_:(0,-1)}
    bout={}; ubd=np.full(nv,np.inf)
    for r in range(n):
        for c in range(n):
            ch=rows[r][c]
            if ch=='.':
                for k in range(8): ubd[vid(r,c,k)]=0
            else:
                for k in range(8,12): ubd[vid(r,c,k)]=0
                d={vid(r,c,k):(1 if ch=='\\' else -1) for k in range(4)}
                for k in range(4,8): d[vid(r,c,k)]=(-1 if ch=='\\' else 1)
                add(d,0,1)  # hits in initial state minus hits in other state in {0,1}
            for s in range(4):
                dr,dc=nb[s]; r2,c2=r+dr,c+dc
                if 0<=r2<n and 0<=c2<n:
                    d=dict(outflow(r,c,s))
                    for key,v in inflow(r2,c2,(s+2)%4).items(): d[key]=d.get(key,0)-v
                    add(d,0,0)
                else:
                    ent=1 if (s==N_ and r==0 and c==col) else 0
                    add(inflow(r,c,s),ent,ent)
                    for key,v in outflow(r,c,s).items(): bout[key]=bout.get(key,0)+v
    add(bout,1,1)
    A=np.zeros((len(R),nv))
    for i,d in enumerate(R):
        for k,v in d.items(): A[i,k]=v
    cobj=np.zeros(nv)
    for r in range(n):
        for c in range(n):
            for k in range(8): cobj[vid(r,c,k)]=-1
    res=milp(cobj,constraints=LinearConstraint(A,lo,hi),bounds=Bounds(0,ubd),integrality=np.ones(nv) if integer else None,options={"time_limit":120})
    return -res.fun if res.fun is not None else res.message
if __name__=="__main__":
    b472=open("../records/board_7x7_472_raw.txt").read().split("\n")
    rows=[l for l in b472[1:] if l.strip()][:7]
    print(rows)
    print("LP fixed 472 board:",lp_board(rows,0)," IP:",lp_board(rows,0,True))
    P=["\\\\...\\\\",".\\\\.\\\\.","..\\\\\\..","../.\\..","..\\\\/..",".\\\\.//.","\\\\...//"]
    P=[p.replace("\\\\","\\") for p in P]; print(P)
    print("LP fixed 428 board:",lp_board(P,0)," IP:",lp_board(P,0,True))
