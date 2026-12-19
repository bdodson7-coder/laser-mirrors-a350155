from verify import *
from collections import Counter
def show(g): print('\n'.join(map("".join,g)))
def analyse(file):
    rows,col=read(file)
    v,end=verify(rows,col)
    n=len(rows)
    m=n//2
    h=[(r,c,y,x) for r,c,y,x,i,a in v if a!='.']
    H=len(h)
    assert all((n-1-r,c,y,-x)==b for (r,c,y,x),b in zip([a[:4] for a in v if a[5]=='.'],reversed([a[:4] for a in v if a[5]=='.'])))
    g=list(map(list,rows))
    masks=[0]
    for i,(r,c,y,x) in enumerate(h):
        masks.append(masks[-1]^(1<<(r*n+c)))
        if i<H//2:g[r][c]=flip[g[r][c]]
    print("mid")
    show(g)
    print("end")
    show(end)
    print("counts")
    ct=Counter(t[:2] for t in h)
    for r in range(n): print(*['%3d'%ct[r,c] for c in range(n)])
    print("axis",[(i,c,'D' if y>0 else 'U') for r,c,y,x,i,a in v if r==m and y and a=='.'])
    print('UD centers')
    centers=[]
    for r,c,y,x,i,a in v:
        if r!=m or not y or a!='.':continue
        j=0
        while j<min(i,H-i) and (n-1-h[i-j-1][0],h[i-j-1][1])==h[i+j][:2]:j+=1
        centers.append((j,i,c))
    print(sorted(centers,reverse=True)[:15])
    def cells(a): return [(i//n,i%n) for i in range(n*n) if a>>i&1]
    events=[]
    for i,(r,c,y,x) in enumerate(h):
        for j in range(i+1,H):
            if h[j]!=(r,c,-y,-x):continue
            a=masks[i]^masks[j]
            if a.bit_count()!=4 or not a>>(r*n+c)&1:continue
            l=0
            while j+l<H and i+l<j and h[i+l][:2]==h[j+l][:2]: l+=1
            events.append((l,i,j,j-i-l,cells(a)))
    for e in sorted(events,reverse=True)[:10]:print(e)
    l,i,j,b,corners=max(events)
    code=lambda seq:" ".join(str(r)+str(c) for r,c,*_ in seq)
    print("prefix",code(h[:i]),"bridge",code(h[i+l:j]),"suffix",code(h[j+l:]))
    print("copy",code(h[i:i+l]))
    print("corners",[(i,s) for i,s in enumerate(h) if s[:2] in corners])
if __name__=="__main__":
    for f in sys.argv[1:]: analyse(f)
