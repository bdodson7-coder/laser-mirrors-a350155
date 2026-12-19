"""Window-automaton LP (= Lagrangian with OPTIMAL directed port charges) on Astra's pinwheel tiling."""
import sys,time
from window_lp import window_bound
def pinwheel(n):
    m=n//2; # n odd: rectangles m x (m+1) around center
    A=[(r,c) for r in range(0,m) for c in range(0,m+1)]
    B=[(r,c) for r in range(0,m+1) for c in range(m+1,n)]
    C=[(r,c) for r in range(m+1,n) for c in range(m,n)]
    D=[(r,c) for r in range(m,n) for c in range(0,m)]
    T=[A,B,C,D,[(m,m)]]
    assert sorted(sum(T,[]))==[(r,c) for r in range(n) for c in range(n)]
    return T
def mirror_tiles(T,n): return [[(r,n-1-c) for (r,c) in t] for t in T]
mp={'.':0,'\\':2,'/':3}
def load(f):
    L=[l.rstrip("\r") for l in open(f).read().split("\n") if l.strip()]
    return L[0].index('V'),[[mp[ch] for ch in r] for r in L[1:]]
if __name__=="__main__":
    col,cells=load("witnesses/board7.txt"); n=7
    for name,T in (("pinwheel",pinwheel(7)),("reflected",mirror_tiles(pinwheel(7),7))):
        t=time.time(); print(f"fixed 472 board, {name} 3x4 tiling: LP={window_bound(7,cells,(0,col,0),tiles=T):.2f} ({time.time()-t:.1f}s)",flush=True)
    col,cells=load("witnesses/board5.txt")
    print("fixed 120 board pinwheel:",window_bound(5,cells,(0,col,0),tiles=pinwheel(5)),flush=True)
    n=5; unk=[[-1]*n for _ in range(n)]
    for c in range(3):
        t=time.time()
        a=window_bound(5,unk,(0,c,0),tiles=pinwheel(5)); b=window_bound(5,unk,(0,c,0),tiles=mirror_tiles(pinwheel(5),5)); k1=window_bound(5,unk,(0,c,0),k=1)
        print(f"5x5 root col {c}: 1x1-LP={k1:.1f}  pinwheel-LP={a:.1f}  reflected={b:.1f}  ({time.time()-t:.1f}s)",flush=True)
