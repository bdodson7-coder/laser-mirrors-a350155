"""Independent OEIS A350155 replay. Input is a V marker followed by the rows."""
import sys
from pathlib import Path
flip = {"/":"\\", "\\":"/"}
def walk(rows,r,c,y,x,undo=False):
    g=list(map(list,rows))
    n=len(g)
    visits=[]
    h=0
    while 0<=r<n and 0<=c<n:
        m=g[r][c]
        visits.append((r,c,y,x,h,m))
        if m!='.':
            g[r][c]=flip[m]
            if undo: m=g[r][c]
            y,x=(x,y) if m=="\\" else (-x,-y)
            h+=1
        r+=y
        c+=x
    return list(map("".join,g)), (r,c,y,x), h,visits

def verify(rows,col,score=None):
    n=len(rows)
    assert 0<=col<n and all(len(s)==n and set(s)<=set("./\\") for s in rows)
    end,(r,c,y,x),h,v=walk(rows,0,col,1,0)
    start,port,k,w=walk(end,r-y,c-x,-y,-x,True)
    assert port==(-1,col,-1,0) and start==rows and k==h
    assert [s[:2] for s in w]==[s[:2] for s in reversed(v)]
    assert score is None or h==score
    print(f"n={n} entry={col} hits={h} visits={len(v)} exit={(r,c,y,x)} reverse={k} restored")
    return v,end

def read(file):
    mark,*rows=Path(file).read_text().splitlines()
    return rows,mark.index('V')
if __name__=='__main__':
    for f in sys.argv[1:]: verify(*read(f))
