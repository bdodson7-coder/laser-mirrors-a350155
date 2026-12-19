"""Standalone trace using complex coordinates. Down is +i."""
from pathlib import Path

for n, target in [(5,120),(6,233),(7,472)]:
    top,*rows=Path(f"board{n}.txt").read_text().splitlines()
    cells={complex(x,y):v for y,row in enumerate(rows) for x,v in enumerate(row)}
    pos,d=complex(top.index("V"),0),1j
    hits=frames=0
    while pos in cells:
        frames+=1
        tile=cells[pos]
        if tile!=".":
            assert tile in ("/","\\")
            d=d.conjugate()*(1j if tile=="\\" else -1j)
            cells[pos]="/" if tile=="\\" else "\\"
            hits+=1
        pos+=d
    assert hits==target
    print(f"Python n={n} hits={hits} frames={frames} exit={pos}")
