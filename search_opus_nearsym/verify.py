# Independent Python check (does NOT share code with the Java search). Usage: python verify.py file n
# Rule (OEIS A350155): beam enters the top of column `col` (marked by V) moving down; '\' maps (dr,dc)->(dc,dr),
# '/' maps (dr,dc)->(-dc,-dr); every reflection counts one hit and toggles the mirror; stop when beam leaves.
import sys
def sim(rows,col):
    n=len(rows); g=[list(r) for r in rows]; r,c,dr,dc,h=0,col,1,0,0
    seen=set()
    while 0<=r<n and 0<=c<n:
        ch=g[r][c]
        if ch=='\\': dr,dc=dc,dr; g[r][c]='/'; h+=1
        elif ch=='/': dr,dc=-dc,-dr; g[r][c]='\\'; h+=1
        r+=dr; c+=dc
    return h
L=[l.rstrip('\r\n') for l in open(sys.argv[1])]; n=int(sys.argv[2])
for i,l in enumerate(L):
    if l.strip()=='V' and i+n<len(L):
        col=l.index('V'); rows=L[i+1:i+1+n]; print(f'col={col} pySim={sim(rows,col)} first={rows[0]}')
