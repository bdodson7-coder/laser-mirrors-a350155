"""Diagnostic: on the FIXED 472 board, compare IP max switching-flow vs the true run profile. Where is the extra flow?"""
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from lp_state import LPB, T, DR, DC
rows=[l for l in open("../records/board_7x7_472_raw.txt").read().split("\n")[1:] if l.strip()][:7]
n=7; mp={'.':0,'\\':2,'/':3}
cells=[[mp[ch] for ch in r] for r in rows]
L=LPB(n)
# true run profile
SIDE_IN={0:0,1:2,2:3,3:1}  # dir D enters N(0), U enters S(2), R enters W(3), L enters E(1)
SIDE_OUT={0:2,1:0,2:1,3:3}
true=np.zeros(L.nv); g=[r[:] for r in cells]; r,c,d=0,0,0; h=0
while 0<=r<n and 0<=c<n:
    a=SIDE_IN[d]; v=g[r][c]
    if v>=2: nd=d^v; g[r][c]=v^1; h+=1
    else: nd=d
    b=SIDE_OUT[nd]; k=T.index((a,b)); true[L.vid(r,c,k)]+=1
    d=nd; r+=DR[d]; c+=DC[d]
print("true hits",h)
def solve(integer, extra=None):
    nb=n*n; hi=np.ones(nb); lo=-np.ones(nb); ub=np.full(L.nv,np.inf)
    for rr in range(n):
        for cc in range(n):
            v=cells[rr][cc]; i=rr*n+cc; b=i*12
            if v==0: ub[b:b+8]=0
            elif v==2: ub[b+8:b+12]=0; lo[i]=0
            else: ub[b+8:b+12]=0; hi[i]=0
    beq=np.zeros(L.Aeq.shape[0]); beq[L.inrow[(0,0,0)]]=1; beq[L.exitrow]=1
    cons=[LinearConstraint(L.Aub,-np.inf,np.concatenate([hi,-lo])),LinearConstraint(L.Aeq,beq,beq)]
    res=milp(L.c,constraints=cons,bounds=Bounds(0,ub),integrality=np.ones(L.nv) if integer else None,options={"time_limit":60})
    return -res.fun,res.x
v,x=solve(True); print("IP",v)
assert np.all(true<=1e9)
# is true flow feasible for the LP? (it must be)
nb=n*n
diff=np.round(x)-true
print("cells where IP flow != true flow (total visits IP vs true):")
grid=[]
for rr in range(n):
    line=[]
    for cc in range(n):
        s=slice((rr*n+cc)*12,(rr*n+cc)*12+12)
        line.append(f"{int(true[s].sum()):3d}/{int(round(x[s].sum())):3d}")
    print(" ".join(line))
print("any IP component below true?", np.any(diff<-0.5))
