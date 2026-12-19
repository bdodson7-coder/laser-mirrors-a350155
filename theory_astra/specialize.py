"""Specialize the exact polynomial charges at the rational upper endpoint."""
from critical import HERE,H,D,eval_at,json
from fractions import Fraction as Q
def make():
    a=Q(H,D)
    low=[0]*3;high=[0]*3;charges={}
    # Flooring each entry can only decrease a visit's gain.
    for (key,i,j),coef in json.loads((HERE/'polynomial.json').read_text()):
        cost=(-eval_at(coef,a)*1000000)//1
        if not key:(low if j==-1 else high)[i]=cost
        else:charges.setdefault(tuple(key),[0]*6)[2*i+j]=cost
    obj=dict(base='2.3463168444',low=low,high=high)
    assert Q(obj['base'])==a
    rows=sorted(charges.items())
    return json.dumps(obj)[:-1]+',\n "internal": [\n  '+',\n  '.join(map(json.dumps,rows))+'\n ]}\n'
if __name__=='__main__':
    (HERE/'sharp.json').write_text(make())
