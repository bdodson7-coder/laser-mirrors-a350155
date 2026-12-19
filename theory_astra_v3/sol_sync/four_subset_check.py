from ast import literal_eval
from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations
from json import loads
from pathlib import Path
import re
import sys

parent = Path(__file__).resolve().parents[1]
spec = spec_from_file_location("four_verifier", parent / "verify.py")
verifier = module_from_spec(spec)
spec.loader.exec_module(verifier)

limit = int(sys.argv[1]) if len(sys.argv)>1 else 8
checks = (
    ("primary.json", "fourcheck.log", 0),
    ("int_opt_1.8_-1_150000.json", "fourcheck.log", 1),
    ("int_opt_2.0_-1_165000.json", "compare.log", 1),
)
if len(sys.argv)>2:
    checks = tuple(row for row in checks if row[0]==sys.argv[2])
assert checks
for table, log, index in checks:
    path = parent / table
    _, layout, _, _ = loads(path.read_text())
    sites = [(r, c) for r, row in enumerate(layout) for c, value in enumerate(row) if value == '1']
    full_count = subset_count = clips = subset_clips = 0
    incomplete_positions = set()
    for y0, y1 in combinations(range(len(layout)+1), 2):
        for x0, x1 in combinations(range(len(layout[0])+1), 2):
            selected = [(r,c) for r,c in sites if y0<=r<y1 and x0<=c<x1]
            if not selected:
                continue
            size = len(selected)
            adjacent = sum(abs(r-s)+abs(c-d)==1 for (r,c),(s,d) in combinations(selected,2))
            visits = (4*size - 2*adjacent) * 3**size
            full_count += visits
            clips += 1
            if size<=limit:
                subset_count += visits
                subset_clips += 1
            else:
                incomplete_positions.add(y0*len(layout[0])+x0)
    full_rows = re.findall(r"^transitions (\d+) caps (.+)$", (parent / log).read_text(), re.M)
    assert len(full_rows) == 2
    count_str, caps_str = full_rows[index]
    ref = sum(literal_eval(caps_str), [])
    assert full_count == int(count_str) == 87421248
    print(table, 'independent full clips', clips, 'count', full_count,
          'subset clips', subset_clips, 'count', subset_count, flush=True)
    verifier.prepare(path, aux=index==1)
    count, *caps = verifier.standard(max_cells=limit)
    assert count == subset_count
    stride = len(layout)*len(layout[0])
    assert len(caps) == len(ref) == 4*stride
    assert all(a<=b for a,b in zip(caps,ref))
    assert all(a==b for k,(a,b) in enumerate(zip(caps,ref)) if k%stride not in incomplete_positions)
    print(table, 'PASS', 'caps equal', sum(a==b for a,b in zip(caps,ref)),
          'strictly lower', sum(a<b for a,b in zip(caps,ref)),
          'complete cap groups', stride-len(incomplete_positions), flush=True)
