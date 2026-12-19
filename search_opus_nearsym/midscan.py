# Independent Python sim (OEIS A350155 rules) + near-symmetry midpoint analysis.
# Rules: beam enters top of column `col` moving down. '\' : (dr,dc)->(dc,dr); '/' : (dr,dc)->(-dc,-dr).
# Each hit counts 1 and flips the mirror ('\'<->'/'). Ends when the beam leaves the grid.
import sys
def sim(rows, col=0):
    n=len(rows); g=[list(r) for r in rows]; r,c,dr,dc,h=0,col,1,0,0
    while 0<=r<n and 0<=c<n:
        ch=g[r][c]
        if ch=='\\': dr,dc=dc,dr; g[r][c]='/'; h+=1
        elif ch=='/': dr,dc=-dc,-dr; g[r][c]='\\'; h+=1
        r+=dr; c+=dc
    return h
def trace(rows,col=0):
    """yield (t_hits, r, c, dr, dc, config) each time beam is INSIDE cell (r,c) before acting."""
    n=len(rows); g=[list(r) for r in rows]; r,c,dr,dc,h=0,col,1,0,0
    while 0<=r<n and 0<=c<n:
        yield h,r,c,dr,dc,[x[:] for x in g]
        ch=g[r][c]
        if ch=='\\': dr,dc=dc,dr; g[r][c]='/'; h+=1
        elif ch=='/': dr,dc=-dc,-dr; g[r][c]='\\'; h+=1
        r+=dr; c+=dc
FL={'\\':'/','/':'\\','.':'.'}
def ud_breaks(g,n):  # UD palindrome: pairs (r,c)-(n-1-r,c) must be SAME char
    return sum(1 for r in range(n//2) for c in range(n) if g[r][c]!=g[n-1-r][c])
def r180_breaks(g,n): # 180 palindrome: pairs must be FLIPPED char
    cells=[(r,c) for r in range(n) for c in range(n)]
    return sum(1 for (r,c) in cells if (r*n+c)<(n*n-1-(r*n+c)) and g[n-1-r][n-1-c]!=FL[g[r][c]])
def rot(rows):  # rotate 90 cw; mirror chars swap
    n=len(rows); return [''.join(FL[rows[n-1-r][c]] for r in range(n)) for c in range(n)]
def analyze(rows,col=0,label=''):
    n=len(rows); tot=sim(rows,col); print(f'== {label} n={n} col={col} hits={tot}')
    # check all 4 rotations of the board for UD near-symmetric midpoints (covers LR axis too)
    best={}
    for k in range(2):  # UD and LR (rotate once)
        B=rows
        for _ in range(k): B=rot(B)
        # entry after rotation: need to re-find entry; easier: rotate config each time inside trace
        for h,r,c,dr,dc,g in trace(rows,col):
            G=g
            rr,cc,ddr,ddc=r,c,dr,dc
            for _ in range(k):
                G=[list(x) for x in rot([''.join(y) for y in G])]; rr,cc=cc,n-1-rr; ddr,ddc=ddc,-ddr
            if ddc!=0: continue
            if n%2==1:
                if rr!=n//2 or G[rr][cc]!='.': continue
            else:
                # beam in row n/2 having come from row n/2-1 moving down (crossing middle edge)
                if not (rr==n//2 and ddr==1): continue
            b=ud_breaks(G,n); key='UD' if k==0 else 'LR'
            if key not in best or b<best[key][0]: best[key]=(b,h)
    if n%2==1:
        for h,r,c,dr,dc,g in trace(rows,col):
            if r==n//2 and c==n//2 and g[r][c]=='.':
                b=r180_breaks(g,n)
                if 'R180' not in best or b<best['R180'][0]: best['R180']=(b,h)
    for k,v in best.items(): print(f'  {k}: min broken pairs={v[0]} at hit t={v[1]} (half={tot/2})')
if __name__=='__main__':
    B4=["\\\\\\\\", "\\\\/.", "\\///", "\\\\//"]
    B5=["\\\\\\.\\", "/\\\\\\\\", "/./\\\\", "\\/\\//", "\\\\/./"]
    B6=["\\\\\\/\\\\", "\\\\..\\\\", "/\\//\\/", ".//\\\\.", "\\\\\\\\//", "\\.\\/./"]
    B7=["\\\\...\\\\", ".\\\\.\\\\.", "..\\\\\\..", "../.\\..", "..\\\\/..", ".\\\\.//.", "\\\\...//"]
    B472=open('../records/board_7x7_472_raw.txt').read().split()[1:]
    for b,l in [(B4,'4x4 opt'),(B5,'5x5 opt'),(B6,'6x6 opt'),(B7,'7x7 428'),(B472,'7x7 472')]: analyze(b,0,l)
