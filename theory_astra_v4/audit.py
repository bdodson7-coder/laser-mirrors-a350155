"""Quick independent audit of the global step, taking local caps from verification.txt."""
import ast,json,standalone as v
from pathlib import Path
from fractions import Fraction as Q
from collections import Counter
from itertools import product
B=Q('2.31259761')
for name in ['primary.json','correction.json']:
    assert json.loads(v.embedded[name])[1:]==json.loads((Path('../theory_astra_v3')/name).read_text())[1:]
rows=json.loads(v.embedded['primary.json'])[3]
T=Counter()
for (_,i,j,*key),val in rows:T[tuple(key)]+=B**(i+j)*val
m=[]
for sign,x,y in product((1,-1),range(3),range(3)):
    out=sign*(-1 if x==2 else 1)
    p,q=(v.flip[x],y) if out>0 else (v.flip[y],x)
    g=T[-1,-1,0,0,-1]+T[p,q,0,0,-1]+sum(min(T[p,q,*offset,k] for k in range(3)) for offset in v.offsets)
    m.append(g*B**int(out<0)+v.H_TOKEN[out<0][y]*B**(-out)-v.H_TOKEN[sign<0][x])
assert len(m)==18 and min(m)>1537
print('18 margins floor',min(m)//1)
caps=iter(ast.literal_eval(line.split(' caps ')[1]) for line in Path('verification.txt').read_text().splitlines() if line.startswith('transitions '))
def reuse():
    a=next(caps)
    return [87421248]+sum(a,[])
v.fast=reuse
v.sys.argv=['standalone.py','--fast']
assert v.verify(Path('primary.json'),Path('correction.json'))==(B,2,Q('23.421'))
print('PASS global audit with recorded local caps')
