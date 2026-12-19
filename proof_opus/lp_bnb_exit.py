"""B&B with the EXIT-CONDITIONED LP + parity rounding (ceiling of the per-cell flow family). usage: python lp_bnb_exit.py n inc [maxsec]"""
import sys,time,numpy as np
from scipy.optimize import linprog
from lp_state import LPB, DR, DC, T, NB
n=int(sys.argv[1]); inc=int(sys.argv[2]); maxsec=float(sys.argv[3]) if len(sys.argv)>3 else 1e9
L=LPB(n)
exits=[]   # (r,c,side) boundary sides; outflow var indices
for r in range(n):
    for c in range(n):
        for sd in range(4):
            dr,dc=NB[sd]
            if not(0<=r+dr<n and 0<=c+dc<n): exits.append(((r,c,sd),[L.vid(r,c,k) for k,(a,b) in enumerate(T) if b==sd]))
allout=[v for _,vs in exits for v in vs]
def lp(cells,pos,d,ex):
    nb=n*n; hi=np.ones(nb); lo=-np.ones(nb); ub=np.full(L.nv,np.inf)
    for r in range(n):
        for c in range(n):
            v=cells[r][c]; i=r*n+c; b=i*12
            if v==0: ub[b:b+8]=0
            elif v==2: ub[b+8:b+12]=0; lo[i]=0
            elif v==3: ub[b+8:b+12]=0; hi[i]=0
    ub[allout]=0; ub[exits[ex][1]]=np.where(ub[exits[ex][1]]==0,0,np.inf)
    for v in exits[ex][1]:
        r=v//12//n; c=(v//12)%n; i=r*n+c; k=v%12
        ub[v]=0 if ((cells[r][c]==0 and k<8) or (cells[r][c] in (2,3) and k>=8)) else np.inf
    beq=np.zeros(L.Aeq.shape[0]); beq[L.inrow[(pos[0],pos[1],{0:0,1:2,2:3,3:1}[d])]]=1; beq[L.exitrow]=1
    res=linprog(L.c,A_ub=L.Aub,b_ub=np.concatenate([hi,-lo]),A_eq=L.Aeq,b_eq=beq,bounds=np.stack([np.zeros(L.nv),ub],1),method="highs")
    if res.status==2: return -1
    val=int(np.floor(-res.fun+1e-6))
    side=exits[ex][0][2]; exitvert = side in (0,2); startvert = d<2
    if (val&1)!=(1 if startvert!=exitvert else 0): val-=1
    return val
cells=[[None]*n for _ in range(n)]; st={"nodes":0,"best":inc}; t0=time.time()
class Stop(Exception): pass
def bound(pos,d,budget):
    mx=-1
    for ex in range(len(exits)):
        mx=max(mx,lp(cells,pos,d,ex))
        if mx>budget: return mx
    return mx
def dfs(r,c,d,h):
    flips=[]
    try:
        while True:
            if not(0<=r<n and 0<=c<n):
                if h>st["best"]: st["best"]=h
                return
            v=cells[r][c]
            if v is None:
                st["nodes"]+=1
                if time.time()-t0>maxsec: raise Stop
                if h+bound((r,c),d,st["best"]-h)<=st["best"]: return
                for ch in (0,2,3):
                    if ch==0: cells[r][c]=0; dfs(r+DR[d],c+DC[d],d,h)
                    else: nd=d^ch; cells[r][c]=ch^1; dfs(r+DR[nd],c+DC[nd],nd,h+1)
                cells[r][c]=None; return
            if v>=2: d^=v; cells[r][c]=v^1; flips.append((r,c)); h+=1
            r+=DR[d]; c+=DC[d]
    finally:
        for (rr,cc) in reversed(flips): cells[rr][cc]^=1
done=True
try:
    for col in range((n+1)//2): dfs(0,col,0,0)
except Stop: done=False
print(f"exitLP n={n} inc={inc} best={st['best']} complete={done} decisionNodes={st['nodes']} sec={time.time()-t0:.1f}",flush=True)
