"""Compute the two matching mirror words, reset parity and shell contributions."""
from verify import *
from collections import Counter
from itertools import product
D={(1,0):'D',(-1,0):'U',(0,1):'R',(0,-1):'L'}
def certify(f,p,L,B,ud):
    b,c=read(f+'.txt')
    n=len(b);m=n//2
    v,e=verify(b,c,2*p+2*L+B)
    h=[s for s in v if s[-1]!='.']
    g=list(map(list,b))
    states=[]
    for r,c,*_ in h:
        states.append(list(map("".join,g)))
        g[r][c]=flip[g[r][c]]
    states.append(e)
    word=[s[:2] for s in h]
    q=p+L+B
    assert word[p:p+L]==word[q:q+L]
    assert h[p][2:4]==tuple(-a for a in h[q][2:4])
    assert h[p+1][2:4]==h[q+1][2:4]
    def odd(i,j):
        return {k for k,t in Counter(word[i:j]).items() if t%2}
    A=odd(p,p+L);C=odd(p+L,q);R=A^C
    assert len(R)==4 and R==set(product(*map(set,zip(*R))))
    assert set(word[p:p+L])&R=={word[p],word[p+L-1]}
    assert not R.intersection(word[p+1:p+L-1])
    print('P,L,B',p,L,B,'reset',sorted(R),'odd counts',len(A),len(C),'common',len(A&C))
    print('corner hits',[(i,(r,c),D[y,x]) for r,c,y,x,i,a in h if (r,c) in R])
    print('shells',[sum(min(r,c,n-1-r,n-1-c)==k for r,c in word) for k in range(m+1)])
    print('odd in copy / odd in bridge / XOR / visitation count')
    count=Counter(word)
    for r in range(n):
        print(*[''.join('1' if (r,c) in a else '.' for c in range(n)) for a in (A,C,R)],
              ' '.join('%3d'%count[r,c] for c in range(n)))
    if not ud:return
    assert e==b[::-1]
    assert [(n-1-r,c) for r,c,*_ in v]==[s[:2] for s in reversed(v)]
    axis=[(i,c,D[y,x]) for r,c,y,x,i,a in v if r==m and y and a=='.']
    print('axis crossings',axis,Counter((c,d) for i,c,d in axis))
    for i in [p+L//2,len(h)//2,q+L//2]:
        g=states[i]
        mismatch={(r,c) for r,c in product(range(n),repeat=2) if g[r][c]!=g[n-1-r][c]}
        assert mismatch==(set() if i==len(h)//2 else R)
        j=0
        while j<min(i,len(h)-i) and word[i+j]==(n-1-word[i-j-1][0],word[i-j-1][1]): j+=1
        assert j==(len(h)//2 if not mismatch else L//2)
        print('center',next(t for t in axis if t[0]==i),'radius',j,'mismatched cells',sorted(mismatch))
    print('bridge',' '.join(str(r)+str(c) for r,c in word[p+L:q]))
    print('copy',' '.join(str(r)+str(c) for r,c in word[p:p+L]))
    print('full hit word',' '.join(str(r)+str(c) for r,c in word))
for f,p,L,B in [('5',40,12,16),('7',0,216,40),('quarter',0,284,52)]:
    certify(f,p,L,B,True)
for n in [5,7,9,11]:
    t=7*2**(n-1)-2*n-6
    certify('ring'+str(n),0,(t-2*n+2)//2,2*n-2,False)
