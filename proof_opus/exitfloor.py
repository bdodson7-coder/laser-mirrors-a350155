import time
from window_lp import window_bound
from pinwheel import pinwheel, load
col,cells=load("witnesses/board7.txt"); n=7
exits=[(-1,c,1) for c in range(n)]+[(n,c,0) for c in range(n)]+[(r,-1,3) for r in range(n)]+[(r,n,2) for r in range(n)]
for name,kw in (("1x1",dict(k=1)),("pinwheel",dict(tiles=pinwheel(7)))):
    t=time.time(); vals=[]
    for e in exits:
        v=window_bound(n,cells,(0,col,0),allowed_exit=e,**kw); vals.append((v,e))
    feas=[(round(v,2),e) for v,e in vals if v>=0]
    print(f"fixed 472 board, {name}, exit-conditioned: max over exits={max(feas)[0]}  feasible exits={len(feas)}/{len(exits)}  true exit LP={[v for v,e in feas if e==(-1,0,1) or True][:0]} ({time.time()-t:.0f}s)",flush=True)
    print("   top 5:",sorted(feas,reverse=True)[:5],flush=True)
