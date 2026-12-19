# Min #broken pairs over ALL exact-palindrome midpoint types along a board's trajectory.
from midscan import sim, FL
def states(rows,col=0):
    n=len(rows); g=[list(r) for r in rows]; r,c,dr,dc,h=0,col,1,0,0
    while 0<=r<n and 0<=c<n:
        yield h,r,c,dr,dc,g
        ch=g[r][c]
        if ch=='\\': dr,dc=dc,dr; g[r][c]='/'; h+=1
        elif ch=='/': dr,dc=-dc,-dr; g[r][c]='\\'; h+=1
        r+=dr; c+=dc
def scan(rows,col=0):
    n=len(rows); res={}
    def upd(k,b,h):
        if k not in res or b<res[k][0]: res[k]=(b,h)
    for h,r,c,dr,dc,g in states(rows,col):
        ch=g[r][c]
        # UD (axis horizontal): same-char pairs
        udb=lambda: sum(g[i][j]!=g[n-1-i][j] for i in range(n//2) for j in range(n))
        lrb=lambda: sum(g[i][j]!=g[i][n-1-j] for i in range(n) for j in range(n//2))
        if dc==0:
            if (n%2 and r==n//2 and ch=='.') or (n%2==0 and ((r==n//2 and dr==1) or (r==n//2-1 and dr==-1))): upd('UD',udb(),h)
        if dr==0:
            if (n%2 and c==n//2 and ch=='.') or (n%2==0 and ((c==n//2 and dc==1) or (c==n//2-1 and dc==-1))): upd('LR',lrb(),h)
        if n%2 and r==n//2 and c==n//2 and ch=='.':
            upd('R180',sum(g[n-1-i][n-1-j]!=FL[g[i][j]] for i in range(n) for j in range(n) if i*n+j<n*n-1-i*n-j),h)
        # transpose: hit on '/' at diagonal cell; pairs flipped; other diag cells empty
        if r==c and ch=='/':
            b=sum(g[j][i]!=FL[g[i][j]] for i in range(n) for j in range(i+1,n))+sum(g[i][i]!='.' for i in range(n) if i!=r)
            upd('TR',b,h)
        if r+c==n-1 and ch=='\\':
            b=sum(g[n-1-j][n-1-i]!=FL[g[i][j]] for i in range(n) for j in range(n) if i+j<n-1)+sum(g[i][n-1-i]!='.' for i in range(n) if i!=r)
            upd('AT',b,h)
    return res
if __name__=='__main__':
    import midscan as M
    B4=["\\\\\\\\", "\\\\/.", "\\///", "\\\\//"]
    B5=["\\\\\\.\\", "/\\\\\\\\", "/./\\\\", "\\/\\//", "\\\\/./"]
    B6=["\\\\\\/\\\\", "\\\\..\\\\", "/\\//\\/", ".//\\\\.", "\\\\\\\\//", "\\.\\/./"]
    B7=["\\\\...\\\\", ".\\\\.\\\\.", "..\\\\\\..", "../.\\..", "..\\\\/..", ".\\\\.//.", "\\\\...//"]
    B8=["\\\\....\\\\", ".\\\\..\\\\.", "..\\\\\\\\..", "...\\\\...", "../..\\..", "..\\\\//..", ".\\\\..//.", "\\\\....//"]
    B472=open('../records/board_7x7_472_raw.txt').read().split()[1:]
    for b,l in [(B4,'4x4 49'),(B5,'5x5 120'),(B6,'6x6 233'),(B7,'7x7 428'),(B472,'7x7 472'),(B8,'8x8 810')]:
        print(l, sim(b), {k:v for k,v in sorted(scan(b).items())})
