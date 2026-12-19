# Independent Python verifier (shares no code with the Java searches).
# OEIS A350155 rule: the beam enters the top of column `col` (the 'V' marker) moving down;
# '\' maps (dr,dc)->(dc,dr), '/' maps (dr,dc)->(-dc,-dr); each reflection counts one hit and
# toggles that mirror ('\'<->'/'); the run ends when the beam leaves the grid.
# Also reports whether the trajectory is a time-reversal palindrome under any of the 8 square symmetries.
# Usage: python verify.py <file> [n=7]  -- checks every 'V' + n-row block in the file.
import sys
def sim(rows, col):
    n=len(rows); g=[list(r) for r in rows]; r,c,dr,dc,h=0,col,1,0,0; path=[]
    while 0<=r<n and 0<=c<n:
        path.append((r,c,dr,dc))
        ch=g[r][c]
        if ch=='\\': dr,dc=dc,dr; g[r][c]='/'; h+=1
        elif ch=='/': dr,dc=-dc,-dr; g[r][c]='\\'; h+=1
        r+=dr; c+=dc
    return h, path, (r,c)
def syms(n):
    out=[]
    for k in range(4):
        for refl in (False,True):
            def f(r,c,dr,dc,k=k,refl=refl):
                for _ in range(k): r,c,dr,dc=c,n-1-r,dc,-dr
                if refl: c,dc=n-1-c,-dc
                return r,c,dr,dc
            out.append((k,refl,f))
    return out
def palindrome(path, n):
    # cell-visit sequence (position + direction of travel when entering the cell)
    L=len(path); res=[]
    for k,refl,f in syms(n):
        if k==0 and not refl: continue
        ok=True
        for i in range(L):
            r,c,dr,dc=path[i]; R,C,DR,DC=path[L-1-i]
            # reversed traversal of cell L-1-i: same cell, direction reversed (it is left in the reverse sense);
            # compare positions only plus reversed incoming/outgoing handled by position sequence equality
            if f(r,c,0,0)[:2]!=(R,C): ok=False; break
        if ok: res.append(f"rot{90*k}{'+refl' if refl else ''}")
    return res
if __name__=='__main__':
    n=int(sys.argv[2]) if len(sys.argv)>2 else 7
    L=[l.rstrip('\r\n') for l in open(sys.argv[1])]
    for i,l in enumerate(L):
        if 'V' in l and l.strip()=='V' and i+n<len(L):
            col=l.index('V'); rows=[x.ljust(n,'.')[:n] for x in L[i+1:i+1+n]]
            h,path,ex=sim(rows,col); pal=palindrome(path,n)
            print(f"col={col} pySim={h} visits={len(path)} exit={ex} palindromeSym={pal if pal else 'NONE (asymmetric)'} row0={rows[0]}")
