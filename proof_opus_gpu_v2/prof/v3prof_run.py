import sys
from pathlib import Path
import torch
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import bnb2
defs = dict(x.split("=") for x in sys.argv[1:] if "=" in x)
defs = {k: int(v) for k, v in defs.items()}
block = defs.pop("block", 256)
prof = torch.zeros(16, dtype=torch.int64, device="cuda")
res = bnb2.run(7, 472, 25, kernel="prof/kernel_v3_prof.cu", extra_defs=defs, block=block, quiet=True, extra_args=[prof])
p = prof.cpu().tolist()
tot = sum(p[0:4])
n = res["nodes"]
print(f"rate={res['rate_M']:.0f}M/s  A(obtain)={p[0]/tot:.3f} B(corridor)={p[1]/tot:.3f} C(leaf)={p[2]/tot:.3f} D(bound+push)={p[3]/tot:.3f}")
print(f"warp corridor steps={p[4]:.3e} lane-steps={p[5]:.3e} SIMT eff={p[5]/p[4]/32:.3f}  lanes walking at B start/iter={p[6]/(p[4]-0+1):.2f}")
print(f"warp-cycles per node: A={p[0]*32/n:.0f} B={p[1]*32/n:.0f} C={p[2]*32/n:.0f} D={p[3]*32/n:.0f} (x32 lanes)")
print(f"bound lanes per D phase: {p[7]:.3e} -> per warp-iter {p[7]/(p[0] and 1):.0f}")
