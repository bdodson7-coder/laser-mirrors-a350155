import ctypes,json
from pathlib import Path
from collections import defaultdict
from itertools import product
ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),64)
v3=Path("../../theory_astra_v3")
D=[(-1,0),(-1,1),(1,0),(1,1),(0,-1),(0,2)]
def charges(b,name="primary.json"):
    _,_,_,rows=json.loads((v3/name).read_text())
    t=defaultdict(float)
    for (_,i,j,p,q,u,v,k),x in rows:
        t[p,q,u,v,k]+=b**(i+j)*x/1e10
    return t
def lower(b,name="primary.json"):
    t=charges(b,name)
    return {(p,q):t[-1,-1,0,0,-1]+t[p,q,0,0,-1]+sum(min(t[p,q,u,v,k] for k in range(3)) for u,v in D) for p,q in product(range(3),repeat=2)}
if __name__=="__main__":
    for b in [2.31267407,2.31267406,2.31267405,2.312674,2.31267,2.3126,2.312,2.31,2.3,2.25,2.2,2.]:
       m=lower(b)
       print(b, min(m.values()), m)
