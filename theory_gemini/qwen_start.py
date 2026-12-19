import random, sys, time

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
    s=scores(CORE,BASE,BASE,[1,2,3])
    print("known family, n=7,11,15:",s)
    assert s==[428,7140,114652]
    random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 1)
    end=time.time()+(float(sys.argv[2]) if len(sys.argv)>2 else 60)
    best=(0,)
    while time.time()<end:
        core=[list(r) for r in CORE]; p=[list(BASE),list(BASE)]
        if random.random()<.5: p=[[random.choice('.BS') for _ in range(20)] for _ in p]
        cur=-1; stale=0
        while stale<1500 and time.time()<end:
            c2=[r[:] for r in core]; p2=[x[:] for x in p]
            for _ in range(random.randint(1,3)):
                if random.random()<.15: c2[random.randrange(3)][random.randrange(3)]=random.choice('.BS')
                else: p2[random.randrange(2)][random.randrange(20)]=random.choice('.BS')
            h=scores(c2,p2[0],p2[1],[2])[0]
            if h>=cur:
                stale=0 if h>cur else stale+1; cur=h; core,p=c2,p2
                if h>best[0]:
                    best=(h,[''.join(r) for r in core],''.join(p[0]),''.join(p[1])); print("n=11 score",*best,flush=True)
            else: stale+=1
    h,core,a,b=best
    print("BEST n=7,11,15:",scores(core,a,b,[1,2,3]),core,a,b)
