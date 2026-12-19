# Tested. Do not change this file.

def hits(rows):
    n=len(rows); g=[list(r) for r in rows]
    r,c,dr,dc=-1,0,1,0; h=0
    while True:
        r+=dr; c+=dc
        if not(0<=r<n and 0<=c<n): return h
        m=g[r][c]
        if m=='B': dr,dc=dc,dr; g[r][c]='S'; h+=1
        elif m=='S': dr,dc=-dc,-dr; g[r][c]='B'; h+=1

# A layer is 20 characters: 5 cells at each of the 4 corners.
CELLS=[(0,0),(0,1),(0,2),(1,0),(2,0)]

def hits_limited(rows,limit):      # same as hits, but gives up with -1 after limit steps
    n=len(rows); g=[list(r) for r in rows]
    r,c,dr,dc=-1,0,1,0; h=0
    for _ in range(limit):
        r+=dr; c+=dc
        if not(0<=r<n and 0<=c<n): return h
        m=g[r][c]
        if m=='B': dr,dc=dc,dr; g[r][c]='S'; h+=1
        elif m=='S': dr,dc=-dc,-dr; g[r][c]='B'; h+=1
    return -1

def build(core,layers):            # layers[0] is the innermost ring
    L=len(layers); k=len(core); n=k+2*L
    g=[['.']*n for _ in range(n)]
    for r in range(k):
        for c in range(k): g[L+r][L+c]=core[r][c]
    for t,lay in enumerate(layers):
        i=L-1-t
        for q in range(4):
            for j,(a,b) in enumerate(CELLS):
                r,c=i+a,i+b
                if q&1: c=n-1-c
                if q&2: r=n-1-r
                ch=lay[5*q+j]
                if ch!='.': g[r][c]=ch
    return [''.join(r) for r in g]

def scores(core,p1,p2,reps):       # two ring patterns, repeated in turn
    return [hits(build(core,[p1,p2]*m)) for m in reps]

CORE=["BBB","S.B","BBS"]
BASE="BB..."+"BB..."+"BB..."+"SS..."  # known family: top BB BB, bottom BB SS


if __name__=="__main__":
    assert hits(["B.BSB.B","SSBBBBB",".SSBBB.","SB.S.BS",".SSBSS.","BBBSSSS","B.BSS.S"])==472
    assert scores(CORE,BASE,BASE,[1,2,3])==[428,7140,114652]
    assert hits_limited(build(CORE,[BASE]*4),10**7)==7140
    print("laser.py OK")
