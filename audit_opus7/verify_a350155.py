# From-scratch A350155 simulator (Opus #7 audit). No code shared with project.
import sys, itertools
def sim(rows, r=0, c=None, d=(1,0)):
    g=[list(x) for x in rows]; n=len(g); assert all(len(x)==n for x in g)
    if c is None: c=0
    hits=visits=0; seen=set(); used=set()
    while 0<=r<n and 0<=c<n:
        st=(r,c,d,tuple(map(tuple,g)))
        visits+=1
        ch=g[r][c]
        dr,dc=d
        if ch=='/':  d=(-dc,-dr); g[r][c]='\\'; hits+=1; used.add((r,c))
        elif ch=='\\': d=(dc,dr); g[r][c]='/'; hits+=1; used.add((r,c))
        else: assert ch=='.'
        r+=d[0]; c+=d[1]
        if visits>10**7: raise RuntimeError('loop?')
    side = 'top' if r<0 else 'bottom' if r>=n else 'left' if c<0 else 'right'
    return hits, visits, (r,c), side, d, used, g
if __name__=='__main__':
    oeis={3:["\\\\\\","/\\/","\\./"],
    4:["\\\\\\\\","\\\\/.","\\///","\\\\//"],
    5:["\\\\\\.\\","/\\\\\\\\","/./\\\\","\\/\\//","\\\\/./"],
    6:["\\\\\\/\\\\","\\\\..\\\\","/\\//\\/",".//\\\\.","\\\\\\\\//","\\.\\/./"]}
    for n,b in oeis.items():
        h,v,ex,side,d,used,_=sim(b); print(f"OEIS n={n}: hits={h} visits={v} exit-from {side} at {ex}")
    rows=[l.strip() for l in open(sys.argv[1]) if l.strip()][1:]
    h,v,ex,side,d,used,final=sim(rows)
    mirrors=sum(ch in '/\\' for row in rows for ch in row)
    print(f"472 board: hits={h} cell-visits={v} exit leaves via {side}, out-of-grid coord {ex}, dir {d}")
    print(f"mirrors placed={mirrors}, empties={49-mirrors}, mirrors actually hit={len(used)}, unhit mirrors={[ (r,c) for r in range(7) for c in range(7) if rows[r][c]!='.' and (r,c) not in used]}")
    print("final board:"); print("\n".join(''.join(x) for x in final))
    # parity: hits odd iff exits horizontally (entered vertically)
    print("parity check (odd hits <=> horizontal exit):", (h%2==1)==(side in('left','right')))
    # reversibility check: reverse the beam from exit through final board must return to entry with original board
    def rev(final, ex, d):
        g=[list(x) for x in final]; n=len(g); r,c=ex[0]-d[0],ex[1]-d[1]; dd=(-d[0],-d[1]); hits=0
        while 0<=r<n and 0<=c<n:
            ch=g[r][c]
            # undo: the mirror currently shows post-flip state; beam reversal on pre-flip mirror: flip back first
            if ch in '/\\':
                g[r][c] = '/' if ch=='\\' else '\\'; ch=g[r][c]; hits+=1
                dr,dc=dd
                dd = (-dc,-dr) if ch=='/' else (dc,dr)
            r+=dd[0]; c+=dd[1]
        return hits,(r,c),dd,[''.join(x) for x in g]
    rh,rex,rd,rg=rev(final,ex,d)
    print(f"time-reversal: hits={rh} exits at {rex} dir {rd}; restores original board: {rg==rows}")
    # all entries for the 472 board (sanity info)
    best=[]
    n=7
    for s in range(n):
        for (r,c,dd,name) in [(0,s,(1,0),'top'),(n-1,s,(-1,0),'bottom'),(s,0,(0,1),'left'),(s,n-1,(0,-1),'right')]:
            best.append((sim(rows,r,c,dd)[0],name,s))
    best.sort(reverse=True); print("472 board, top-5 over all 28 entry ports:",best[:5])
