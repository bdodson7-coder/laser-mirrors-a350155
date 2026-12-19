"""Independent audit of novelty against a frozen pool and exact replay chains."""
from pathlib import Path
from collections import Counter, defaultdict
import re
import argparse

def trace(col, flat):
    board=list(flat)
    r,c,dr,dc=0,int(col),1,0
    seq=[]
    while 0<=r<7 and 0<=c<7:
        p=7*r+c
        m=board[p]
        if m!='.':
            seq.append((p,dr,dc))
            if m=='/':
                dr,dc=-dc,-dr
                board[p]='\\'
            else:
                dr,dc=dc,dr
                board[p]='/'
        r+=dr
        c+=dc
    return seq

tables=[]
for swap in (False, True):
    for a in (False, True):
        for b in (False, True):
            tab=[]
            for p in range(49):
                i,j=divmod(p,7)
                if a: i=6-i
                if b: j=6-j
                tab.append(7*j+i if swap else i*7+j)
            tables.append(bytes(tab+list(range(49,256))))

def canonical(seq):
    v=bytes(p[0] for p in seq)
    return min(y for tab in tables for x in [v.translate(tab)] for y in [x,x[::-1]])

def verify(seq,chain):
    start=-1
    end=len(seq)
    cells=[p[0] for p in seq]
    matches = re.findall(r'C([46])\((\d+),(\d+),L=(\d+),B=(\d+),0x([a-f0-9]+)\)',chain)
    assert matches or chain.strip()=='-'
    for t,i,j,l,b,x in matches:
        i,j,l,b=int(i)-1,int(j)-1,int(l),int(b)
        assert start<i and j+l<=end and j-i==l+b
        assert seq[i][1:]==tuple(-u for u in seq[j][1:])
        assert cells[i:i+l]==cells[j:j+l]
        changed={p for p,n in Counter(cells[i:j]).items() if n%2}
        assert len(changed)==int(t) and sum(1<<p for p in changed)==int(x,16) and cells[i] in changed
        graph=defaultdict(set)
        for p in changed:
            r,c=divmod(p,7)
            graph[r].add(c+7)
            graph[c+7].add(r)
        assert all(len(v)==2 for v in graph.values())
        seen=set()
        todo=[next(iter(graph))]
        while todo:
            v=todo.pop()
            if v in seen: continue
            seen.add(v)
            todo.extend(graph[v]-seen)
        assert len(seen)==int(t)
        start,end=i,i+l

def audit(path,known):
    count=0
    for r in Path(path).read_text().splitlines():
        h,c,flat,*fields=r.split('\t')
        seq=trace(c,flat)
        assert len(seq)==int(h)
        key=canonical(seq)
        if fields:
            assert key not in known
            s=fields[-1]
            parts=re.split('deepest=|mixedChain=|outer6=',s)[1:]
            assert len(parts)==3
            assert [len(re.findall(r'C[46]\(', p)) for p in parts[:2]]==list(map(int, fields[4:6]))
            for part in parts:
                verify(seq,part)
            if fields[6]=='1':
                v=bytes(p[0] for p in seq)
                assert all(v.translate(tab)!=v[::-1] for tab in tables)
        known.add(key)
        count+=1
    print(path,count,'rows, cumulative distinct paths',len(known))

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable audit assertions")
    parser=argparse.ArgumentParser()
    parser.add_argument("baseline")
    parser.add_argument("new_labels", help="--labels output for just the new discoveries")
    args=parser.parse_args()
    known=set()
    audit(args.baseline,known)
    audit(args.new_labels,known)
