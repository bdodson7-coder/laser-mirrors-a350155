"""LP-from-state upper bound on FUTURE hits for a lazy beam-order node + exhaustive soundness check (small n).
usage: python lp_state.py n"""
import sys, time, numpy as np
from scipy.optimize import linprog
from scipy.sparse import lil_matrix, vstack, csr_matrix
N_,E_,S_,W_=0,1,2,3
BACK=[(N_,E_),(E_,N_),(S_,W_),(W_,S_)]; FWD=[(N_,W_),(W_,N_),(S_,E_),(E_,S_)]; STR=[(N_,S_),(S_,N_),(E_,W_),(W_,E_)]
T=BACK+FWD+STR
ENTER_SIDE={0:N_,1:S_,2:W_,3:E_}     # beam dir 0=D 1=U 2=R 3=L
NB={N_:(-1,0),E_:(0,1),S_:(1,0),W_:(0,-1)}
class LPB:
    def __init__(s,n):
        s.n=n; nv=n*n*12; s.nv=nv; vid=lambda r,c,k:(r*n+c)*12+k; s.vid=vid
        inflow=lambda r,c,sd:[(vid(r,c,k),1) for k,(a,b) in enumerate(T) if a==sd]
        outflow=lambda r,c,sd:[(vid(r,c,k),1) for k,(a,b) in enumerate(T) if b==sd]
        bal=[];eq=[];s.inrow={}
        for r in range(n):
            for c in range(n):
                bal.append([(vid(r,c,k),1) for k in range(4)]+[(vid(r,c,k),-1) for k in range(4,8)])
        for r in range(n):
            for c in range(n):
                for sd in range(4):
                    dr,dc=NB[sd]; r2,c2=r+dr,c+dc
                    s.inrow[(r,c,sd)]=len(eq); l=inflow(r,c,sd)
                    if 0<=r2<n and 0<=c2<n: l=l+[(v,-1) for v,_ in outflow(r2,c2,(sd+2)%4)]
                    eq.append(l)
        l=[]
        for r in range(n):
            for c in range(n):
                for sd in range(4):
                    dr,dc=NB[sd]
                    if not(0<=r+dr<n and 0<=c+dc<n): l+=outflow(r,c,sd)
        s.exitrow=len(eq); eq.append(l)
        def mat(rows):
            A=lil_matrix((len(rows),nv))
            for i,ll in enumerate(rows):
                for v,w in ll: A[i,v]+=w
            return A.tocsr()
        B=mat(bal); s.Aub=vstack([B,-B]).tocsr(); s.Aeq=mat(eq)
        s.c=np.zeros(nv)
        for r in range(n):
            for cc in range(n):
                for k in range(8): s.c[vid(r,cc,k)]=-1
    def bound(s,cells,pos,d):
        """cells[r][c]: None free, 0 empty, 2 '\\', 3 '/' (CURRENT state). Beam about to enter pos moving d. Returns LP max future hits."""
        n=s.n; nb=n*n; hi=np.ones(nb); lo=-np.ones(nb); ub=np.full(s.nv,np.inf)
        for r in range(n):
            for c in range(n):
                v=cells[r][c]; i=r*n+c; b=i*12
                if v==0: ub[b:b+8]=0
                elif v==2: ub[b+8:b+12]=0; lo[i]=0
                elif v==3: ub[b+8:b+12]=0; hi[i]=0
        beq=np.zeros(s.Aeq.shape[0]); beq[s.inrow[(pos[0],pos[1],ENTER_SIDE[d])]]=1; beq[s.exitrow]=1
        res=linprog(s.c,A_ub=s.Aub,b_ub=np.concatenate([hi,-lo]),A_eq=s.Aeq,b_eq=beq,bounds=np.stack([np.zeros(s.nv),ub],1),method="highs")
        if res.status==2: return -1     # infeasible => no completion (cannot happen for real states)
        return -res.fun
DR=[1,-1,0,0]; DC=[0,0,1,-1]
def run(n):
    L=LPB(n); stats=[]; viol=[0]
    cells=[[None]*n for _ in range(n)]
    def dfs(r,c,d,h,depth):
        """returns exact max total hits in subtree; records (depth,h,U,exact)"""
        flips=[]
        while True:
            if not(0<=r<n and 0<=c<n):
                for (rr,cc) in reversed(flips): cells[rr][cc]^=1
                return h
            v=cells[r][c]
            if v is None:
                U=L.bound(cells,(r,c),d)
                best=-1
                for choice in (0,2,3):
                    if choice==0:
                        cells[r][c]=0; val=dfs(r+DR[d],c+DC[d],d,h,depth+1)
                    else:
                        nd=d^choice; cells[r][c]=choice^1; val=dfs(r+DR[nd],c+DC[nd],nd,h+1,depth+1)
                    best=max(best,val)
                cells[r][c]=None
                stats.append((depth,h,U,best))
                if h+U+1e-6<best: viol[0]+=1
                for (rr,cc) in reversed(flips): cells[rr][cc]^=1
                return best
            if v>=2:
                d^=v; cells[r][c]=v^1; flips.append((r,c)); h+=1
            r+=DR[d]; c+=DC[d]
    t=time.time(); tot=0
    for col in range((n+1)//2): tot=max(tot,dfs(0,col,0,0,0))
    return tot,stats,viol[0],time.time()-t
if __name__=="__main__":
    n=int(sys.argv[1]); opt,stats,viol,el=run(n)
    print(f"n={n} opt={opt} internal_nodes={len(stats)} soundness_violations={viol} lp_time={el:.1f}s")
    # simulate pruning: node visited iff no ancestor pruned. Approx: count nodes with h+floor(U)>inc as 'surviving tests'
    import pickle; pickle.dump(stats,open(f"lpstats_n{n}.pkl","wb"))
    for inc in (opt-1,opt):
        ok=sum(1 for (dp,h,U,b) in stats if h+np.floor(U+1e-6)>inc)
        print(f"  incumbent={inc}: nodes with h+U>inc (not prunable): {ok}/{len(stats)}")
    rootU=[s for s in stats if s[0]==0]; print("  root bounds:",[(s[2],s[3]) for s in rootU])
