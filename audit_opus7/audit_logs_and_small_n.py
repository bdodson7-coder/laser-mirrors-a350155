import sys
sys.setrecursionlimit(100000)
sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from verify_a350155 import sim
from pathlib import Path
P=str(Path(__file__).resolve().parents[1]/"proof_astra")+"/"
# 1) tree identities from logs
six=[(2579122933,517396955,1202018334),(1824705559,397057734,819412639),(1525125364,337447640,679302603)]
s7=[(1304431693,503147042,366474087),(1131203911,441695943,312439998),(1022693842,400685904,281109991),(947374084,374169194,257413529)]
for name,L,tot in [("six",six,5928953856),("summit720",s7,4405703530)]:
    ok=all(n==3*(n-c-l)+1 for n,c,l in L); print(name,"identities",ok,"sum nodes",sum(x[0] for x in L)==tot)
print("jobs six",1203+1731+2055,"summit",1245+1884+2331+2514)
# 2) replay logged 233 board from six-proof
row="\\\\/.\\\\/\\\\/\\./.\\//\\\\.\\\\//\\\\/\\/.\\\\\\.//"
for line in open(P+"six-proof.txt"):
    if "newBest=233" in line: row=line.split("rows=")[1].strip()
b=[row[i*6:i*6+6] for i in range(6)]
print("six-proof 233 board:",b, "->", sim(b)[:4])
rep=[l.strip() for l in open(P+"six-replay.txt").read().splitlines()[1:7]]
print("six-replay board:",rep,"->",sim(rep)[:4], "same as log:",rep==b)
# 3) 428 OEIS board
b428=["\\\\...\\\\",".\\\\.\\\\.","..\\\\\\..","../.\\..","..\\\\/..",".\\\\.//.","\\\\...//"]
print("OEIS 7x7 428 board ->",sim(b428)[:4])
b810=["\\\\....\\\\",".\\\\..\\\\.","..\\\\\\\\..","...\\\\...","../..\\..","..\\\\//..",".\\\\..//.","\\\\....//"]
print("OEIS 8x8 810 board ->",sim(b810)[:4])
# 4) exhaustive lazy DFS per entry column for n=3,4 (all boards), to see whether entry column changes max
def lazy_max(n,col):
    g=[[None]*n for _ in range(n)]; best=[0]
    def walk(r,c,d,h,flips):
        while 0<=r<n and 0<=c<n:
            ch=g[r][c]
            if ch is None:
                for v in '/\\.':
                    g[r][c]=v; walk(r,c,d,h,[])
                g[r][c]=None
                for (rr,cc) in reversed(flips): g[rr][cc]='/' if g[rr][cc]=='\\' else '\\'
                return
            dr,dc=d
            if ch=='/': d=(-dc,-dr); g[r][c]='\\'; h+=1; flips.append((r,c))
            elif ch=='\\': d=(dc,dr); g[r][c]='/'; h+=1; flips.append((r,c))
            r+=d[0]; c+=d[1]
        best[0]=max(best[0],h)
        for (rr,cc) in reversed(flips): g[rr][cc]='/' if g[rr][cc]=='\\' else '\\'
    walk(0,col,(1,0),0,[])
    return best[0]
for n in (2,3,4):
    print(f"n={n}: exhaustive max by top-entry column:",[lazy_max(n,c) for c in range(n)])
