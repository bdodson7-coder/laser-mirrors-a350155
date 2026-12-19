"""Turn each search improvement into a top-entry board and check its complete trajectory."""
from verify import *
def reconstruct(h,c,half):
    n=9
    m=n//2
    assert len(half)==(m+1)*n and half[m*n+c]=='.'
    g=[half[i:i+n] for i in range(0,len(half),n)]
    g+=g[-2::-1]
    end,port,k,w=walk(g,m+1,c,1,0)
    rows,(r,j,y,x),l,u=walk(g,m-1,c,-1,0,True)
    assert h==2*k==2*l and end==rows[::-1]
    assert port==(n-1-r,j,-y,x)
    assert [(n-1-a,b) for a,b,*_ in u]==[(a,b) for a,b,*_ in w]
    while (y,x)!=(-1,0):
        rows=[''.join(flip.get(a,a) for a in line) for line in zip(*rows[::-1])]
        r,j,y,x=j,n-1-r,x,-y
    assert r==-1
    verify(rows,j,h)
    return ' '*j+'V\n'+'\n'.join(rows)+'\n'

if __name__=='__main__':
    for file in sys.argv[1:]:
        for i,line in enumerate(Path(file).read_text(encoding="utf-8-sig").splitlines()):
            score,c,*_,half=line.split()
            board=reconstruct(int(score),int(c),half)
        Path(file).with_suffix('.txt').write_text(board)
        print(f"{file} checked {i+1} witnesses")

