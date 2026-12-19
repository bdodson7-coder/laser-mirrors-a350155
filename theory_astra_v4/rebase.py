"""Find a smaller rational base that works for a given integer charge table."""
import sys,json
from pathlib import Path
from fractions import Fraction as Q
import verify as v
scale=10**8
for name in sys.argv[1:]:
    v.prepare(Path(name))
    lo=2*scale
    hi=int(v.b*scale)
    while hi-lo>1:
        k=(hi+lo)//2
        if v.partial(v.charges,Q(k,scale),-1)>0: hi=k
        else:lo=k
    a=json.loads(Path(name).read_text())
    a[0]=f'{hi//scale}.{hi%scale:08d}'
    out=Path('base_'+a[0]+'.json')
    out.write_text(json.dumps(a).replace('], [[','],\n [['))
    v.prepare(out)
