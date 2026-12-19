"""Build the exact checker with the richer synchronized crossing features."""
from pathlib import Path
import sys

v3 = Path("../../theory_astra_v3")
s = (v3 / "verify.py").read_text(encoding="utf-8")
s = s.replace("from fractions import Fraction as Q", "from fractions import Fraction as Q\nfrom functools import lru_cache")
patterns = """patterns=[
    ((0,-1),(0,0)), ((0,1),(0,2)), ((0,0),(-1,0)), ((0,1),(-1,1)),
    ((-1,0),(-1,1)), ((1,0),(1,1)), ((0,0),), ((0,1),),
    ((-1,0),), ((-1,1),), ((1,0),), ((1,1),),
    ((0,0),(1,0)), ((0,1),(1,1)),
]
sample_offsets = [(0,0),(0,1)] + offsets

def patterns_floor(tilted):
    return sum(min(tilted[p,q,k,0,-2] for p in range(3)
                   for q in range(3 if len(pat)==2 else 1))
               for k,pat in enumerate(patterns))
"""
s = s.replace("flip=(0,2,1)", "flip=(0,2,1)\n"+patterns)
s = s.replace("""        if p==-1:
""", """        if z==-2:
            assert any((o,i,j,x) in edges for x in (True,False))
            assert 0<=di<len(patterns) and dj==0 and 0<=p<3
            assert 0<=q<(3 if len(patterns[di])==2 else 1)
            for u,v in patterns[di]:
                assert ((j+v,i+u) if o else (i+u,j+v)) in idx
        elif p==-1:
""")
s = s.replace("    if not aux: assert delta>0", """    delta+=patterns_floor(tilted)
    if not aux: assert delta>0
    global enabled, evaluate_all
    enabled={edge:[] for edge in edges}
    for o,i,j,p,q,k,v,z in charges:
        if z==-2:
            edge=next(edge for edge in edges if edge[:3]==(o,i,j))
            if k not in enabled[edge]:
                enabled[edge].append(k)

    @lru_cache(maxsize=3**len(sample_offsets))
    def evaluate_all(pat):
        code=dict(zip(sample_offsets,pat))
        return tuple(crossing_charge(*edge,code.__getitem__) for edge in edges)
""")
start = s.index("def port(a,d):")
end = s.index("def rectangles():", start)
s = s[:start] + """def rich_cost(o,i,j,both,code):
    total=0
    for k in enabled[o,i,j,both]:
        pts=patterns[k]
        p=code(*pts[0])
        q=code(*pts[1]) if len(pts)==2 else 0
        total+=charges[o,i,j,p,q,k,0,-2] if (o,i,j,p,q,k,0,-2) in charges else 0
    return total

def crossing_charge(o,i,j,both,code):
    total=rich_cost(o,i,j,both,code)
    if not both:
        return total+charges.get((o,i,j,-1,-1,0,0,-1),0)
    p,q=code(0,0),code(0,1)
    total+=charges.get((o,i,j,p,q,0,0,-1),0)
    return total+sum(charges.get((o,i,j,p,q,u,v,code(u,v)),0) for u,v in offsets)

def step_charge(a,direction,side,grid,both):
    r,c=cells[a]
    dr,dc=D[side]
    i,j=(c,min(r,r+dr)) if dr else (r,min(c,c+dc))
    def code(u,v):
        rc=(j+v,i+u) if dr else (i+u,j+v)
        t=grid[idx[rc]] if rc in idx else 0
        return t if direction>=2 else flip[t]
    return crossing_charge(0,i,j,both,code)

""" + s[end:]
s = s.replace("port(a,d) if ordinary else None","ordinary")
s = s.replace("""        for a,d,x in boundary:
            grid=g[:]
            d^=2
""","""        for a,d,ordinary in boundary:
            grid=g[:]
            x=step_charge(a,d^2,d,grid,False) if ordinary else None
            d^=2
""")
i = s.index("                if (a,d) in exits:break")
j = s.index("                a=idx[r+dr,c+dc]",i)
s = s[:i]+"""                if (a,d) in exits:break
                dr,dc=D[d]
                cost+=step_charge(a,d,d,grid,True)
"""+s[j:]
s = s.replace("yield state,t,cost,x,exits[a,d]", "yield state,t,cost,x,step_charge(a,d,d,grid,False) if exits[a,d] else None")
s = s.replace("[(0,0),(0,1)]+offsets","sample_offsets")
s = s.replace("""        code=dict(zip(offsets,pat[2:]))
        for o,i,j,both in edges:
            cost=(inside_cost(o,i,j,pat[0],pat[1],lambda u,w:code[u,w]) if both
                  else charges.get((o,i,j,-1,-1,0,0,-1),0))
""", """        for (o,i,j,both),cost in zip(edges,evaluate_all(pat)):
""")
s = s.replace("return t[-1,-1,0,0,-1]+min(", "return t[-1,-1,0,0,-1]+patterns_floor(t)+min(")
s = s.replace("source='four.cpp'", "source='verify_rich.cpp'")
s = s[:s.index("if __name__=='__main__':")]
s += """
def single(main):
    B,d,S,W,A,L=certify(main)
    h=len(S)
    J=d*(1+B)
    tail=2*h-1
    estimates=[four_bound(B,Q(2),J,A,A,n,n==tail) for n in range(1,tail+1)]
    factor=max(-(-x[1]//1) for x in estimates)
    print('uniform integer factor',factor)
    print('n hits visits floor(factor*B^n)')
    for n,hit in enumerate(hits,1):
        v=L[n,0][0]
        upper=estimates[min(n,tail)-1][0]
        total=sum(x*B**(-sum(rc)) for rot in range(4) for rc,x in L[n,rot][2].items())
        assert all(L[n,rot][0]==v for rot in range(4))
        assert 2*(v-1)*J*B**(1-n)<=total<=upper
        assert hit<=v<=1+upper*B**(n-1)/(2*J)<=factor*B**n
        print(n,hit,v,(factor*B**n)//1)
    return B,factor

if __name__=='__main__':
    args=[here / x for x in sys.argv[1:] if x!='--fast']
    if len(args)==1:
        single(*args)
    else:
        verify(*args)
    print('PASS',flush=True)
"""
s = s.replace("small=json.loads((here/'small.json').read_text())", "small=json.loads("+repr((v3/'small.json').read_text())+")")
if len(sys.argv)>1:
    cert=Path(sys.argv[1])
    sources={cert.name:cert.read_text(), 'verify_rich.cpp':Path('verify_rich.cpp').read_text()}
    s=s.replace("small=json.loads", "embedded="+repr(sources)+"\nsmall=json.loads", 1)
    s=s.replace("json.loads(path.read_text())","json.loads(embedded[path.name])")
    s=s.replace("        exe=Path(tmp)/'local.exe'", "        (Path(tmp)/source).write_text(embedded[source],encoding='utf-8')\n        exe=Path(tmp)/'local.exe'")
    s=s.replace("str(here/source)", "str(Path(tmp)/source)")
    s=s.replace("args=[here / x for x in sys.argv[1:] if x!='--fast']","assert sys.argv[1:] in ([], ['--fast'])\n    args=[Path("+repr(cert.name)+")]")
    Path("standalone.py").write_text(s,encoding="utf-8")
else:
    Path("verify.py").write_text(s,encoding="utf-8")
