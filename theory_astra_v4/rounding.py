"""Convert a floating-point search result to integer charges for verify.py."""
import math, json,sys
from pathlib import Path
for f in sys.argv[1:]:
    b,shape,sym,rows=json.loads(Path(f).read_text())
    # Downward rounding and a small negative margin on all perimeter placements.
    d={tuple(k):math.floor(v*10**6) for k,v in rows}
    F={(i,j) for i,row in enumerate(shape) for j,v in enumerate(row) if v=='1'}
    for o in range(1 if sym else 2):
        S={(j,i) if o else (i,j) for i,j in F}
        for i,j in S:
            for u in (-1,1):
                if (i,j+u) not in S:
                    k=(o,i,min(j,j+u),-1,-1,0,0,-1)
                    d[k]=d.get(k,0)-32
    data=[str(b),shape,sym,sorted(d.items())]
    Path('int_'+Path(f).name).write_text(json.dumps(data).replace('], [[','],\n [['))

