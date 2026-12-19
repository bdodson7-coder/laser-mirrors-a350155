"""Downward integer rounding followed by exact rational rebasing."""
from collections import Counter
from decimal import Decimal
from fractions import Fraction
from math import floor
from pathlib import Path
import json
import sys

import verify

path=Path(sys.argv[1])
b,shape,sym,raw=json.loads(path.read_text(),parse_float=Decimal)
scale=min(10**8, 10**14//(1+max(abs(value) for _,value in raw)))
weights={tuple(k):floor(scale*x) for k,x in raw}
cells={(i,j) for i,row in enumerate(shape) for j,x in enumerate(row) if x=="1"}
for i,j in cells:
    for d in (-1,1):
        if (i,j+d) not in cells:
            key=(0,i,min(j,j+d),-1,-1,0,0,-1)
            weights[key]=weights.get(key,0)-floor(scale*Decimal("0.000032"))
denom=10**8
low=2*denom
high=floor(b*denom)
assert verify.partial(Counter(weights), Fraction(high,denom), -1)>0
while high-low>1:
    mid=(high+low)//2
    if verify.partial(Counter(weights), Fraction(mid,denom), -1)>0:
        high=mid
    else:
        low=mid
base=Fraction(high + (floor(b*denom)-high)//10,denom)
delta=verify.partial(Counter(weights),base,-1)
assert delta>0
print("rounding scale", scale, "candidate base", base, "positive aggregate", float(delta))
result=[str(base),shape,sym,sorted(weights.items())]
Path("certificate.json").write_text(json.dumps(result),encoding="utf-8")
