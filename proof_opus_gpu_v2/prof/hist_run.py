import sys, json
from pathlib import Path
import torch
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import bnb2
init = int(sys.argv[1]) if len(sys.argv) > 1 else 472
secs = float(sys.argv[2]) if len(sys.argv) > 2 else 30
hist = torch.zeros(512, dtype=torch.int64, device="cuda")
res = bnb2.run(7, init, secs, kernel="prof/kernel_v3_hist.cu", extra_defs=dict(WIN=4, THRESH=6, FASTCHILD=0),
               quiet=True, extra_args=[hist])
h = hist.cpu().tolist()
n = res["nodes"]
ev, cu = h[0:128], h[128:256]
print(f"nodes={n:.3e} tiling1 evals/node={sum(ev)/n:.4f} tiling1 cuts/node={sum(cu)/n:.4f}")
acc_e = acc_c = 0
for i in range(1, 128):
    acc_e += ev[i]; acc_c += cu[i]
    if ev[i] and (i <= 20 or i % 10 == 0):
        print(f"slack0={i:3d}: evals={ev[i]/n:.4f}/node cuts={cu[i]/n:.5f}/node  rate={cu[i]/max(1,ev[i]):.3f}  cumE={acc_e/sum(ev):.3f} cumC={acc_c/max(1,sum(cu)):.3f}")
dl = h[256:384]
print("b0-b1 distribution (b0-b1: frac):", ", ".join(f"{i-64}:{dl[i]/sum(dl):.3f}" for i in range(128) if dl[i] > 0.005 * sum(dl)))
f = h[384:388]
print(f"free lookups/node={f[0]/n:.3f}  hit1={f[1]/f[0]:.3f} hit2way={f[2]/f[0]:.3f} hit3way={f[3]/f[0]:.3f}  misses/node 1w={(f[0]-f[1])/n:.3f} 2w={(f[0]-f[2])/n:.3f} 3w={(f[0]-f[3])/n:.3f}")
