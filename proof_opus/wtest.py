from window_lp import window_bound
DR=[1,-1,0,0]; DC=[0,0,1,-1]
def best_board(n):
    best=[0,None]; g=[[-1]*n for _ in range(n)]
    def dfs(r,c,d,h,init):
        fl=[]
        while 0<=r<n and 0<=c<n:
            v=g[r][c]
            if v==-1:
                for ch in (0,2,3):
                    init[(r,c)]=ch
                    if ch==0: g[r][c]=0; dfs(r+DR[d],c+DC[d],d,h,init)
                    else: nd=d^ch; g[r][c]=ch^1; dfs(r+DR[nd],c+DC[nd],nd,h+1,init)
                g[r][c]=-1; del init[(r,c)]; break
            if v>=2: d^=v; g[r][c]=v^1; fl.append((r,c)); h+=1
            r+=DR[d]; c+=DC[d]
        else:
            if h>best[0]: best[0]=h; best[1]=(dict(init),)
        for (a,b) in reversed(fl): g[a][b]^=1
    for col in range((n+1)//2):
        dfs(0,col,0,0,{})
        if best[1] and len(best[1])==1: best[1]=best[1]+(col,)
    return best
for n in (3,4):
    h,(init,col)=best_board(n)
    cells=[[init.get((r,c),0) for c in range(n)] for r in range(n)]
    print(n,h,col,[window_bound(n,cells,(0,col,0),k=k) for k in range(1,n+1)])
