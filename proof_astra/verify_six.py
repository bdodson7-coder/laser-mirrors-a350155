"""Replay every improving board and check counts from Six.java."""
import re
from pathlib import Path

raw=Path("six-proof.txt").read_bytes()
log=raw.decode("utf-16" if raw.startswith(b"\xff\xfe") else "ascii")
best=0
for col,h,s in re.findall(r"col=(\d+) newBest=(\d+) rows=([./\\]+)", log):
    assert len(s)==36
    p,d=complex(int(col),0),1j
    g={complex(x%6,x//6):v for x,v in enumerate(s)}
    hits=steps=0
    while p in g:
        v=g[p]
        if v!=".":
            d=d.conjugate()*(1j if v=="\\" else -1j)
            g[p]="/" if v=="\\" else "\\"
            hits+=1
        p+=d
        steps+=1
    assert hits==int(h)>best
    best=hits
assert best==233
print("All improvements replayed. Best",best,"entry",col,"steps",steps,"exit",p)
print("\n".join(s[i:i+6] for i in range(0,36,6)))
records=re.findall(r"col=(\d+) nodes=(\d+) cuts=(\d+) leaves=(\d+) jobs=(\d+) identity=PASS",log)
nodes=jobs=0
assert len(records)==3
for i,rec in enumerate(records):
    c,n,k,l,j=map(int,rec)
    assert c==i and n==3*(n-k-l)+1
    nodes+=n
    jobs+=j
assert f"done=true exact={best} nodes={nodes} jobs={jobs} " in log
print("Tree identities and job counts PASS",nodes,jobs)
