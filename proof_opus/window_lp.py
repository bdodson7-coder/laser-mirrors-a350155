"""Window-automaton LP ("tile LP"): exact finite automaton per tile, path-flow relaxation across tiles.
Sound: the real trajectory visits each tile as a sequence of macro-moves = a walk in that tile's automaton.
cells value: -1 unknown, 0 empty, 2 '\\', 3 '/' (CURRENT state). dirs 0=D 1=U 2=R 3=L."""
import numpy as np, itertools
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
DR=[1,-1,0,0]; DC=[0,0,1,-1]
def tiling(n,k):
    T=[]
    for r0 in range(0,n,k):
        for c0 in range(0,n,k):
            T.append([(r,c) for r in range(r0,min(n,r0+k)) for c in range(c0,min(n,c0+k))])
    return T
def macro(state,cells,idx,r,c,d):
    """simulate inside tile from (r,c) moving d (about to enter (r,c)). returns list of (newstate, (r_out,c_out,d_out), hits)"""
    out=[]
    def go(st,r,c,d,h):
        while True:
            if (r,c) not in idx: out.append((st,(r,c,d),h)); return
            i=idx[(r,c)]; v=st[i]
            if v==-1:
                for ch in (0,2,3):
                    s2=list(st); 
                    if ch==0: s2[i]=0; go(tuple(s2),r+DR[d],c+DC[d],d,h)
                    else: nd=d^ch; s2[i]=ch^1; go(tuple(s2),r+DR[nd],c+DC[nd],nd,h+1)
                return
            if v>=2:
                d^=v; st=list(st); st[i]=v^1; st=tuple(st); h+=1
            r+=DR[d]; c+=DC[d]
    go(state,r,c,d,0); return out
def window_bound(n,cells,start,k=2,tiles=None,integer=False,return_x=False,allowed_exit=None):
    """start=(r,c,d): beam about to enter (r,c) moving d. Max future hits over the window-automaton relaxation."""
    tiles=tiles or tiling(n,k)
    tile_of={}
    for t,cl in enumerate(tiles):
        for p in cl: tile_of[p]=t
    var_hits=[]; rows=[]; cols=[]; vals=[]; nrow=[0]; beq=[]
    def newrow(b): beq.append(b); nrow[0]+=1; return nrow[0]-1
    # port rows: key (r,c,d) meaning "beam about to enter (r,c) moving d" crossing a tile boundary (or from outside)
    portrow={}
    def prow(key):
        if key not in portrow: portrow[key]=newrow(0)
        return portrow[key]
    exitrow=newrow(1)
    nv=[0]; integ=[]; zero_vars=[]
    def addvar(h):
        var_hits.append(h); nv[0]+=1; return nv[0]-1
    for t,cl in enumerate(tiles):
        idx={p:i for i,p in enumerate(cl)}; s0=tuple(cells[r][c] for (r,c) in cl)
        # entry ports of this tile: (r,c,d) with (r,c) in tile and previous cell outside tile
        ports=[]
        for (r,c) in cl:
            for d in range(4):
                pr,pc=r-DR[d],c-DC[d]
                if (pr,pc) not in idx: ports.append((r,c,d))
        st_start=[(s0,None)]
        if tile_of.get(start[:2])==t:
            sr,sc,sd=start; pr,pc=sr-DR[sd],sc-DC[sd]
            if (pr,pc) in idx: st_start=[(s0,(sr,sc,sd))]   # internal start
        # BFS over states
        states={s0:0}; queue=[s0]; trans=[]
        special=st_start[0][1]
        while queue:
            s=queue.pop()
            for p in ports+([special] if (special and s==s0) else []):
                for (s2,q,h) in macro(s,cells,idx,*p):
                    if s2 not in states: states[s2]=len(states); queue.append(s2)
                    trans.append((s,p,s2,q,h))
        srow={s:newrow(1 if s==s0 else 0) for s in states}   # out - in + z = [s==s0]
        zs=[]
        for s in states:
            z=addvar(0); rows.append(srow[s]); cols.append(z); vals.append(1); zs.append(z)
        zr=newrow(1)
        for z in zs: rows.append(zr); cols.append(z); vals.append(1)
        for (s,p,s2,q,h) in trans:
            x=addvar(h)
            rows.append(srow[s]); cols.append(x); vals.append(1)
            rows.append(srow[s2]); cols.append(x); vals.append(-1)
            # entry port p (unless internal special start): in-port balance: sum entries(p) - exits_into(p) = source
            if p==special and p is not None and (p[0]-DR[p[2]],p[1]-DC[p[2]]) in idx:
                rs=newrow(1); rows.append(rs); cols.append(x); vals.append(1)   # exactly one internal start move... see below
            else:
                rows.append(prow(p)); cols.append(x); vals.append(1)
            # exit q=(r,c,d) about to enter cell outside tile
            if 0<=q[0]<n and 0<=q[1]<n: rows.append(prow(q)); cols.append(x); vals.append(-1)
            else:
                rows.append(exitrow); cols.append(x); vals.append(1)
                if allowed_exit is not None and q!=allowed_exit: zero_vars.append(x)
    # source
    sr,sc,sd=start
    if (sr,sc,sd) in portrow: beq[portrow[(sr,sc,sd)]]=1
    A=coo_matrix((vals,(rows,cols)),shape=(nrow[0],nv[0])).tocsr()
    cobj=-np.array(var_hits,float)
    ubv=np.full(nv[0],np.inf); ubv[zero_vars]=0
    res=linprog(cobj,A_eq=A,b_eq=np.array(beq,float),bounds=np.stack([np.zeros(nv[0]),ubv],1),method="highs",integrality=np.ones(nv[0]) if integer else None)
    if res.status!=0: return (-1 if res.status==2 else float('inf'))
    return -res.fun
if __name__=="__main__":
    import sys,time
    rows_=[l for l in open("../records/board_7x7_472_raw.txt").read().split("\n")[1:] if l.strip()][:7]
    mp={'.':0,'\\':2,'/':3}; cells=[[mp[ch] for ch in r] for r in rows_]
    for k in (1,2,3,4):
        t=time.time(); v=window_bound(7,cells,(0,0,0),k=k); print(f"fixed 472 board, {k}x{k} tiles: LP={v:.2f}  ({time.time()-t:.1f}s)",flush=True)
