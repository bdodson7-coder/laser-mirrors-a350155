"""Real B&B with LP-from-state bound. usage: python lp_bnb.py n incumbent [maxsec]"""
import sys,time,numpy as np
from lp_state import LPB, DR, DC
n=int(sys.argv[1]); inc=int(sys.argv[2]); maxsec=float(sys.argv[3]) if len(sys.argv)>3 else 1e9
L=LPB(n); cells=[[None]*n for _ in range(n)]; st={"nodes":0,"pruned":0,"lp":0,"best":inc,"leaves":0}
t0=time.time()
class Stop(Exception): pass
def dfs(r,c,d,h,depth):
    flips=[]
    try:
        while True:
            if not(0<=r<n and 0<=c<n):
                st["leaves"]+=1
                if h>st["best"]: st["best"]=h; print("  found",h,flush=True)
                return
            v=cells[r][c]
            if v is None:
                st["nodes"]+=1
                if time.time()-t0>maxsec: raise Stop
                U=L.bound(cells,(r,c),d); st["lp"]+=1
                if h+np.floor(U+1e-6)<=st["best"]: st["pruned"]+=1; return
                for ch in (0,2,3):
                    if ch==0: cells[r][c]=0; dfs(r+DR[d],c+DC[d],d,h,depth+1)
                    else: nd=d^ch; cells[r][c]=ch^1; dfs(r+DR[nd],c+DC[nd],nd,h+1,depth+1)
                cells[r][c]=None
                return
            if v>=2: d^=v; cells[r][c]=v^1; flips.append((r,c)); h+=1
            r+=DR[d]; c+=DC[d]
    finally:
        for (rr,cc) in reversed(flips): cells[rr][cc]^=1
done=True
try:
    for col in range((n+1)//2): dfs(0,col,0,0,0)
except Stop: done=False
print(f"n={n} start_inc={inc} best={st['best']} complete={done} nodes={st['nodes']} pruned={st['pruned']} leaves={st['leaves']} sec={time.time()-t0:.1f}")
