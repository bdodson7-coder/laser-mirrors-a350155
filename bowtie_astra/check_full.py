"""Validate every emitted full board including intermediate bests."""
from verify import *
for f in sys.argv[1:]:
    for i,line in enumerate(Path(f).read_text().splitlines()):
        h,c,s=line.split()
        assert len(s)==81
        b=[s[i:i+9] for i in range(0,81,9)]
        verify(b,int(c),int(h))
        if int(h)>1768:
            Path(f"candidate_{h}.txt").write_text(' '*int(c)+'V\n'+'\n'.join(b)+'\n')
    print(f'{f} checked {i+1} witnesses')
