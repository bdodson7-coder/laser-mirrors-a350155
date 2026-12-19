# Anatomy of a near-palindrome: take board, find the min-break midpoint (LR/UD, given), symmetrize it all 2^k ways,
# report palindromic half lengths and first-touch times of broken cells in F and B halves.
import itertools
FL={'\\':'/','/':'\\','.':'.'}
DR=[1,0,-1,0]; DC=[0,1,0,-1]
def step_dir(ch,d):
    dr,dc=DR[d],DC[d]
    if ch=='\\': dr,dc=dc,dr
    elif ch=='/': dr,dc=-dc,-dr
    return [(1,0),(0,1),(-1,0),(0,-1)].index((dr,dc))
def run(g,r,c,d,n,watch=()):
    g=[row[:] for row in g]; h=0; first={}
    while 0<=r<n and 0<=c<n:
        if (r,c) in watch and (r,c) not in first: first[(r,c)]=h
        ch=g[r][c]
        if ch!='.': d=step_dir(ch,d); g[r][c]=FL[ch]; h+=1
        r+=DR[d]; c+=DC[d]
    return h,(r,c,d),first,g
def rotcw(rows):
    n=len(rows); return [[FL[rows[n-1-r][c]] for r in range(n)] for c in range(n)]
def anat(rows,label,axis):
    n=len(rows); g=[list(x) for x in rows]
    # find UD-type midpoint in the (possibly rotated) frame: rotate board so that axis is UD, entry follows
    # simpler: simulate original, at each state convert config to frame.
    r,c,d,h=0,0,0,0; best=None
    G=[x[:] for x in g]
    while 0<=r<n and 0<=c<n:
        F=[x[:] for x in G]; rr,cc,dd=r,c,d
        if axis=='LR': F=rotcw(F); rr,cc=c,n-1-r; dd=(d+3)%4
        if dd in (0,2):
            ok=(n%2 and rr==n//2 and F[rr][cc]=='.') or (n%2==0 and ((rr==n//2 and dd==0) or (rr==n//2-1 and dd==2)))
            if ok:
                br=[(i,j) for i in range(n//2) for j in range(n) if F[i][j]!=F[n-1-i][j]]
                if best is None or len(br)<len(best[0]): best=(br,h,F,rr,cc,dd)
        ch=G[r][c]
        if ch!='.': d=step_dir(ch,d); G[r][c]=FL[ch]; h+=1
        r+=DR[d]; c+=DC[d]
    br,t,F,rr,cc,dd=best
    # F start: beam inside (rr,cc) moving dd; for even n edge crossing: F enters (rr,cc) moving dd
    # normalise so F moves down: if dd==2, F enters cell (rr,cc) going up; reverse roles
    print(f'== {label}: {axis} midpoint at hit {t}, broken pairs {br}')
    watch=set(br)|{(n-1-i,j) for i,j in br}
    if n%2: fs=(rr+DR[dd],cc,dd); bs=(rr-DR[dd],cc,(dd+2)%4)
    else: fs=(rr,cc,dd); bs=(rr-DR[dd],cc,(dd+2)%4)
    Fsw=[[FL[x] for x in row] for row in F]
    hf,exf,ff,_=run(F,*fs,n,watch); hb,exb,fb,_=run(Fsw,*bs,n,watch)
    print(f'  actual: hF={hf} exit{exf}  hB={hb} exit{exb}  total={hf+hb}')
    print(f'  first touch (hits so far) F:{ff}  B:{fb}')
    for choice in itertools.product([0,1],repeat=len(br)):
        S=[x[:] for x in F]
        for (i,j),ch in zip(br,choice):
            if ch: S[i][j]=S[n-1-i][j]
            else: S[n-1-i][j]=S[i][j]
        Ssw=[[FL[x] for x in row] for row in S]
        a,ea,_,_=run(S,*fs,n); b,eb,_,_=run(Ssw,*bs,n)
        print(f'  symmetrized {choice}: hF={a} hB={b} total={a+b} exits {ea} {eb}')
B4=["\\\\\\\\", "\\\\/.", "\\///", "\\\\//"]
B6=["\\\\\\/\\\\", "\\\\..\\\\", "/\\//\\/", ".//\\\\.", "\\\\\\\\//", "\\.\\/./"]
B8=["\\\\....\\\\", ".\\\\..\\\\.", "..\\\\\\\\..", "...\\\\...", "../..\\..", "..\\\\//..", ".\\\\..//.", "\\\\....//"]
anat(B4,'4x4 49','LR'); anat(B6,'6x6 233','LR'); anat(B8,'8x8 810','LR')
